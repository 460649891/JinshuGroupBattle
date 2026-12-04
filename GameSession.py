"""Stage a temporary training resource and supervise the installed game."""

from contextlib import contextmanager
from hashlib import sha256
import json
import lzma
import msvcrt
import os
import struct
import subprocess
import sys
from time import monotonic, sleep

import GroupBattle as battle
from SpeedGear import set_game_speed


SESSION = battle.HERE / "main-game-session.json"
LOCK = battle.HERE / "main-game-session.lock"
JOURNAL = battle.HERE / "main-game-resource.json"
BACKUP = battle.HERE / "td.zx5.group-battle-original"
WORKER_ARG = "--main-game-session"


class SessionBusy(OSError):
    pass


@contextmanager
def exclusive_session():
    with LOCK.open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise SessionBusy("已有群战启动任务正在运行。") from error
        yield


def installed_game_running():
    return any(path in (None, battle.GAME_EXE, battle.GAME_LAUNCHER)
               for path in battle.game_processes().values())


def require_game_closed():
    processes = battle.game_processes().values()
    if any(path in (None, battle.GAME_EXE, battle.GAME_LAUNCHER) for path in processes):
        raise OSError("请先保存进度并退出主游戏，再启动群战。")
    if processes:
        raise OSError("请先关闭旧版群战副本或其他金书游戏窗口，以便使用主游戏的优化启动器。")


def restore_resource():
    if not JOURNAL.exists():
        return
    if installed_game_running():
        raise OSError("请退出主游戏后再恢复战斗资源。")
    saved = battle.read_json(JOURNAL)
    original = BACKUP.read_bytes()
    original_hash = sha256(original).hexdigest()
    if saved.get("original") != original_hash:
        raise ValueError(f"战斗资源的备份校验失败。备份路径 {BACKUP}")
    path = battle.GAME_RESOURCE
    if path.is_file():
        current_hash = sha256(path.read_bytes()).hexdigest()
        if current_hash == original_hash:
            JOURNAL.unlink()
            return
        if current_hash != saved.get("patched"):
            raise ValueError(f"战斗资源已被其他程序更新，已保留现有文件及原始备份 {BACKUP}")
    if installed_game_running():
        raise OSError("请退出主游戏后再恢复战斗资源。")
    battle.replace_file(path, original)
    JOURNAL.unlink()


def stage_resource(left, right, slot, save_hash):
    battle.check_save(slot, save_hash)
    if not left and not right:
        return
    original = battle.GAME_RESOURCE.read_bytes()
    patched = battle.create_group_resource(original, tuple(left), tuple(right))
    require_game_closed()
    if battle.GAME_RESOURCE.read_bytes() != original:
        raise ValueError("主游戏的战斗资源刚刚更新，请重试。")
    battle.replace_file(BACKUP, original)
    battle.write_json(JOURNAL, {"original": sha256(original).hexdigest(),
                               "patched": sha256(patched).hexdigest()})
    battle.replace_file(battle.GAME_RESOURCE, patched)


def request_session(entry, token, teams, slot, save_hash):
    request = json.dumps({"token": token, "teams": teams, "slot": slot, "save_hash": save_hash})
    command = [sys.executable]
    if not getattr(sys, "frozen", False):
        command.extend(("-B", str(entry)))
    command.extend((WORKER_ARG, request))
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    return subprocess.Popen(command, cwd=battle.GAME, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)


def wait_for_game(launcher):
    deadline = monotonic() + 25
    while True:
        processes = battle.game_processes()
        for pid, path in processes.items():
            if path == battle.GAME_EXE:
                return pid
        if launcher.poll() is not None and monotonic() >= deadline:
            raise OSError("启动后未检测到主游戏，请查看 Windows 任务栏。")
        sleep(.35)


def oversee_game(request):
    def report(phase, **details):
        battle.write_json(SESSION, {**request, "phase": phase, **details})

    report("preparing")
    failure = ""
    try:
        restore_resource()
        require_game_closed()
        if not battle.GAME_LAUNCHER.is_file() or not battle.GAME_EXE.is_file():
            raise OSError(f"主游戏目录缺少启动器或游戏程序 {battle.GAME}")
        stage_resource(*request["teams"], request["slot"], request["save_hash"])
        battle.check_save(request["slot"], request["save_hash"])
        require_game_closed()
        report("starting")
        launcher = subprocess.Popen([battle.GAME_LAUNCHER], cwd=battle.GAME)
        pid = wait_for_game(launcher)
        report("speed", pid=pid)
        report("running", pid=pid, speed_status=set_game_speed(pid))
        while launcher.poll() is None or installed_game_running():
            sleep(.6)
    except (OSError, ValueError, lzma.LZMAError, struct.error) as error:
        failure = str(error)
    finally:
        try:
            restore_resource()
        except (OSError, ValueError) as error:
            if str(error) not in failure:
                failure = f"{failure}\n{error}".strip()
    report("error", message=failure) if failure else report("finished")
    return 1 if failure else 0


def worker(payload):
    try:
        with exclusive_session():
            return oversee_game(json.loads(payload))
    except SessionBusy:
        return 2
