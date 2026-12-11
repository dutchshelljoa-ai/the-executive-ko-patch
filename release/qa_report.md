# The Executive 한국어 개선 패치 (방식 B) QA 검증 리포트

## 1. 배포 구성 요약
- **창작마당 4종 모드 합산 오버라이드 행 수**: `9,397`행 (Diff 기반 `id,ko` 방식, 원본 `Data/` 무수정)
- **정적 폰트 화이트리스트**: `sharedassets3.assets` (`NOTOSANSKR BASE` + 하위 7개 아틀라스 + `LANGUAGE_FALLBACK`) 추출 기준 한글 **1,986자**, 비한글 **11,083자**
- **릴리스 아카이브**:
  - `TheExecutive_KO_Workshop_4Mods_v1.0.zip`: `1,296,672` bytes
  - `TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip`: `646,950` bytes (`TheExecutive_KO_DynamicFont.dll`: `14,848` bytes + BepInEx 5.4.23.5)

## 2. 모듈별 상세 내역
### `TheExecutive_KO_Core` (27 overrides, SteamPreview.png: 260,454 bytes)
- `Localization/Core_ko.csv`: `27`행
- `Bootstrap/Localization/CoreContext.csv`: `1`행

### `TheExecutive_KO_Shared` (1,604 overrides, SteamPreview.png: 273,271 bytes)
- `Localization/Shared_IP_ko.csv`: `1,286`행
- `Localization/Shared_Main_ko.csv`: `110`행
- `Localization/Shared_Sandbox_ko.csv`: `208`행

### `TheExecutive_KO_Hollywood` (1,343 overrides, SteamPreview.png: 285,459 bytes)
- `Localization/Hollywood_Distributors_ko.csv`: `57`행
- `Localization/Hollywood_Movies_ko.csv`: `1,285`행
- `Localization/Hollywood_Talents_ko.csv`: `1`행

### `TheExecutive_KO_Chinawood` (6,423 overrides, SteamPreview.png: 308,113 bytes)
- `Localization/Chinawood_Distributors_ko.csv`: `62`행
- `Localization/Chinawood_Movies_ko.csv`: `6,361`행

## 3. 7-Gate 자동 QA 검증 기준 및 결과
| Gate | 검증 항목 | 결과 |
|---|---|---|
| **Gate 1** | CSV UTF-8 파싱 무결성, 컬럼 수(`id,ko`), 중복 키, 빈 `ko` 검사 | **PASS (0 errors)** |
| **Gate 2** | 원본 12개 CSV 대비 키 존재 검증 (허용 신규 키: `industry.core`, `Mods.Context.core`) | **PASS (0 errors)** |
| **Gate 3** | `{0}`~`{5}` 플레이스홀더 & TMP 리치 태그(`<b>`, `<color>`) 일치, 리터럴 `\n` 및 따옴표 오류 검사 | **PASS (0 errors)** |
| **Gate 4** | **1,986자 정적 폰트 화이트리스트** 전수 검사 (미지원 한글·한자·가나 누출 0건 강제) | **PASS (0 errors)** |
| **Gate 5** | 용어집 통일 및 금칙어(`사이다미터`, `사이다 점수`, `Sodameter`, `Avocado`, `끝없는 모드`, `ROMYS`, `하십시오`, `귀하`, `박스오피스`, `비평가`, 고정 조사) 검사 | **PASS (0 errors)** |
| **Gate 6** | 할리우드·차이나우드 병합 후 영화 제목 비한글/로마자/LLM 아티팩트/CJK 누출 전수 검사 | **PASS (0 errors)** |
| **Gate 7** | Workshop 필수 파일(`Metadata.json`, `SteamParams.json`, `SteamPreview.png` 512×512 <1MB, `Localization/*.csv`) 검사 | **PASS (0 errors)** |

## 4. 선택형 BepInEx 동적 폰트 & UX 플러그인 (`TheExecutive_KO_DynamicFont.dll`)
- **컴파일 검증**: C# 5 (`csc.exe` + `/nostdlib+`) 경고 0건, 오류 0건, Reflection 로드 및 Harmony 대상 메서드(`LocDB.Get`, `LocSvc.GetDate`, `LocSvc.InjectData`) 해석 완료
- **동적 폰트 폴백**: 내장 `NOTOSANSKR-VARIABLEFONT_WGHT 4` Font 에셋 기반 `Dynamic` 멀티아틀라스 `TMP_FontAsset` 생성 후 `TMP_Settings.fallbackFontAssets`, `NOTOSANSKR BASE`, `LANGUAGE_FALLBACK`, `NOTOSANSSC BASE`에 부착
- **UX 개선 훅**: 언어 드롭다운 `'한국어'` 표기(`PatchLanguageDropdownName`), 한국식 날짜 어순(`PatchKoreanDateFormat`, `dayOfMonth = Day + (Week - 1) * 7`), 동적 조사(`이(가)`, `은(는)`, `을(를)`, `와(과)`, `(으)로`) 자동 보정(`PatchKoreanParticles`)

## 5. 주요 교정 하이라이트
- **Core**: `Settings.Language.ko` (`한국인` -> `한국어`, `ko` 컬럼 한정 패치로 영문 드롭다운 깨짐 방지), `위치ye` 오타 2건, `MainMenu.Synopses` 리터럴 `\n` 노출, `Sandbox` 난이도명/설명, `Chinawood.Description`(`북경` -> `베이징`), `Mods.Context.*` 정리
- **Shared**: `Tutorials.ResearchScreen.AncillariesTab` 누락 번역 추가, `Staffing.Promote.Cost` 따옴표 제거, `Incidents.incident-haunted-set-embrace-success` 깨진 토큰 `{movie title}` -> `{2}` 수정, `Incidents.incident-upset-crew-bad-press` 하드코딩 `TIM` -> `{0}` 수정, `Ancillaries.Glossary.razzierack.desc` 오역(`관객` -> `평론가`) 수정, 후반 AI 번역 5대 사건·로미상·무한 모드·IP UI 전면 재번역/윤문
- **Shared IP & Sandbox**: IP 라이선스 1,613행 패러디명·설명 문체 통일 및 영문 잔재 제거, 샌드박스 영화 `Locket` -> `로켓 펜던트` 등 208건 다의어·직역투 교정
- **Hollywood**: 비한글·로마자·LLM 응답·한자 혼입 파손 영화 제목 1,289편 복구 + 미국 패러디 배급사 62곳 번역 + `Director.Name.0309996` 화살표 잔재 제거
- **Chinawood**: 전면 영문 미번역 상태였던 차이나우드 영화 6,375편 한글화 (중문 원제·영제 대조 및 한국 개봉명 반영) + 중국 배급사 62곳 번역
