"""Portable path resolution for The Executive Korean patch tools."""

import os
import re


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _is_game_dir(path):
    return bool(path) and os.path.isfile(os.path.join(path, "The Executive.exe"))


def _steam_library_roots():
    roots = []
    try:
        import winreg
    except ImportError:
        winreg = None

    if winreg is not None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
                if steam_path:
                    steam_path = os.path.normpath(steam_path)
                    roots.append(steam_path)
                    vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
                    if os.path.isfile(vdf_path):
                        with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                            text = f.read()
                        for match in re.finditer(r'"path"\s+"([^"]+)"', text):
                            lib_path = os.path.normpath(match.group(1).replace("\\\\", "\\"))
                            if lib_path not in roots:
                                roots.append(lib_path)
        except OSError:
            pass

    return roots


def find_game_root():
    env_dir = os.environ.get("THE_EXECUTIVE_DIR", "").strip()
    if _is_game_dir(env_dir):
        return os.path.normpath(env_dir)

    candidates = []
    for lib_root in _steam_library_roots():
        candidates.append(os.path.join(lib_root, "steamapps", "common", "The Executive"))

    candidates.append(r"C:\Program Files (x86)\Steam\steamapps\common\The Executive")
    for drive in ("C", "D", "E", "F", "G"):
        candidates.append(rf"{drive}:\SteamLibrary\steamapps\common\The Executive")
        candidates.append(rf"{drive}:\Steam\steamapps\common\The Executive")

    seen = set()
    for candidate in candidates:
        norm = os.path.normpath(candidate)
        low = norm.lower()
        if low in seen:
            continue
        seen.add(low)
        if _is_game_dir(norm):
            return norm

    return os.path.normpath(r"C:\Program Files (x86)\Steam\steamapps\common\The Executive")


GAME_ROOT = find_game_root()
DATA_DIR = os.path.join(GAME_ROOT, "Data")
GAME_MODS_DIR = os.path.join(GAME_ROOT, "Mods")
ASSETS_PATH = os.path.join(GAME_ROOT, "The Executive_Data", "sharedassets3.assets")
