import csv
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import DATA_DIR, ROOT

WORK_DIR = os.path.join(ROOT, "work")
MODS_DIR = os.path.join(ROOT, "mods")


def load_source_ko(rel):
    p = os.path.join(DATA_DIR, rel)
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    h = rows[0]
    ko_i = h.index("ko")
    out = {}
    for r in rows[1:]:
        if r and r[0].strip():
            out[r[0].strip().lower()] = (r[0].strip(), r[ko_i] if len(r) > ko_i else "")
    return out


def write_diff_csv(out_path, overrides, src_map, extra_keys=None):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    extra_keys = extra_keys or set()
    rows = [["id", "ko"]]
    # Maintain deterministic order: source order first, then extras
    seen = set()
    overrides_low = {k.lower(): (k, v) for k, v in overrides.items()}
    written = 0
    for k_low, (orig_id, orig_ko) in src_map.items():
        if k_low in overrides_low:
            _, new_ko = overrides_low[k_low]
            seen.add(k_low)
            if new_ko != orig_ko:
                rows.append([orig_id, new_ko])
                written += 1
    for k_low, (orig_k, new_ko) in sorted(overrides_low.items()):
        if k_low not in seen:
            if orig_k in extra_keys or k_low in extra_keys:
                rows.append([orig_k, new_ko])
                written += 1
            else:
                raise KeyError(f"Unknown key {orig_k} not in source CSV or extra_keys")

    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerows(rows)
    print(f"Wrote {out_path} ({written} override rows)")
    return written


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=4)


REPO_URL = "https://github.com/dutchshelljoa-ai/the-executive-ko-patch"
WORKSHOP_IDS_PATH = os.path.join(WORK_DIR, "steam_workshop_ids.json")

SUITE_MODULES = [
    ("TheExecutive_KO_Core", "1/4 코어 (Core · 27행)", "메뉴 · 설정 · 난이도 · 모드 UI"),
    ("TheExecutive_KO_Shared", "2/4 핵심 UI · 사건 · IP (Shared · 1,604행)", "용어 통일 · 사건 · IP · 샌드박스"),
    ("TheExecutive_KO_Hollywood", "3/4 할리우드 (Hollywood · 1,343행)", "파손 영화 1,285편 복구 · 배급사 57곳"),
    ("TheExecutive_KO_Chinawood", "4/4 차이나우드 (Chinawood · 6,423행)", "미번역 영화 6,361편 완역 · 배급사 62곳"),
]


