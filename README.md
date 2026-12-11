![The Executive 한국어 개선 패치](workshop/SteamCollection_Banner.png)

# The Executive 한국어 개선 패치 (방식 B)

**Steam 창작마당 호환 4종 모드(총 9,397행)**와 **선택형 BepInEx 동적 폰트 & UX 플러그인**을 결합한 *The Executive: Movie Studio Tycoon* 한국어 개선 패치입니다.

- **바닐라 100% 호환:** 4종 모드 전체가 원본 게임 정적 폰트의 **1,986자 한글 화이트리스트**를 전수 통과해, BepInEx 없이 창작마당/로컬 모드만으로도 글자 깨짐(`□`) 없이 동작합니다.
- **비파괴 Diff 구조:** 게임 원본 `Data/` 폴더는 일절 수정하지 않으며, 변경된 행만 `id,ko` 형식으로 덮어씁니다.
- **선택형 동적 폰트 & UX 확장:** BepInEx 애드온을 함께 설치하면 11,172자 전체 한글 동적 렌더링(직접 입력 지원), 영문 UI 드롭다운 `한국어` 표기, 한국식 날짜 어순, 동적 조사 자동 보정까지 적용됩니다.

---

## Steam 창작마당 바로가기

| 모듈 | 창작마당 링크 |
|---|---|
| **1/4 코어 메뉴 & 설정** (`Core`) | https://steamcommunity.com/sharedfiles/filedetails/?id=3854359629 |
| **2/4 핵심 UI · 사건 · IP** (`Shared`) | https://steamcommunity.com/sharedfiles/filedetails/?id=3854359658 |
| **3/4 할리우드 영화 & 배급사** (`Hollywood`) | https://steamcommunity.com/sharedfiles/filedetails/?id=3854359691 |
| **4/4 차이나우드 전면 한글화** (`Chinawood`) | https://steamcommunity.com/sharedfiles/filedetails/?id=3854359720 |
| **4종 통합 컬렉션** *(모두 구독)* | https://steamcommunity.com/sharedfiles/filedetails/?id=3854359747 |

*(참고: 통합 컬렉션은 작성자 웹 승인 상태에 따라 공개 전환되며, 개별 4종 모드는 즉시 구독 가능합니다.)*

---

## 1. 원클릭 자동 설치 (추천)

1. [GitHub Releases 최신 릴리스](../../releases/latest)에서 **`Install_TheExecutive_KO.cmd`** 파일을 내려받아 실행합니다.
   - 직접 다운로드: [`Install_TheExecutive_KO.cmd`](../../releases/latest/download/Install_TheExecutive_KO.cmd)
2. 실행하면 Steam 레지스트리 및 `libraryfolders.vdf`를 통해 게임 폴더를 자동 탐지하고, 메뉴에서 원하는 구성을 고를 수 있습니다:
   - **`[1] 4종 한글화 모드 설치`** *(창작마당 호환 / 바닐라 안전, 추천)*
   - **`[2] 4종 모드 + BepInEx 동적 폰트 & UX 애드온 전체 설치`**
   - **`[3] BepInEx 동적 폰트 & UX 애드온만 추가 설치`** *(창작마당 4종 구독자용)*
   - **`[4] 패치 완전 제거 / 원본 상태 복구`** *(모드 4종 및 BepInEx 제거, `Data/` 무수정)*
3. 설치 시 `SHA256SUMS.txt` 기준으로 다운로드 아카이브의 SHA-256 해시를 자동 검증합니다.

### CLI 무인 실행 옵션
```bat
Install_TheExecutive_KO.cmd -Mode Mods -NoPause
Install_TheExecutive_KO.cmd -Mode All -NoPause
Install_TheExecutive_KO.cmd -Mode BepInEx -NoPause
Install_TheExecutive_KO.cmd -Mode Uninstall -NoPause
Install_TheExecutive_KO.cmd -Mode All -GameRoot "D:\Games\The Executive" -NoPause
```

---

