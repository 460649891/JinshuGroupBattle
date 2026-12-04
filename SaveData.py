"""Read-only V5.60C archive and save reader, adapted from JinshuSaveEditor.

Copyright (c) 2026 JinshuSaveEditor contributors. MIT license.
See LICENSES/JinshuSaveEditor-MIT.txt for the original notice.
"""


from hashlib import md5
import lzma
import struct


HEADER = b"\x14\0\0\0RunningOnArchiveFile\x01\x01"
PROPERTIES = b"\x5d\x00\x00\x10\x00"
FILTERS = [{"id": lzma.FILTER_LZMA1, "dict_size": 1 << 20, "lc": 3, "lp": 0, "pb": 2}]
ROLE_SIZE = 322
ITEM_SIZE = 190
EMPTY = -1
ROLE_HP_AT = 0x22
ROLE_EQUIP_AT = 0x2E


class SaveError(ValueError):
    pass


def rotate_words(data, encode=False):
    end = len(data) & ~1
    result = bytearray(data)
    for index, (word,) in enumerate(struct.iter_unpack("<H", data[:end])):
        if encode:
            word ^= 0x1ae3
            word = ((word << 7) | (word >> 9)) & 0xffff
        else:
            word = (((word >> 7) | (word << 9)) & 0xffff) ^ 0x1ae3
        struct.pack_into("<H", result, index * 2, word)
    return bytes(result)


def read_archive(blob):
    position = len(HEADER)
    if not blob.startswith(HEADER) or len(blob) < position + 13:
        raise SaveError("无法识别这个 .zx5 文件。")
    raw_size, packed_size = struct.unpack_from("<II", blob, position)
    payload = blob[position + 8:]
    if not 0 < raw_size <= 64 * 1024 * 1024 or packed_size != len(payload):
        raise SaveError("存档头部的长度与文件不符。")
    payload = rotate_words(payload)
    if not payload.startswith(PROPERTIES):
        raise SaveError("这个存档使用了不同的压缩参数。")
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=FILTERS)
    # Native saves may omit the LZMA end marker. The archive header defines
    # the output boundary, and the member lengths and character MD5 follow.
    raw = decoder.decompress(payload[5:], max_length=raw_size)
    if len(raw) != raw_size:
        raise SaveError("存档解压后的长度与头部不符。")
    return raw


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def read_members(raw, required_member=b"save/R.grp"):
    count = u32(raw, 0)
    if not 1 <= count <= 64:
        raise SaveError("存档目录的文件数量异常。")
    names = []
    cursor = 4
    for _ in range(count):
        length = u32(raw, cursor)
        cursor += 4
        if not 1 <= length <= 1024 or cursor + length > len(raw):
            raise SaveError("存档目录的文件名长度异常。")
        names.append(raw[cursor:cursor + length])
        cursor += length
    if len(set(names)) != count or u32(raw, cursor) != count:
        raise SaveError("存档目录格式异常。")
    sizes = struct.unpack_from(f"<{count}I", raw, cursor + 4)
    cursor += 4 + count * 4
    if u32(raw, cursor) != count:
        raise SaveError("存档目录与数据数量不符。")
    cursor += 4
    result = {}
    for name, size in zip(names, sizes):
        if u32(raw, cursor) != size:
            raise SaveError("存档内部文件长度不符。")
        start = cursor + 4
        cursor = start + size
        result[name] = (start, cursor)
    if cursor != len(raw):
        raise SaveError("档案目录长度不符。")
    if required_member is not None and required_member not in result:
        raise SaveError("未找到完整的人物数据。")
    return result


def field_text(data):
    return data.split(b"\0", 1)[0].decode("gbk", errors="replace").strip()


class GameSave:
    def __init__(self, blob):
        self.blob = blob
        try:
            self._parse()
        except (struct.error, lzma.LZMAError) as error:
            raise SaveError("存档损坏，或格式与 V5.60C 不兼容。") from error

    def _parse(self):
        self.archive = read_archive(self.blob)
        self.start, self.end = read_members(self.archive)[b"save/R.grp"]
        encoded = rotate_words(self.archive[self.start:self.end])
        self.signature = len(encoded) - 0x56c
        if self.signature < 68:
            raise SaveError("人物数据长度异常。")
        self.table_at = self.signature + 0x2c
        self.table = encoded[self.table_at:self.table_at + 256]
        if len(set(self.table)) != 256:
            raise SaveError("人物数据的替换表无效。")
        inverse = bytearray(256)
        for index, value in enumerate(self.table):
            inverse[value] = index
        plain = bytearray(encoded.translate(inverse))
        plain[self.table_at:self.table_at + 256] = self.table
        signature_end = self.signature + 32
        digest = plain[self.signature:signature_end]
        plain[self.signature:signature_end] = b"\x1f" * 32
        if md5(plain).hexdigest().encode("ascii") != digest:
            raise SaveError("人物数据的 MD5 校验不匹配。")
        plain[self.signature:signature_end] = digest
        if plain[0x2e:0x33] != b"V5.60":
            raise SaveError("群战工具只支持 V5.60 格式的玩家存档。")
        self.plain = bytes(plain)

        # Two metadata vectors precede the role table.
        cursor = 0x3c
        for _ in range(2):
            count = u32(plain, cursor)
            cursor += 4 + 4 * count
            if cursor + 4 > self.signature:
                raise SaveError("人物表前的存档索引越界。")
        self.role_count = u32(plain, cursor)
        self.roles_at = cursor + 4
        items_count_at = self.roles_at + self.role_count * ROLE_SIZE
        if not 1 <= self.role_count <= 32767 or items_count_at + 4 > self.signature:
            raise SaveError("人物表长度异常。")
        self.item_count = u32(plain, items_count_at)
        self.items_at = items_count_at + 4
        if not 1 <= self.item_count <= 32767 or self.items_at + self.item_count * ITEM_SIZE > self.signature:
            raise SaveError("物品表长度异常。")
        if field_text(self._item(0)[:20]) != "空物品":
            raise SaveError("无法确认物品表位置。")

    def _item(self, item_id):
        start = self.items_at + item_id * ITEM_SIZE
        return self.plain[start:start + ITEM_SIZE]

    def roles(self):
        for role_id in range(self.role_count):
            start = self.roles_at + role_id * ROLE_SIZE
            name = field_text(self.plain[start + 8:start + 18])
            title = field_text(self.plain[start + 18:start + 28])
            if name:
                yield role_id, name, title

    def values(self, role_id):
        if not 0 <= role_id < self.role_count:
            raise SaveError("人物编号越界。")
        start = self.roles_at + role_id * ROLE_SIZE
        hp, maximum = struct.unpack_from("<HH", self.plain, start + ROLE_HP_AT)
        equipment = struct.unpack_from("<hhh", self.plain, start + ROLE_EQUIP_AT)
        return hp, maximum, equipment

    def item_name(self, item_id):
        if item_id == EMPTY:
            return "未装备"
        if 0 <= item_id < self.item_count:
            return field_text(self._item(item_id)[:20]) or f"物品 #{item_id}"
        return f"未知物品 #{item_id}"