def load_workshop_ids():
    if not os.path.isfile(WORKSHOP_IDS_PATH):
        return {}
    with open(WORKSHOP_IDS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def workshop_url(item_id):
    return f"https://steamcommunity.com/sharedfiles/filedetails/?id={item_id}"


def format_steam_description(summary, bullets, current_idx, workshop_ids=None):
    workshop_ids = workshop_ids or {}
    bullet_lines = "\n".join(f"[*]{b}" for b in bullets)
    suite_lines = []
    for idx, (mod_key, label, scope) in enumerate(SUITE_MODULES):
        marker = " [b]◀ 현재 모드[/b]" if idx == current_idx else ""
        wid = workshop_ids.get(mod_key)
        title_part = f"[url={workshop_url(wid)}][b]{label}[/b][/url]" if wid else f"[b]{label}[/b]"
        suite_lines.append(f"[*]{title_part} — {scope}{marker}")
    suite_block = "\n".join(suite_lines)
    col_id = workshop_ids.get("collection")
    col_line = (
        f"\n[*][b]통합 컬렉션:[/b] [url={workshop_url(col_id)}]4종 세트 한 번에 구독하기[/url]"
        if col_id
        else ""
    )
    return (
        f"[b]{summary}[/b]\n\n"
        "[h2]주요 개선 내용[/h2]\n"
        "[list]\n"
        f"{bullet_lines}\n"
        "[/list]\n\n"
        "[h2]4종 세트 구성 (모두 구독 권장)[/h2]\n"
        "[list]\n"
        f"{suite_block}{col_line}\n"
        "[/list]\n\n"
        "[h2]설치 및 안내[/h2]\n"
        "[list]\n"
        "[*]게임 기본 1,986자 정적 폰트 0깨짐 검증 → [b]창작마당 구독만으로[/b] 글자 깨짐(□) 없이 정상 출력\n"
        "[*]원본 Data/ 무수정(Diff 덮어쓰기) · 기존 세이브 및 게임 업데이트 호환\n"
        f"[*]선택형 BepInEx 동적 폰트(직접 입력 11,172자 · 영문 UI '한국어' · 한국식 날짜 · 자동 조사): [url={REPO_URL}]GitHub 저장소 · 원클릭 설치기[/url]\n"
        "[/list]"
    )


def load_json_opt(rel):
    p = os.path.join(WORK_DIR, rel)
    if not os.path.isfile(p):
        raise FileNotFoundError(f"Missing required work file: {p}")
    return json.load(open(p, "r", encoding="utf-8"))


def build_core(workshop_ids=None):
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Core")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "core"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 1/4] 코어 메뉴 & 설정",
            "description": format_steam_description(
                "The Executive 한국어 개선 4종 세트 중 [1/4 코어] 모듈입니다. 메인 메뉴, 난이도, 환경 설정, 모드 UI를 다듬었습니다.",
                [
                    "언어 설정 '한국인' → '한국어' 교정 (영문 UI 드롭다운 안전 유지)",
                    "메뉴·모드 화면 오타('위치ye'), 줄바꿈 기호(\\n) 노출, 샌드박스·베이징 표기 수정",
                    "컨텍스트 이름('코어 (메뉴)') 정비 및 총 27행 교정",
                ],
                0,
                workshop_ids,
            ),
        },
    )
    # Bootstrap context display name to prevent [MK] industry.core in Mods window
    boot_csv = os.path.join(mdir, "Bootstrap", "Localization", "CoreContext.csv")
    os.makedirs(os.path.dirname(boot_csv), exist_ok=True)
    with open(boot_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(["id", "en", "ko"])
        w.writerow(["industry.core", "Core (Menus)", "코어 (메뉴)"])

    src = load_source_ko(r"Core\Localization\Localization.csv")
    ov = load_json_opt("core_overrides.json")
    write_diff_csv(
        os.path.join(mdir, "Localization", "Core_ko.csv"),
        ov,
        src,
        extra_keys={"mods.context.core"},
    )


def build_shared(workshop_ids=None):
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Shared")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "shared"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 2/4] 핵심 UI · 사건 · IP",
            "description": format_steam_description(
                "The Executive 한국어 개선 4종 세트 중 [2/4 핵심 UI · 사건 · IP] 모듈입니다. 핵심 용어와 인게임 텍스트 1,604행을 교정했습니다.",
                [
                    "핵심 용어 통일: 소다미터/소다 점수, 아보카도, 평판, 무한 모드, 로미상, 박스 오피스, 평론가",
                    "번역 누락, 깨진 플레이스홀더({movie title}→{2}), 하드코딩(TIM→{0}), 사건·튜토리얼 AI번역 윤문",
                    "IP 라이선스(1,286행) 및 샌드박스 영화(208행, Locket→로켓 펜던트 등) 교정",
                ],
                1,
                workshop_ids,
            ),
        },
    )
    src_main = load_source_ko(r"Shared\Localization\Localization.csv")
    ov_main = load_json_opt("shared_main_overrides.json")
    write_diff_csv(os.path.join(mdir, "Localization", "Shared_Main_ko.csv"), ov_main, src_main)

    src_ip = load_source_ko(r"Shared\Localization\Localization - IPlicenses.csv")
    ov_ip = load_json_opt("shared_ip_overrides.json")
    write_diff_csv(os.path.join(mdir, "Localization", "Shared_IP_ko.csv"), ov_ip, src_ip)

    src_sb = load_source_ko(r"Shared\Localization\Localization - SandboxMovies.csv")
    ov_sb = load_json_opt("shared_sandbox_overrides.json")
    write_diff_csv(os.path.join(mdir, "Localization", "Shared_Sandbox_ko.csv"), ov_sb, src_sb)