## 2. 수동 설치

[Releases](../../releases/latest)에서 ZIP 아카이브를 직접 내려받아 적용할 수도 있습니다.

1. **창작마당 호환 4종 모드 (필수/단독 동작 가능)**
   - [`TheExecutive_KO_Workshop_4Mods_v1.0.zip`](../../releases/latest/download/TheExecutive_KO_Workshop_4Mods_v1.0.zip) 압축을 `<게임 설치 폴더>\Mods\`에 해제하거나 [`release/install_mods.ps1`](release/install_mods.ps1)을 실행합니다.
   - 게임 실행 → **모드 (Mods)** 메뉴에서 4개 모듈이 모두 활성화되어 있는지 확인합니다.
2. **BepInEx 동적 폰트 & UX 애드온 (선택)**
   - [`TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip`](../../releases/latest/download/TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip) 압축을 게임 루트(`The Executive.exe`가 있는 폴더)에 해제하거나 [`release/install_bepinex_addon.ps1`](release/install_bepinex_addon.ps1)을 실행합니다.
   - 제거 시 게임 루트의 `winhttp.dll`, `doorstop_config.ini`, `.doorstop_version`, `BepInEx/` 폴더(및 BepInEx 동봉 `changelog.txt`)를 삭제하면 원복됩니다.

---

## 3. 4종 모드 구성 요약

| 모듈 | `context` | 오버라이드 행 수 | 주요 개선 내용 |
|---|---|---:|---|
| **`TheExecutive_KO_Core`** | `core` | 27행 (+부트스트랩 1행) | 메인 메뉴(`나만의 시놉시스` 리터럴 `\n`, `샌드박스`), 난이도·설정·모드 UI 오타(`위치ye`)·오역 수정, 언어 설정 `한국인` → `한국어` |
| **`TheExecutive_KO_Shared`** | `shared` | 1,604행 | 핵심 용어 통일 (`소다미터/소다 점수`, `아보카도`, `평판`, `무한 모드`, `로미상`, `박스 오피스`, `평론가`), 누락·플레이스홀더(`{movie title}`, `TIM`) 교정, 사건·튜토리얼 전면 윤문, IP 라이선스(1,286행) & 샌드박스 영화(208행, `Locket -> 로켓 펜던트` 등) 교정 |
| **`TheExecutive_KO_Hollywood`** | `hollywood` | 1,343행 | 로마자·미번역·LLM 설명문·한자 혼입 파손 할리우드 영화 1,285편 복구, 미국 패러디 배급사 57곳 한국어화, 감독명 버그 1건 수정 |
| **`TheExecutive_KO_Chinawood`** | `chinawood` | 6,423행 | 100% 영문 미번역 상태였던 차이나우드 영화 6,361편 전면 한글화(중문 원제·영제 대조), 중국 배급사 62곳 한국어화 |
| **합계** | **4종** | **9,397행** | **원본 `Data/` 무수정, 1,986자 정적 폰트 0오류** |

---

## 4. 선택형 BepInEx 동적 폰트 & UX 플러그인

소스: [`bepinex_plugin/Plugin.cs`](bepinex_plugin/Plugin.cs) (`TheExecutive_KO_DynamicFont.dll`)

게임 내에 이미 포함된 `NotoSansKR` 폰트(`NOTOSANSKR-VARIABLEFONT_WGHT 4`)로 런타임 `Dynamic` 멀티아틀라스 `TMP_FontAsset` 폴백을 생성해 붙입니다.

- **11,172자 전체 한글 지원 (`EnableDynamicFont`)**: 플레이어가 직접 입력하는 스튜디오명·영화 제목·시놉시스 및 타 모드 한글까지 깨짐(`□`) 해소
- **영문 UI에서도 `한국어` 표기 (`PatchLanguageDropdownName`)**: 언어 드롭다운에서 한국어 UI 전환 전에도 `한국어`로 표시
- **한국식 날짜 어순 (`PatchKoreanDateFormat`)**: `1월 1970` 대신 `1970년 1월`, `1970년 1분기` 형식으로 출력
- **동적 조사 자동 보정 (`PatchKoreanParticles`)**: 자리표시자 뒤 `이(가)`, `은(는)`, `을(를)`, `와(과)`, `(으)로`를 앞 글자 받침·숫자·영문 발음에 맞춰 자동 치환

첫 실행 후 `<게임 폴더>\BepInEx\config\com.theexecutive.ko.dynamicfont.cfg`에서 각 기능을 개별 ON/OFF할 수 있습니다.

---

## 5. 7-Gate QA 검증 요약

[`tools/validate_mods.py`](tools/validate_mods.py) 기준 4종 모드 전체 **PASS (`errors=0`, `warnings=0`)**:

1. **Gate 1**: CSV UTF-8-BOM 무결성, `id,ko` 컬럼, 중복 키·빈 값 0건
2. **Gate 2**: 원본 12개 CSV 키 존재 검증 (`industry.core`, `Mods.Context.core` 외 미등록 키 0건)
3. **Gate 3**: `{0}`~`{5}` 자리표시자 및 TMP 리치 태그(`<b>`, `<color>`) 일치, 리터럴 `\n`/따옴표 오류 0건
4. **Gate 4**: **1,986자 정적 폰트 화이트리스트**([`whitelist_chars.json`](whitelist_chars.json)) 전수 통과, 한자·가나 누출 0건
5. **Gate 5**: [`glossary.json`](glossary.json) 용어 통일 및 금칙어·고정 조사 오류 0건
6. **Gate 6**: 병합 후 할리우드·차이나우드 영화 제목 로마자·CJK·LLM 아티팩트 0건
7. **Gate 7**: `Metadata.json`, `SteamParams.json`, 512×512 `SteamPreview.png`, `Localization/*.csv` 요건 통과

자세한 모듈별 수치와 교정 하이라이트는 [`release/qa_report.md`](release/qa_report.md)를 참고하세요.

---

## 6. Steam 창작마당 게시 & 컬렉션 구성 가이드

4개 모듈은 공식 Steamworks UGC API([`tools/publish_workshop.py`](tools/publish_workshop.py))를 통해 창작마당에 게시 완료되었으며, 통합 컬렉션 키트도 [`workshop/`](workshop/)에 포함되어 있습니다.

- 게시 현황 및 통합 컬렉션(`3854359747`) 최종 공개 전환 안내: [`workshop/WORKSHOP_PUBLISH_GUIDE.md`](workshop/WORKSHOP_PUBLISH_GUIDE.md)
- 통합 컬렉션 BBCode 원문: [`workshop/COLLECTION_POST_BBCODE.txt`](workshop/COLLECTION_POST_BBCODE.txt)

---

## 7. 소스 빌드 · 보안 · 라이선스

### 로컬 재빌드 & 검증 명령
```powershell
python tools\build_mods.py
python tools\validate_mods.py --target mods
powershell -NoProfile -ExecutionPolicy Bypass -File bepinex_plugin\build_plugin.ps1
python tools\package_release.py
python tools\generate_qa_report.py
```
*(Steam 경로가 비표준 위치인 경우 `$env:THE_EXECUTIVE_DIR` 환경 변수 또는 `-GameRoot` 인자를 지정하세요.)*

### 보안 및 서드파티 고지
- `Install_TheExecutive_KO.cmd`는 GitHub Release의 공식 `SHA256SUMS.txt`와 대조해 SHA-256 해시가 일치할 때만 압축을 해제합니다.
- 이 저장소와 릴리스 파일에는 **게임 실행 파일 및 원본 게임 `Data/` 파일이 전혀 포함되지 않습니다.**
- 자체 스크립트·패치 데이터·C# 플러그인 소스는 MIT 라이선스([`LICENSE`](LICENSE)), 릴리스 전용 BepInEx 아카이브에 포함된 서드파티 바이너리는 [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt)를 따릅니다.
