import argparse
import collections
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import DATA_DIR, ROOT

WHITELIST_PATH = os.path.join(ROOT, "whitelist_chars.json")
GLOSSARY_PATH = os.path.join(ROOT, "glossary.json")

MOD_SPECS = {
    "TheExecutive_KO_Core": {
        "context": "core",
        "source_csvs": [
            os.path.join(DATA_DIR, "Core", "Localization", "Localization.csv"),
        ],
        "allow_bootstrap_keys": {"industry.core"},
        "allow_extra_loc_keys": {"mods.context.core"},
    },
    "TheExecutive_KO_Shared": {
        "context": "shared",
        "source_csvs": [
            os.path.join(DATA_DIR, "Shared", "Localization", "Localization.csv"),
            os.path.join(DATA_DIR, "Shared", "Localization", "Localization - IPlicenses.csv"),
            os.path.join(DATA_DIR, "Shared", "Localization", "Localization - SandboxMovies.csv"),
        ],
        "allow_bootstrap_keys": set(),
        "allow_extra_loc_keys": set(),
    },
    "TheExecutive_KO_Hollywood": {
        "context": "hollywood",
        "source_csvs": [
            os.path.join(DATA_DIR, "Hollywood", "Localization", "Localization - Hollywood Movies.csv"),
            os.path.join(DATA_DIR, "Hollywood", "Localization", "Localization - US Distributors.csv"),
            os.path.join(DATA_DIR, "Hollywood", "Localization", "Localization - Hollywood Talents.csv"),
        ],
        "allow_bootstrap_keys": set(),
        "allow_extra_loc_keys": set(),
    },
    "TheExecutive_KO_Chinawood": {
        "context": "chinawood",
        "source_csvs": [
            os.path.join(DATA_DIR, "Chinawood", "Localization", "Localization - Chinawood Movies.csv"),
            os.path.join(DATA_DIR, "Chinawood", "Localization", "Localization - China Distributors.csv"),
            os.path.join(DATA_DIR, "Chinawood", "Localization", "Localization - Chinawood Talents.csv"),
        ],
        "allow_bootstrap_keys": set(),
        "allow_extra_loc_keys": set(),
    },
}

TOKEN_RE = re.compile(r"\{[^}]*\}|<[^>]+>")
BRACED_RE = re.compile(r"\{[^}]*\}")
HANGUL_RE = re.compile(r"[가-힣]")
CJK_KANA_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff]")


