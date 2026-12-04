"""Start the installed GearNT 0.46 and apply its game speed preset."""

from hashlib import sha256
from pathlib import Path
import subprocess

import GroupBattle as battle


GEAR_FILES = {
    "GearNT.exe": "9fc6a12718fb3d13a473974588e283dc7181bb1aa4d7573454f39de5c462b0f1",
    "GearNtKe.dll": "6037fbf6ba06fb8e2c276c87736a9f98ffe96f0a47c9cc7dd682bfb24f021ac5",
    "Hook.dll": "0bbbe8de878a509f694e8a84a64ff1c87aaa39a077b45ae320f6ba2ee0a06f11",
}
CONTROL = Path(__file__).resolve().parent / "native" / "GearControl.exe"


def set_game_speed(pid):
    try:
        apply_speed(pid)
    except subprocess.TimeoutExpired:
        return "变速齿轮响应超时，未能确认 2 倍速。"
    except OSError as error:
        return f"未能确认 2 倍速。{error}"
    return "变速齿轮已设为 2 倍速。"


def apply_speed(pid):
    directory = battle.GAME / "biansuchilun.com"
    launcher = directory / "GearNT.exe"
    if not CONTROL.is_file():
        raise OSError("缺少变速控制组件。")
    for name, expected in GEAR_FILES.items():
        path = directory / name
        if not path.is_file():
            raise OSError(f"变速齿轮目录缺少 {name}。")
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise OSError(f"{name} 版本不符，需要 GearNT 0.46（32 位）。")

    running = battle.named_processes(launcher.name)
    if any(path != launcher for path in running.values()):
        raise OSError("另一个版本或位置的变速齿轮正在运行，请先退出它。")
    if running:
        manager = next(iter(running))
    else:
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 7  # SW_SHOWMINNOACTIVE
        manager = subprocess.Popen([launcher], cwd=directory, startupinfo=startup).pid

    result = subprocess.run([CONTROL, str(pid), str(manager), str(battle.GAME)], cwd=directory,
                            capture_output=True, encoding="utf-8", errors="replace", timeout=18,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode != 0 or "JINSHU_GEAR_SPEED=2" not in result.stdout.splitlines():
        raise OSError(result.stderr.strip() or "变速齿轮未确认倍率。")
