import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ASSETS_PATH, ROOT

OUT_PATH = os.path.join(ROOT, "whitelist_chars.json")

KR_REACHABLE_PIDS = [408, 409, 410, 411, 412, 413, 414, 415, 387]
SC_FALLBACK_PIDS = list(range(388, 400))


def parse_serialized_objects(path):
    with open(path, "rb") as f:
        data = f.read()
    endian = data[16]
    bo = "<" if endian == 0 else ">"
    data_offset = struct.unpack_from(">Q", data, 32)[0]
    pos = 48
    pos = data.index(b"\x00", pos) + 6
    type_count = struct.unpack_from(bo + "i", data, pos)[0]
    pos += 4
    types = []
    for _ in range(type_count):
        cid = struct.unpack_from(bo + "i", data, pos)[0]
        pos += 4
        pos += 1
        sidx = struct.unpack_from(bo + "h", data, pos)[0]
        pos += 2
        if cid == 114:
            pos += 16
        pos += 16
        types.append((cid, sidx))
    obj_count = struct.unpack_from(bo + "i", data, pos)[0]
    pos += 4
    pos = (pos + 3) & ~3
    objs = {}
    for _ in range(obj_count):
        pid = struct.unpack_from(bo + "q", data, pos)[0]
        pos += 8
        bstart = struct.unpack_from(bo + "Q", data, pos)[0]
        pos += 8
        bsz = struct.unpack_from(bo + "I", data, pos)[0]
        pos += 4
        tid = struct.unpack_from(bo + "i", data, pos)[0]
        pos += 4
        pos = (pos + 3) & ~3
        objs[pid] = (data_offset + bstart, bsz, types[tid][0], types[tid][1])
    return data, objs


def extract_chars(data, objs, pid):
    off, sz, _, _ = objs[pid]
    blob = data[off : off + sz]
    chars = set()
    for m in re.finditer(rb"\x01\x00\x00\x00(.{4})(.{4})\x00\x00\x80\x3f", blob, re.DOTALL):
        u = struct.unpack("<I", m.group(1))[0]
        gid = struct.unpack("<I", m.group(2))[0]
        if 0x20 <= u <= 0x10FFFF and gid < 100000:
            chars.add(chr(u))
    return chars


def main():
    data, objs = parse_serialized_objects(ASSETS_PATH)
    kr_all = set()
    per_asset = {}
    for pid in KR_REACHABLE_PIDS:
        cs = extract_chars(data, objs, pid)
        kr_all |= cs
        hangul_cnt = sum(1 for c in cs if 0xAC00 <= ord(c) <= 0xD7A3)
        per_asset[str(pid)] = {"total": len(cs), "hangul": hangul_cnt}

    sc_all = set()
    for pid in SC_FALLBACK_PIDS:
        sc_all |= extract_chars(data, objs, pid)

    all_reachable = kr_all | sc_all
    hangul = sorted(c for c in kr_all if 0xAC00 <= ord(c) <= 0xD7A3)
    non_hangul = sorted(c for c in all_reachable if not (0xAC00 <= ord(c) <= 0xD7A3))
    lang_fallback_chars = sorted(extract_chars(data, objs, 387))

    assert len(hangul) == 1986, f"Expected 1986 Hangul syllables, got {len(hangul)}"

    payload = {
        "source": "The Executive_Data/sharedassets3.assets",
        "kr_pids": KR_REACHABLE_PIDS,
        "sc_fallback_pids": SC_FALLBACK_PIDS,
        "hangul_count": len(hangul),
        "non_hangul_count": len(non_hangul),
        "per_asset_stats": per_asset,
        "language_fallback_chars": lang_fallback_chars,
        "hangul": "".join(hangul),
        "non_hangul": "".join(non_hangul),
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Saved {OUT_PATH}")
    print(f"Hangul={len(hangul)}, Non-Hangul={len(non_hangul)}, LangFallback={lang_fallback_chars}")


if __name__ == "__main__":
    main()