def load_source_map(paths):
    # Note: duplicates inside a source file follow LocDB.Append overwrite order (later wins)
    records = {}
    for p in paths:
        with open(p, "r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        h = rows[0]
        en_i = h.index("en")
        ko_i = h.index("ko")
        for r in rows[1:]:
            if not r or not r[0].strip():
                continue
            k_low = r[0].strip().lower()
            en = r[en_i] if len(r) > en_i else ""
            ko = r[ko_i] if len(r) > ko_i else ""
            records[k_low] = {
                "id": r[0].strip(),
                "en": en,
                "ko": ko,
                "file": os.path.basename(p),
            }
    return records


def extract_tokens(s):
    return collections.Counter(TOKEN_RE.findall(s or ""))


def is_valid_movie_ko(en, ko):
    # Must contain Hangul unless EN itself has no Latin letters (e.g. "2046", "300") or is single known symbol
    if CJK_KANA_RE.search(ko):
        return False, "CJK/Kana leak"
    if not HANGUL_RE.search(ko):
        if re.search(r"[A-Za-z]", en):
            return False, "No Hangul in movie title"
    # Reject leftover LLM/romanized cues
    if "->" in ko or "in Korean" in ko or "한국어로" in ko:
        return False, "LLM artifact"
    # Reject suspicious long English phrases >= 2 words
    if re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{3,}", ko):
        # Allow rare known short cases? Actually movies shouldn't have multi-word English phrases
        return False, "Multi-word Latin in KO"
    return True, ""


def validate_target(target_dir):
    with open(WHITELIST_PATH, "r", encoding="utf-8") as f:
        wl = json.load(f)
    wl_hangul = set(wl["hangul"])
    wl_all = wl_hangul | set(wl["non_hangul"]) | {"\r", "\n", "\t"}

    with open(GLOSSARY_PATH, "r", encoding="utf-8") as f:
        glossary = json.load(f)
    forbidden = glossary["forbidden_patterns"]

    errors = []
    warnings = []
    summary = {}

    for mod_name, spec in MOD_SPECS.items():
        mod_dir = os.path.join(target_dir, mod_name)
        mod_errors = []
        mod_warnings = []

        if not os.path.isdir(mod_dir):
            errors.append(f"[{mod_name}] Missing directory: {mod_dir}")
            continue

        # Gate 7: Workshop required files
        meta_path = os.path.join(mod_dir, "Metadata.json")
        sp_path = os.path.join(mod_dir, "SteamParams.json")
        prev_path = os.path.join(mod_dir, "SteamPreview.png")
        for req in (meta_path, sp_path, prev_path):
            if not os.path.isfile(req):
                mod_errors.append(f"Gate7: Missing {os.path.basename(req)}")

        if os.path.isfile(meta_path):
            try:
                meta = json.load(open(meta_path, "r", encoding="utf-8"))
                if meta.get("type") != "mod" or meta.get("context") != spec["context"]:
                    mod_errors.append(f"Gate7: Metadata mismatch {meta}")
            except Exception as e:
                mod_errors.append(f"Gate7: Metadata parse error {e}")

        if os.path.isfile(sp_path):
            try:
                sp = json.load(open(sp_path, "r", encoding="utf-8"))
                title = sp.get("title")
                desc = sp.get("description")
                if not title or not desc:
                    mod_errors.append("Gate7: SteamParams missing title/description")
                else:
                    bad_sp_hangul = sorted({ch for ch in title if 0xAC00 <= ord(ch) <= 0xD7A3 and ch not in wl_hangul})
                    if bad_sp_hangul:
                        mod_errors.append(
                            f"Gate7: Out-of-1986 Hangul in SteamParams title: {''.join(bad_sp_hangul)} | {title}"
                        )
            except Exception as e:
                mod_errors.append(f"Gate7: SteamParams parse error {e}")

        if os.path.isfile(prev_path):
            sz = os.path.getsize(prev_path)
            if sz >= 1024 * 1024 or sz < 1000:
                mod_errors.append(f"Gate7: SteamPreview.png invalid size {sz}")
            else:
                try:
                    from PIL import Image
                    with Image.open(prev_path) as im:
                        if im.size != (512, 512):
                            mod_errors.append(f"Gate7: SteamPreview.png size {im.size} != (512,512)")
                except Exception as e:
                    mod_errors.append(f"Gate7: SteamPreview.png invalid image {e}")

        # Collect CSVs in Localization/ and Bootstrap/Localization/
        loc_files = []
        loc_dir = os.path.join(mod_dir, "Localization")
        if os.path.isdir(loc_dir):
            for fn in sorted(os.listdir(loc_dir)):
                if fn.lower().endswith(".csv"):
                    loc_files.append(("loc", os.path.join(loc_dir, fn)))
        boot_loc_dir = os.path.join(mod_dir, "Bootstrap", "Localization")
        if os.path.isdir(boot_loc_dir):
            for fn in sorted(os.listdir(boot_loc_dir)):
                if fn.lower().endswith(".csv"):
                    loc_files.append(("bootstrap", os.path.join(boot_loc_dir, fn)))

        if not any(kind == "loc" for kind, _ in loc_files):
            mod_errors.append("Gate1: No CSV files in Localization/")

        src_map = load_source_map(spec["source_csvs"])
        seen_keys = {}
        merged_ko = {k: v["ko"] for k, v in src_map.items()}
        override_count = 0

        for kind, cpath in loc_files:
            fn = os.path.basename(cpath)
            try:
                with open(cpath, "r", encoding="utf-8-sig", newline="") as f:
                    rows = list(csv.reader(f))
            except Exception as e:
                mod_errors.append(f"Gate1: CSV read failure {fn}: {e}")
                continue
            if not rows:
                mod_errors.append(f"Gate1: Empty CSV {fn}")
                continue
            header = rows[0]
            if kind == "loc":
                if header != ["id", "ko"]:
                    mod_errors.append(f"Gate1: {fn} header {header} != ['id', 'ko']")
                    continue
                expected_cols = 2
                ko_idx = 1
            else:
                if "id" not in header or "ko" not in header:
                    mod_errors.append(f"Gate1: Bootstrap {fn} invalid header {header}")
                    continue
                expected_cols = len(header)
                ko_idx = header.index("ko")

            for ln, r in enumerate(rows[1:], start=2):
                if len(r) != expected_cols:
                    mod_errors.append(f"Gate1: {fn} L{ln} col count {len(r)} != {expected_cols}")
                    continue
                key = r[0].strip()
                k_low = key.lower()
                ko = r[ko_idx]
                if not key:
                    mod_errors.append(f"Gate1: {fn} L{ln} empty key")
                    continue
                if not ko.strip():
                    mod_errors.append(f"Gate1: {fn} L{ln} ({key}) empty ko")
                    continue
                if kind == "loc":
                    if k_low in seen_keys:
                        mod_errors.append(f"Gate1: Duplicate key {key} in {fn} L{ln} (prev {seen_keys[k_low]})")
                        continue
                    seen_keys[k_low] = f"{fn}:L{ln}"
                    override_count += 1

                    # Gate 2: key exists in source
                    if k_low not in src_map and k_low not in spec["allow_extra_loc_keys"]:
                        mod_errors.append(f"Gate2: Unknown key {key} in {fn} L{ln}")
                        continue
                    if k_low in src_map:
                        merged_ko[k_low] = ko
                        en = src_map[k_low]["en"]
                        # Gate 3: tokens & tags & escapes
                        # Explicit allowance for two verified upstream EN bugs fixed in KO:
                        # 1) Incidents.incident-haunted-set-embrace-success: EN has {movie title} instead of {2}
                        # 2) Incidents.incident-upset-crew-bad-press: EN hardcoded studio name TIM instead of {0}
                        en_tokens = extract_tokens(en)
                        ko_tokens = extract_tokens(ko)
                        if k_low == "incidents.incident-haunted-set-embrace-success":
                            if "{movie title}" in en_tokens:
                                en_tokens["{movie title}"] -= 1
                                if en_tokens["{movie title}"] <= 0:
                                    del en_tokens["{movie title}"]
                                en_tokens["{2}"] += 1
                        elif k_low == "incidents.incident-upset-crew-bad-press":
                            if "{0}" in ko_tokens and "{0}" not in en_tokens:
                                en_tokens["{0}"] = ko_tokens["{0}"]
                        if en_tokens != ko_tokens:
                            mod_errors.append(
                                f"Gate3: Token/tag diff {key} ({fn}:L{ln}): EN={dict(en_tokens)} KO={dict(ko_tokens)}"
                            )
                        for tok in BRACED_RE.findall(ko):
                            if tok not in {"{0}", "{1}", "{2}", "{3}", "{4}", "{5}"}:
                                mod_errors.append(f"Gate3: Invalid braced token {tok} in {key}")
                        if ko.count("{") != ko.count("}"):
                            mod_errors.append(f"Gate3: Unbalanced braces in {key}")
                        if "\\n" in ko or "\\r" in ko:
                            mod_errors.append(f"Gate3: Literal escape \\n/\\r in {key}")
                        if len(ko) >= 2 and ko.startswith('"') and ko.endswith('"'):
                            mod_errors.append(f"Gate3: Outer stray quotes in {key}: {ko[:60]}")
                else:
                    if k_low not in spec["allow_bootstrap_keys"]:
                        mod_errors.append(f"Gate2: Unexpected bootstrap key {key}")

                # Gate 4: 1986 Hangul whitelist check (strip TMP rich tags first)
                ko_stripped = re.sub(r"<[^>]+>", "", ko)
                bad_hangul = sorted({ch for ch in ko_stripped if 0xAC00 <= ord(ch) <= 0xD7A3 and ch not in wl_hangul})
                if bad_hangul:
                    mod_errors.append(
                        f"Gate4: Out-of-1986 Hangul in {key} ({fn}:L{ln}): {''.join(bad_hangul)} | KO={ko[:60]}"
                    )
                # Also check non-Hangul non-ASCII characters not in wl_all (warn or error for CJK/Kana)
                if CJK_KANA_RE.search(ko_stripped):
                    mod_errors.append(f"Gate4/6: CJK/Kana character in {key}: {ko[:60]}")
                bad_other = sorted({ch for ch in ko_stripped if ch not in wl_all and not (0xAC00 <= ord(ch) <= 0xD7A3)})
                if bad_other:
                    mod_warnings.append(f"Non-whitelist symbol in {key}: {bad_other}")

                # Gate 5: forbidden terms (skip Settings.Language.* and Reviews.* quotes if needed)
                if not k_low.startswith("settings.language."):
                    for fb in forbidden:
                        if fb in ko:
                            # Exception: Allow '사이다' only inside Reviews.A.Comedy.11 if it's drink, wait glossary forbids '사이다미터', '사이다 점수', '사이다 <'
                            mod_errors.append(f"Gate5: Forbidden pattern {fb!r} in {key}: {ko[:80]}")

                # Check fixed particles right after {0..5} in Core & Shared
                if mod_name in ("TheExecutive_KO_Core", "TheExecutive_KO_Shared"):
                    if re.search(r"\{[0-5]\}(?:[은는이가을를와과]|으로|로)(?!\()", ko):
                        mod_errors.append(f"Gate5: Fixed particle after placeholder in {key}: {ko[:80]}")

        # Gate 5 & 6 on MERGED result (so untouched vanilla rows also can't violate Gate 5/6!)
        for k_low, rec in src_map.items():
            ko = merged_ko[k_low]
            en = rec["en"]
            if mod_name in ("TheExecutive_KO_Core", "TheExecutive_KO_Shared"):
                if en.strip() and not ko.strip():
                    mod_errors.append(f"Gate1(merged): Empty KO for {rec['id']}")
                if not k_low.startswith("settings.language."):
                    for fb in forbidden:
                        if fb in ko:
                            mod_errors.append(f"Gate5(merged): Forbidden {fb!r} in {rec['id']}: {ko[:80]}")
                if re.search(r"\{[0-5]\}(?:[은는이가을를와과]|으로|로)(?!\()", ko):
                    mod_errors.append(f"Gate5(merged): Fixed particle after placeholder in {rec['id']}: {ko[:80]}")

            if k_low.startswith("movie.title.") and mod_name in ("TheExecutive_KO_Hollywood", "TheExecutive_KO_Chinawood"):
                ok, reason = is_valid_movie_ko(en, ko)
                if not ok:
                    mod_errors.append(f"Gate6(merged): {rec['id']} [{reason}] EN={en!r} | KO={ko!r}")

        summary[mod_name] = {
            "overrides": override_count,
            "errors": len(mod_errors),
            "warnings": len(mod_warnings),
        }
        errors.extend([f"[{mod_name}] {e}" for e in mod_errors])
        warnings.extend([f"[{mod_name}] {w}" for w in mod_warnings])

    print("=== 7-Gate Validation Summary ===")
    for mn, st in summary.items():
        status = "PASS" if st["errors"] == 0 else "FAIL"
        print(f"  {mn:28s}: {status} | overrides={st['overrides']:5d} | errors={st['errors']:4d} | warnings={st['warnings']:3d}")
    if warnings:
        print(f"\nWarnings ({len(warnings)}, showing up to 15):")
        for w in warnings[:15]:
            print(" ", w)
    if errors:
        print(f"\nErrors ({len(errors)}, showing up to 40):")
        for e in errors[:40]:
            print(" ", e)
        return 1
    print("\nALL 7 GATES PASSED WITH 0 ERRORS.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=os.path.join(ROOT, "mods"))
    args = ap.parse_args()
    sys.exit(validate_target(args.target))