def build_hollywood(workshop_ids=None):
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Hollywood")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "hollywood"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 3/4] 할리우드 영화 & 배급사",
            "description": format_steam_description(
                "The Executive 한국어 개선 4종 세트 중 [3/4 할리우드] 모듈입니다. 파손된 할리우드 영화 제목과 미국 배급사 총 1,343행을 복구했습니다.",
                [
                    "로마자·미번역·LLM 설명문·한자 혼입으로 파손된 할리우드 영화 제목 1,285편 복구",
                    "미국 패러디 배급사 57곳 자연스러운 한국어 명칭으로 번역",
                    "감독 이름 화살표 잔재 버그 1건 수정",
                ],
                2,
                workshop_ids,
            ),
        },
    )
    src_mov = load_source_ko(r"Hollywood\Localization\Localization - Hollywood Movies.csv")
    ov_mov = load_json_opt("hollywood_movies_overrides.json")
    write_diff_csv(os.path.join(mdir, "Localization", "Hollywood_Movies_ko.csv"), ov_mov, src_mov)

    src_dist = load_source_ko(r"Hollywood\Localization\Localization - US Distributors.csv")
    src_tal = load_source_ko(r"Hollywood\Localization\Localization - Hollywood Talents.csv")
    ov_extra = load_json_opt("hollywood_extra_overrides.json")
    ov_dist = {k: v for k, v in ov_extra.items() if k.lower() in src_dist}
    ov_tal = {k: v for k, v in ov_extra.items() if k.lower() in src_tal}
    write_diff_csv(os.path.join(mdir, "Localization", "Hollywood_Distributors_ko.csv"), ov_dist, src_dist)
    write_diff_csv(os.path.join(mdir, "Localization", "Hollywood_Talents_ko.csv"), ov_tal, src_tal)


def build_chinawood(workshop_ids=None):
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Chinawood")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "chinawood"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 4/4] 차이나우드 전면 한글화",
            "description": format_steam_description(
                "The Executive 한국어 개선 4종 세트 중 [4/4 차이나우드] 모듈입니다. 100% 영문 미번역이던 차이나우드 데이터 6,423행을 전면 한글화했습니다.",
                [
                    "차이나우드 영화 제목 6,361편 전면 한글화 (중문 원제·영제 대조 및 국내 개봉명 반영)",
                    "중국 배급사 62곳 한국어화",
                    "CJK/가나 및 미지원 한자 혼입 0건 — 바닐라 정적 폰트 완벽 호환",
                ],
                3,
                workshop_ids,
            ),
        },
    )
    src_mov = load_source_ko(r"Chinawood\Localization\Localization - Chinawood Movies.csv")
    ov_mov = load_json_opt("chinawood_movies_overrides.json")
    write_diff_csv(os.path.join(mdir, "Localization", "Chinawood_Movies_ko.csv"), ov_mov, src_mov)

    src_dist = load_source_ko(r"Chinawood\Localization\Localization - China Distributors.csv")
    ov_dist = load_json_opt("chinawood_distributors_overrides.json")
    write_diff_csv(os.path.join(mdir, "Localization", "Chinawood_Distributors_ko.csv"), ov_dist, src_dist)


def main():
    workshop_ids = load_workshop_ids()
    build_core(workshop_ids)
    build_shared(workshop_ids)
    build_hollywood(workshop_ids)
    build_chinawood(workshop_ids)
    print("All 4 Workshop mods built successfully.")


if __name__ == "__main__":
    main()
