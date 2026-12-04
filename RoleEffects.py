"""Read the installed game's effect descriptions and match them to a save."""
import csv
from dataclasses import dataclass
import io
import lzma
import re
import struct

from SaveData import (
    FILTERS, ITEM_SIZE, PROPERTIES, ROLE_SIZE, field_text, read_archive, read_members, rotate_words,
)

SCENE_SIZE = 52
SKILL_SIZE = 176
SUIT_RECORD = struct.Struct("<14h20s")
SUIT_STATS = ("攻击", "防御", "轻功", "拳掌", "御剑", "兵器", "指腿", "暗毒")
TALK_KEY = bytes(range(255, -1, -1))
NO_EFFECT = "游戏资料里没有此项效果说明。"


@dataclass(frozen=True)
class Effect:
    name: str
    text: str = ""
    skill_id: int = 0


def load_resource_members(path, *names):
    raw = read_archive(path.read_bytes())
    members = read_members(raw, required_member=None)
    if any(name not in members for name in names):
        raise ValueError(f"{path.name} 缺少人物效果所需的数据。")
    return [raw[start:end] for start, end in (members[name] for name in names)]


def read_title_effects(path):
    blob = path.read_bytes()
    header = b"RunningOnArchiveFile\0"
    if len(blob) < 27 or not blob.startswith(header):
        raise ValueError("技能效果文件头不符。")
    size, = struct.unpack_from("<I", blob, 23)
    flags = blob[21:23]
    payload = blob[27:]
    if not 0 < size <= 4 * 1024 * 1024:
        raise ValueError("技能效果文件长度异常。")
    if flags == b"\1\1":
        payload = rotate_words(payload)
        if not payload.startswith(PROPERTIES):
            raise ValueError("技能效果文件的压缩参数不符。")
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=FILTERS)
        payload = decoder.decompress(payload[5:], max_length=size)
    elif flags != b"\0\0":
        raise ValueError("技能效果文件类型不符。")
    if len(payload) != size:
        raise ValueError("技能效果长度与文件头不符。")
    rows = csv.reader(io.StringIO(payload.decode("gbk")))
    return {int(row[1]): row[3].strip() for row in rows
            if len(row) >= 4 and row[1].isdigit() and row[2] == "称号特效" and row[3].strip()}


