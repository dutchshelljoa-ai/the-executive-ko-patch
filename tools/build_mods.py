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

SUITE_MODULES = [
    ("1/4 코어 (Core · 27행)", "메인 메뉴 · 난이도 · 설정 · 모드 UI"),
    ("2/4 핵심 UI · 사건 · IP (Shared · 1,604행)", "용어 통일 · 사건 · 튜토리얼 · IP · 샌드박스"),
    ("3/4 할리우드 (Hollywood · 1,343행)", "파손 영화 1,285편 복구 · 미국 배급사 57곳 · 감독명 1건"),
    ("4/4 차이나우드 (Chinawood · 6,423행)", "미번역 영화 6,361편 완역 · 중국 배급사 62곳"),
]


def format_steam_description(summary, bullets, current_idx):
    bullet_lines = "\n".join(f"[*]{b}" for b in bullets)
    suite_lines = []
    for idx, (label, scope) in enumerate(SUITE_MODULES):
        marker = " [b]◀ 현재 모듈[/b]" if idx == current_idx else ""
        suite_lines.append(f"[*][b]{label}[/b] — {scope}{marker}")
    suite_block = "\n".join(suite_lines)
    return (
        f"[b]{summary}[/b]\n\n"
        "[h2]주요 개선 사항[/h2]\n"
        "[list]\n"
        f"{bullet_lines}\n"
        "[/list]\n\n"
        "[h2]함께 구독할 4종 구성[/h2]\n"
        "[list]\n"
        f"{suite_block}\n"
        "[/list]\n\n"
        "[h2]특징 및 호환성[/h2]\n"
        "[list]\n"
        "[*]1,986자 정적 폰트 무결점 검증 → [b]창작마당 단독 구독만으로[/b] 글자 깨짐(□) 없음\n"
        "[*]원본 Data/ 무수정 · 기존 세이브 및 게임 업데이트 호환\n"
        "[/list]\n\n"
        "[h2]선택형 확장 (BepInEx 동적 폰트 & UX)[/h2]\n"
        "11,172자 직접 입력 한글 렌더링, 영문 UI 상태 언어 드롭다운 '한국어' 표기, 한국식 날짜 어순(1970년 1월), 동적 조사 자동 보정이 추가로 필요하면 아래 GitHub에서 선택형 애드온을 받을 수 있습니다.\n"
        f"[url={REPO_URL}]GitHub 저장소 · 원클릭 설치기[/url]"
    )


def load_json_opt(rel):
    p = os.path.join(WORK_DIR, rel)
    if not os.path.isfile(p):
        raise FileNotFoundError(f"Missing required work file: {p}")
    return json.load(open(p, "r", encoding="utf-8"))


def build_core():
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Core")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "core"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 패치 1/4] 코어 메뉴 & 설정 (Korean Improvement - Core)",
            "description": format_steam_description(
                "The Executive 한국어 개선 패치 4종 컬렉션 중 [1/4 코어] 모듈입니다. 메인 메뉴, 난이도 선택, 환경 설정, 모드 관리자 UI를 교정합니다.",
                [
                    "언어 설정 '한국인' → '한국어' 교정 (영문 UI 드롭다운 안전 유지)",
                    "메인 메뉴·모드 창 오타(`위치ye`) 및 리터럴 줄바꿈(`\\n`) 노출 수정",
                    "샌드박스 난이도 안내, 베이징 표기, 컨텍스트 이름(`코어 (메뉴)`) 정비",
                ],
                0,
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


def build_shared():
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Shared")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "shared"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 패치 2/4] 핵심 UI · 튜토리얼 · IP (Korean Improvement - Shared)",
            "description": format_steam_description(
                "The Executive 한국어 개선 패치 4종 컬렉션 중 [2/4 핵심 UI · 사건 · IP] 모듈입니다. 본편 핵심 용어와 인게임 텍스트 전반을 통일·윤문합니다.",
                [
                    "핵심 용어 통일: 소다미터/소다 점수, 아보카도, 평판, 무한 모드, 로미상, 박스 오피스, 평론가",
                    "번역 누락 보완, 깨진 플레이스홀더({movie title} → {2})·하드코딩(TIM → {0}) 및 오역 교정",
                    "어색한 기계번역 사건·튜토리얼·IP UI 문장 전면 윤문",
                    "IP 라이선스(1,286행) 및 샌드박스 영화(208행, Locket → 로켓 펜던트 등) 교정",
                ],
                1,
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


def build_hollywood():
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Hollywood")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "hollywood"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 패치 3/4] 할리우드 영화 & 배급사 (Korean Improvement - Hollywood)",
            "description": format_steam_description(
                "The Executive 한국어 개선 패치 4종 컬렉션 중 [3/4 할리우드] 모듈입니다. 파손된 할리우드 영화 제목과 미국 배급사 명칭을 전면 복구합니다.",
                [
                    "바닐라에서 로마자·미번역·LLM 설명문·한자 혼입으로 파손된 할리우드 영화 제목 1,285편 복구",
                    "미국 패러디 배급사 57곳 한국어화 (국내 관용 표기·패러디 감각 반영)",
                    "감독 이름 화살표 잔재 버그 1건 수정",
                ],
                2,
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


def build_chinawood():
    mdir = os.path.join(MODS_DIR, "TheExecutive_KO_Chinawood")
    write_json(os.path.join(mdir, "Metadata.json"), {"type": "mod", "context": "chinawood"})
    write_json(
        os.path.join(mdir, "SteamParams.json"),
        {
            "title": "[한국어 개선 패치 4/4] 차이나우드 전면 한글화 (Korean Improvement - Chinawood)",
            "description": format_steam_description(
                "The Executive 한국어 개선 패치 4종 컬렉션 중 [4/4 차이나우드] 모듈입니다. 바닐라에서 100% 영문 미번역 상태였던 차이나우드 데이터를 전면 한글화합니다.",
                [
                    "차이나우드 영화 제목 6,361편 전면 한글화 (중문 원제·영제 대조 및 국내 개봉명 반영)",
                    "중국 배급사 62곳 한국어화",
                    "CJK/가나 누출 및 미지원 문자 0건으로 바닐라 폰트에서도 깔끔하게 출력",
                ],
                3,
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
    build_core()
    build_shared()
    build_hollywood()
    build_chinawood()
    print("All 4 Workshop mods built successfully.")


if __name__ == "__main__":
    main()
