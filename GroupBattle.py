"""Read V5.60C game data and prepare the training battle resource."""
from ctypes import Structure, WinDLL, WINFUNCTYPE, byref, c_size_t, c_void_p, create_unicode_buffer, sizeof
from ctypes import wintypes
from hashlib import sha256
import json
from pathlib import Path
import lzma
import os
import re
import struct
import sys
import tempfile

from SaveData import FILTERS, HEADER, PROPERTIES, ROLE_SIZE, GameSave, rotate_words

HERE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
GAME = HERE.parent
GAME_LAUNCHER = GAME / "jshyl5.exe"
OPTIMIZED_GAME_EXE = GAME / "jshyl5_game.exe"
GAME_EXE = OPTIMIZED_GAME_EXE if OPTIMIZED_GAME_EXE.is_file() else GAME_LAUNCHER
GAME_RESOURCE = GAME / "resource" / "td.zx5"
SAVE_DIR = GAME / "save"
PREFERENCES = HERE / "last-roster.json"
TEMPLATE_NUMBER = 0x323
TEMPLATE_SIZE = 0x366
LEFT = (0x12, 0x2a, 0x42)
RIGHT = (0x10e, 0x1d6, 0x29e)
LEFT_POINTS = ((28, 26), (27, 32), (28, 34), (29, 33), (27, 34))
RIGHT_POINTS = ((29, 25), (27, 25), (28, 24), (29, 24), (27, 24))
DETAIL_FIELDS = (
    ("等级", 0x1e), ("体力", 0x2a), ("受伤", 0x26), ("中毒", 0x28),
    ("攻击", 0x56), ("防御", 0x5a), ("轻功", 0x58), ("武常", 0x6e),
    ("拳掌", 0x64), ("御剑", 0x66), ("兵器", 0x68), ("指腿", 0x6a),
    ("暗毒", 0x6c), ("医疗", 0x5c), ("用毒", 0x5e), ("解毒", 0x60),
    ("抗毒", 0x62), ("带毒", 0x72), ("资质", 0x78), ("体质", 0x76),
)


def decode_resource(blob):
    if not blob.startswith(HEADER):
        raise ValueError("资源文件头不符合 V5.60C 格式。")
    size, compressed_size = struct.unpack_from("<II", blob, len(HEADER))
    if not 0 < size <= 64 * 1024 * 1024 or compressed_size != len(blob) - 34:
        raise ValueError("资源文件长度异常。")
    compressed = rotate_words(blob[34:])
    if not compressed.startswith(PROPERTIES):
        raise ValueError("资源文件的 LZMA 参数不兼容。")
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=FILTERS)
    raw = decoder.decompress(compressed[5:], max_length=size)
    if len(raw) != size:
        raise ValueError("资源解压长度不符。")
    return raw


def locate_template(raw):
    count, = struct.unpack_from("<I", raw)
    if not 1 <= count <= 64:
        raise ValueError("资源目录数量异常。")
    names = []
    cursor = 4
    for _ in range(count):
        length, = struct.unpack_from("<I", raw, cursor)
        cursor += 4
        if not 1 <= length <= 256 or cursor + length > len(raw):
            raise ValueError("资源目录文件名异常。")
        names.append(raw[cursor:cursor + length])
        cursor += length
    member_count, *sizes = struct.unpack_from(f"<{count + 1}I", raw, cursor)
    cursor += 4 * (count + 1)
    if member_count != count or struct.unpack_from("<I", raw, cursor)[0] != count:
        raise ValueError("资源目录数量不一致。")
    cursor += 4
    for name, size in zip(names, sizes):
        if struct.unpack_from("<I", raw, cursor)[0] != size or cursor + 4 + size > len(raw):
            raise ValueError("资源目录文件长度不一致。")
        cursor += 4
        if name == b"resource/War.sta":
            if size % TEMPLATE_SIZE or size < (TEMPLATE_NUMBER + 1) * TEMPLATE_SIZE:
                raise ValueError("战斗模板长度不符。")
            offset = cursor + TEMPLATE_NUMBER * TEMPLATE_SIZE
            if raw[offset + 2:offset + 6] != "对战".encode("gbk"):
                raise ValueError("无法确认训练对战模板。")
            return offset
        cursor += size
    raise ValueError("资源中找不到 War.sta。")


def create_group_resource(blob, left, right):
    all_ids = left + right
    if len(set(all_ids)) != len(all_ids) or any(not 0 <= member <= 32767 for member in all_ids):
        raise ValueError("助战人物编号重复或越界。")
    raw = decode_resource(blob)
    offset = locate_template(raw)
    modified = bytearray(raw)
    for members, slots, positions in ((left, LEFT, LEFT_POINTS), (right, RIGHT, RIGHT_POINTS)):
        if len(members) > len(positions):
            raise ValueError("每边最多选 5 名助战人物。")
        for index, (member, (x, y)) in enumerate(zip(members, positions), start=1):
            role_at, x_at, y_at = (offset + field + index * 2 for field in slots)
            if struct.unpack_from("<h", raw, role_at)[0] != -1:
                raise ValueError("训练对战的额外阵容槽已有数据。")
            for at, value in ((role_at, member), (x_at, x), (y_at, y)):
                struct.pack_into("<h", modified, at, value)
    filters = [{**FILTERS[0], "mode": lzma.MODE_FAST, "mf": lzma.MF_HC3}]
    payload = lzma.compress(modified, format=lzma.FORMAT_RAW, filters=filters)
    packed = rotate_words(PROPERTIES + payload, encode=True)
    result = HEADER + struct.pack("<II", len(modified), len(packed)) + packed
    if decode_resource(result) != modified:
        raise ValueError("生成资源重新解压后校验失败。")
    return result