class RoleEffects:
    def __init__(self, game):
        # Load each resource independently so a missing description file still leaves skill names usable.
        self.errors = []
        self.talk = b""
        self.talk_ends = ()
        self.titles = {}
        self.suits = {}
        self.weapon_pairs = []
        self.skill_pairs = []
        for load in (self.load_dialogue, self.load_titles, self.load_suits, self.load_matches):
            try:
                load(game)
            except (OSError, ValueError, csv.Error, lzma.LZMAError, struct.error) as error:
                self.errors.append(str(error))

    def load_dialogue(self, game):
        talk, index = load_resource_members(game / "resource" / "td.zx5",
                                            b"resource/talk.grp", b"resource/talk.idx")
        ends = tuple(value for value, in struct.iter_unpack("<I", index))
        if not ends or ends[-1] != len(talk) or any(a > b for a, b in zip(ends, ends[1:])):
            raise ValueError("游戏效果文本索引不符。")
        self.talk, self.talk_ends = talk, ends

    def load_titles(self, game):
        path = game / "games.zml5"
        if not path.is_file():
            path = game / "resource" / "games.zml5"
        self.titles = read_title_effects(path)

    def load_matches(self, game):
        """Fixed 武器/内功/轻功 pairing bonuses shipped with the game."""
        weapon_blob, pair_blob = load_resource_members(
            game / "resource" / "lists.z5", b"list/match.bin", b"list/Match2.bin")
        self.weapon_pairs = [row for row in (
            struct.unpack_from("<3h", weapon_blob, at)
            for at in range(0, len(weapon_blob) // 6 * 6, 6)) if any(row)]
        self.skill_pairs = [row for row in (
            struct.unpack_from("<3h", pair_blob, at)
            for at in range(0, len(pair_blob) // 6 * 6, 6)) if any(row)]

    def load_suits(self, game):
        suits, = load_resource_members(game / "resource" / "lists.z5", b"list/suit.bin")
        for *fields, name_bytes in SUIT_RECORD.iter_unpack(suits):
            name = field_text(name_bytes)
            if name:
                # The game compares the weapon, armor, and mount in order and uses the first match.
                self.suits.setdefault(tuple(fields[:3]), (name, fields[3:]))

    def dialogue(self, number):
        if not 0 < number < len(self.talk_ends):
            return ""
        start, end = self.talk_ends[number - 1:number + 1]
        return self.talk[start:end].rstrip(b"\0").translate(TALK_KEY).decode("gbk", errors="replace").strip()

    def for_role(self, model, number):
        role = model.roles_at + number * ROLE_SIZE
        title = field_text(model.plain[role + 18:role + 28])
        title_id, = struct.unpack_from("<h", model.plain, role + 0x2c)
        inner, light = struct.unpack_from("<hh", model.plain, role + 0x34)
        talent, = struct.unpack_from("<h", model.plain, role + 0x40)
        skills = RoleSkills(model)
        personal = {
            "称号": Effect(title or "无", self.titles.get(title_id, NO_EFFECT) if title else ""),
            "内功": self.skill_effect(skills, inner, show_use=True),
            "轻功": self.skill_effect(skills, light, show_use=True),
            "天赋": self.skill_effect(skills, talent),
        }
        _, _, equipment = model.values(number)
        suit = self.suits.get(equipment)
        if not suit:
            return personal, {"套装": Effect("套装资料不可用" if not self.suits else "无")}
        name, fields = suit
        inner, light, *bonuses, talent = fields
        pieces = "、".join(model.item_name(item) for item in equipment)
        modifiers = "　".join(f"{label} {value:+d}" for label, value in zip(SUIT_STATS, bonuses) if value)
        description = "组成：" + pieces
        if modifiers:
            description += "\n属性加成：" + modifiers
        return personal, {
            "套装": Effect(name, description),
            "内功": self.skill_effect(skills, inner),
            "轻功": self.skill_effect(skills, light),
            "天赋": self.skill_effect(skills, talent),
        }

    def specialty(self, model, number):
        """Signature art stored at role+0x44; its 10-level power is short #42 of the skill record."""
        at = model.roles_at + number * ROLE_SIZE + 0x44
        skill_id, = struct.unpack_from("<h", model.plain, at)
        if skill_id <= 0:
            return None
        skills = RoleSkills(model)
        if skill_id >= skills.count:
            return None
        start = skills.start + skill_id * SKILL_SIZE
        name = field_text(model.plain[start:start + 10])
        if not name:
            return None
        power, = struct.unpack_from("<h", model.plain, start + 0x0a + 42 * 2)
        return name, max(0, power), skill_id

    def manual_levels(self, model):
        """秘籍记录第 38..42 字段是五系加点，取最大值即该武学的等级（+1..+9）。"""
        if getattr(self, "_manual_model", None) is not model:
            levels = {}
            for item in range(1, model.item_count):
                at = model.items_at + item * ITEM_SIZE
                record = struct.unpack_from("<85h", model.plain, at + 20)
                if record[15] > 0 and record[20] == 2:
                    levels.setdefault(record[15], max(0, min(9, max(record[38:43]))))
            self._manual_model = model
            self._manual_levels = levels
        return self._manual_levels

    def manual_level(self, model, skill_id):
        if skill_id <= 0:
            return 0
        return self.manual_levels(model).get(skill_id, 0)

    def skill_grade(self, model, skill_id):
        """品阶 for 内功/轻功: skill record field #18 (1 white … 5 red, 7 for special inner arts)."""
        if skill_id <= 0:
            return 0
        skills = RoleSkills(model)
        if skill_id >= skills.count:
            return 0
        grade, = struct.unpack_from("<h", model.plain, skills.start + skill_id * SKILL_SIZE + 0x0a + 18 * 2)
        if grade <= 0:
            return 0
        return min(grade, 5)

    def power_pairs(self, model, number, skill_id):
        """Sum the game's fixed pairings for one art: weapon, inner/light arts and title flat bonus."""
        items = [item for item in model.values(number)[2] if item >= 0]
        equipped = set(items)
        role = model.roles_at + number * ROLE_SIZE
        own_inner, own_light = struct.unpack_from("<hh", model.plain, role + 0x34)
        arts = {}
        if own_inner > 0:
            arts[own_inner] = "内功"
        if own_light > 0:
            arts[own_light] = "轻功"
        suit = self.suits.get(tuple(items))
        if suit:
            inner, light = suit[1][0], suit[1][1]
            if inner > 0:
                arts[inner] = "内功"
            if light > 0:
                arts[light] = "轻功"

        skills = RoleSkills(model)
        details = []
        for weapon, target, bonus in self.weapon_pairs:
            if target == skill_id and weapon in equipped:
                details.append(("武器", model.item_name(weapon), bonus))
        for art, target, bonus in self.skill_pairs:
            if target == skill_id and art in arts:
                details.append((arts[art], skills.read(art)[0], bonus))

        flat = 0
        title_name = field_text(model.plain[role + 18:role + 28])
        title = self.titles.get(struct.unpack_from("<h", model.plain, role + 0x2c)[0], "")
        for sentence in re.split(r"[；;。\n]", title):
            if "威力" not in sentence or any(word in sentence for word in ("被攻击", "敌方", "对手")):
                continue
            for value in re.findall(r"\+\s*(\d+)(?!\s*%)", sentence):
                flat += int(value)
                details.append(("称号", title_name or "称号加成", int(value)))
        return details

    def skill_effect(self, skills, number, show_use=False):
        if number <= 0:
            return Effect("无")
        name, passive_id, active_id = skills.read(number)
        passive = self.dialogue(passive_id)
        active = self.dialogue(active_id) if show_use else ""
        if active and active != passive:
            effect = "\n\n".join(part for part in (
                f"装备效果\n{passive}" if passive else "", f"使用效果\n{active}",
            ) if part)
        else:
            effect = passive or NO_EFFECT
        return Effect(name, effect, number)


class RoleSkills:
    def __init__(self, model):
        self.plain = model.plain
        scenes_at = model.items_at + model.item_count * ITEM_SIZE
        if scenes_at + 4 > model.signature:
            raise ValueError("存档缺少场景表。")
        scene_count, = struct.unpack_from("<I", self.plain, scenes_at)
        count_at = scenes_at + 4 + scene_count * SCENE_SIZE
        if not 1 <= scene_count <= 32767 or count_at + 4 > model.signature:
            raise ValueError("存档场景表长度异常。")
        self.count, = struct.unpack_from("<I", self.plain, count_at)
        self.start = count_at + 4
        if not 1 <= self.count <= 32767 or self.start + self.count * SKILL_SIZE > model.signature:
            raise ValueError("存档技能表长度异常。")

    def read(self, number):
        if number >= self.count:
            return f"技能 #{number}", 0, 0
        at = self.start + number * SKILL_SIZE
        name = field_text(self.plain[at:at + 10]) or f"技能 #{number}"
        # Dialogue indices above 32767 also occur in the game's skill table.
        passive, active = struct.unpack_from("<HH", self.plain, at + 0x16)
        return name, passive, active
