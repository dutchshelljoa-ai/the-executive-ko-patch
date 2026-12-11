import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT

WORK_DIR = os.path.join(ROOT, "work")
CHUNKS_DIR = os.path.join(WORK_DIR, "chunks")
OUT_CHUNKS_DIR = os.path.join(WORK_DIR, "out_chunks")
WL = json.load(open(os.path.join(ROOT, "whitelist_chars.json"), "r", encoding="utf-8"))
WL_HANGUL = set(WL["hangul"])
CJK_KANA = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff]")


def merge_group(prefix, num_chunks, src_chunk_fmt, out_filename, movie_mode=False):
    merged = {}
    missing_chunks = []
    bad_wl = []
    bad_movie = []

    for i in range(num_chunks):
        src_path = os.path.join(CHUNKS_DIR, src_chunk_fmt.format(i))
        out_path = os.path.join(OUT_CHUNKS_DIR, f"{prefix}_{i:02d}.json" if prefix == "cw" else f"{prefix}_{i}.json")
        if not os.path.isfile(out_path):
            missing_chunks.append(out_path)
            continue
        src_items = json.load(open(src_path, "r", encoding="utf-8"))
        out_map = json.load(open(out_path, "r", encoding="utf-8"))
        for item in src_items:
            k = item["id"]
            if k not in out_map or not str(out_map[k]).strip():
                raise ValueError(f"Missing or empty key {k} in {out_path}")
            val = str(out_map[k]).strip()
            s = re.sub(r"<[^>]+>", "", val)
            miss_h = [c for c in s if 0xAC00 <= ord(c) <= 0xD7A3 and c not in WL_HANGUL]
            if miss_h:
                bad_wl.append((k, "".join(sorted(set(miss_h))), val))
            if CJK_KANA.search(s):
                bad_movie.append((k, "CJK/Kana", val))
            if movie_mode:
                en = item["en"]
                if not re.search(r"[가-힣]", val) and re.search(r"[A-Za-z]", en):
                    bad_movie.append((k, "No Hangul", f"EN={en} | KO={val}"))
                if "->" in val or "in Korean" in val or "한국어로" in val:
                    bad_movie.append((k, "LLM artifact", val))
                if re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{3,}", val):
                    bad_movie.append((k, "Multi-word Latin", f"EN={en} | KO={val}"))
            merged[k] = val

    if missing_chunks:
        print(f"[{prefix}] Incomplete: missing {len(missing_chunks)} chunk(s): {[os.path.basename(x) for x in missing_chunks]}")
        return False

    print(f"[{prefix}] Merged {len(merged)} keys. bad_wl={len(bad_wl)}, bad_movie={len(bad_movie)}")
    for x in bad_wl[:15]:
        print("  WL VIOLATION:", x)
    for x in bad_movie[:15]:
        print("  QUALITY VIOLATION:", x)
    if bad_wl or bad_movie:
        return False

    dest = os.path.join(WORK_DIR, out_filename)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print(f"[{prefix}] Wrote {dest}")
    return True


def main():
    merge_group("ip", 4, "ip_chunk_{}.json", "shared_ip_overrides.json", movie_mode=False)
    merge_group("hw", 4, "hw_chunk_{}.json", "hollywood_movies_overrides.json", movie_mode=True)
    merge_group("cw", 16, "cw_chunk_{:02d}.json", "chinawood_movies_overrides.json", movie_mode=True)


if __name__ == "__main__":
    main()