def replace_file(path, data):
    staging = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            staging = Path(file.name)
            file.write(data)
        os.replace(staging, path)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_json(path, data):
    replace_file(path, json.dumps(data, ensure_ascii=False).encode("utf-8"))


def save_slot(path):
    path = path.resolve()
    match = re.fullmatch(r"jshyl_save([1-9]|10|11)\.zx5", path.name, flags=re.IGNORECASE)
    return int(match[1]) if match and path.parent == SAVE_DIR.resolve() else None


def slot_path(slot):
    if type(slot) is not int or not 1 <= slot <= 11:
        raise ValueError("请选择主游戏中的存档槽位。")
    return SAVE_DIR / f"jshyl_save{slot}.zx5"


def check_save(slot, expected_hash):
    if sha256(slot_path(slot).read_bytes()).hexdigest() != expected_hash:
        raise ValueError("存档已更新。请重新读取主游戏的存档后再启动群战。")


def process_executable(pid):
    kernel = WinDLL("kernel32")
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    query = kernel.QueryFullProcessImageNameW
    query.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, wintypes.LPDWORD)
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        name = create_unicode_buffer(32768)
        size = wintypes.DWORD(len(name))
        return Path(name.value) if query(handle, 0, name, byref(size)) else None
    finally:
        kernel.CloseHandle(handle)


def find_game_window():
    """Find the window of the current installation by its full executable path."""
    user = WinDLL("user32")
    user.GetWindowThreadProcessId.argtypes = (wintypes.HWND, wintypes.LPDWORD)
    user.IsWindowVisible.argtypes = (wintypes.HWND,)
    window_callback = WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    found = None

    @window_callback
    def check(window, _):
        nonlocal found
        if not user.IsWindowVisible(window):
            return True
        pid = wintypes.DWORD()
        user.GetWindowThreadProcessId(window, byref(pid))
        if process_executable(pid.value) == GAME_EXE:
            found = (window, pid.value)
            return False
        return True

    user.EnumWindows.argtypes = (window_callback, wintypes.LPARAM)
    user.EnumWindows(check, 0)
    return found


def game_processes():
    """Return executable paths for this game and any other copies with the same process names."""
    return named_processes(OPTIMIZED_GAME_EXE.name, GAME_LAUNCHER.name)


def named_processes(*filenames):
    class ProcessEntry(Structure):
        _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD),
                    ("heap", c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                    ("parent", wintypes.DWORD), ("priority", wintypes.LONG), ("flags", wintypes.DWORD),
                    ("name", wintypes.WCHAR * 260)]

    kernel = WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    for function in (kernel.Process32FirstW, kernel.Process32NextW):
        function.argtypes = (wintypes.HANDLE, c_void_p)
        function.restype = wintypes.BOOL
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if snapshot == c_void_p(-1).value:
        raise OSError("无法检查游戏进程。")
    try:
        entry = ProcessEntry(size=sizeof(ProcessEntry))
        if not kernel.Process32FirstW(snapshot, byref(entry)):
            raise OSError("无法读取游戏进程列表。")
        names = {name.casefold() for name in filenames}
        result = {}
        while True:
            if entry.name.casefold() in names:
                path = process_executable(entry.pid)
                if path is not None or process_still_exists(entry.pid):
                    result[entry.pid] = path
            if not kernel.Process32NextW(snapshot, byref(entry)):
                return result
    finally:
        kernel.CloseHandle(snapshot)


def show_window(window):
    user = WinDLL("user32")
    user.IsIconic.argtypes = (wintypes.HWND,)
    user.ShowWindow.argtypes = (wintypes.HWND, wintypes.INT)
    user.SetForegroundWindow.argtypes = (wintypes.HWND,)
    if user.IsIconic(window):
        user.ShowWindow(window, 9)
    return bool(user.SetForegroundWindow(window))


def process_still_exists(pid):
    # A process may exit between enumerating it and querying its path.
    # ERROR_INVALID_PARAMETER means the PID no longer exists. Access denied is treated as busy.
    from ctypes import get_last_error

    kernel = WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return get_last_error() != 87
    kernel.CloseHandle(handle)
    return True


def read_role_details(model, number):
    start = model.roles_at + number * ROLE_SIZE

    def at(offset):
        return struct.unpack_from("<h", model.plain, start + offset)[0]

    hp, maximum, items = model.values(number)
    return {
        "生命": f"{hp}/{maximum}", "内力": f"{at(0x52)}/{at(0x54)}",
        **{label: at(offset) for label, offset in DETAIL_FIELDS},
        **dict(zip(("武器", "防具", "坐骑"), map(model.item_name, items))),
    }
