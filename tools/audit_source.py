import collections
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import DATA_DIR, ROOT

WHITELIST_PATH = os.path.join(ROOT, "whitelist_chars.json")


def load_csv(rel):
    p = os.path.join(DATA_DIR, rel)
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def main():
    wl = json.load(open(WHITELIST_PATH, "r", encoding="utf-8"))
    wl_hangul = set(wl["hangul"])

    # 1. Check Shared/Localization.csv for ALL potential issues
    h, srows = load_csv(r"Shared\Localization\Localization.csv")
    en_i, ko_i = h.index("en"), h.index("ko")

    print("=== SHARED AUDIT ===")
    # A. Term inconsistencies
    patterns = [
        ("사이다", r"사이다(?!\s*리필)"),
        ("Soda/Sodameter/Avocado EN", r"\b(?:Soda|Sodameter|Avocado)\b"),
        ("명성(Prestige)", r"명성"),
        ("박스오피스(붙여씀)", r"박스오피스"),
        ("비평가", r"비평가"),
        ("끝없는 모드", r"끝없는\s*모드"),
        ("ROMYS", r"ROMYS"),
        ("하십시오/세요", r"하십시오"),
        ("해요체(~요)", r"(?:해요|예요|이에요|어요|아요)[.!?]?\s*$"),
        ("해라체(non-Review)", r"(?:한다|된다|이다|했다|였다|있다|없다|는다)[.!?]?\s*$"),
        ("귀하", r"귀하"),
        ("당신의", r"당신의"),
        ("중문문장부호", r"[。、，：；？！]"),
        ("고정조사({0..5}뒤)", r"\{[0-5]\}(?:[은는이가을를와과]|으로|로)(?!\()"),
        ("어색한 ~하다 버튼", r"(?:하기|선택|재개|연기)하다$|하다$"),
        ("TBD/빈칸/중복따옴표", r'^"|"$|\bTBD\b|\{movie title\}'),
    ]
    for label, pat in patterns:
        hits = []
        rx = re.compile(pat)
        for idx, r in enumerate(srows, 2):
            k, en, ko = r[0], r[en_i], r[ko_i]
            if label == "해라체(non-Review)" and k.startswith(("Reviews.", "IP.")):
                continue
            if label == "명성(Prestige)" and not re.search(r"prestige", en, re.I):
                continue
            if rx.search(ko):
                hits.append((idx, k, en, ko))
        print(f"  [{label:26s}]: {len(hits):3d} hits")
        for idx, k, en, ko in hits[:5]:
            print(f"      L{idx:4d} {k:40s} | EN={en[:45]!r} | KO={ko[:50]!r}")

    # B. Check Hollywood Movies defects breakdown
    _, hrows = load_csv(r"Hollywood\Localization\Localization - Hollywood Movies.csv")
    hw_bad = []
    for idx, r in enumerate(hrows, 2):
        k, en, ko = r[0], r[1], r[8]
        has_kr = bool(re.search(r"[가-힣]", ko))
        has_lat3 = bool(re.search(r"[A-Za-z]{3,}", ko))
        if not has_kr and re.search(r"[A-Za-z]", en):
            hw_bad.append(("no_hangul", idx, k, en, ko))
        elif "->" in ko or "한국어로" in ko or "in Korean" in ko:
            hw_bad.append(("llm_leak", idx, k, en, ko))
        elif has_lat3:
            hw_bad.append(("has_latin3", idx, k, en, ko))
        elif re.search(r"[\u4e00-\u9fff\u3040-\u30ff]", ko):
            hw_bad.append(("cjk_kana", idx, k, en, ko))
    cnt = collections.Counter(x[0] for x in hw_bad)
    print("\n=== HOLLYWOOD MOVIES DEFECTS ===")
    print("  Counts:", dict(cnt), "| TOTAL:", len(hw_bad))
    for cat in ("llm_leak", "cjk_kana", "has_latin3"):
        sub = [x for x in hw_bad if x[0] == cat]
        print(f"  Sample {cat} ({len(sub)}):")
        for _, idx, k, en, ko in sub[:8]:
            print(f"    L{idx:4d} {k} | EN={en!r} | KO={ko!r}")

    # C. Check SandboxMovies for suspicious literal translations or oddities
    _, sbm = load_csv(r"Shared\Localization\Localization - SandboxMovies.csv")
    print(f"\n=== SANDBOX MOVIES ({len(sbm)} rows) ===")
    bad_sb = [r for r in sbm if re.search(r"[A-Za-z]{2,}", r[8]) or "->" in r[8]]
    print(f"  Latin>=2 in KO: {len(bad_sb)}")

    # D. Check IPlicenses for English leaks or oddities
    _, ip = load_csv(r"Shared\Localization\Localization - IPlicenses.csv")
    print(f"\n=== IP LICENSES ({len(ip)} rows) ===")
    ip_titles = [r for r in ip if r[0].lower().startswith("ip.title.")]
    ip_descs = [r for r in ip if r[0].lower().startswith("ip.desc.")]
    ip_lat = [r for r in ip if re.search(r"[A-Za-z]{3,}", r[8])]
    print(f"  Titles: {len(ip_titles)}, Descs: {len(ip_descs)}, KO w/ Latin>=3: {len(ip_lat)}")
    for r in ip_lat[:15]:
        print(f"    {r[0]:24s} | EN={r[1][:45]!r} | KO={r[8][:45]!r}")


if __name__ == "__main__":
    main()
