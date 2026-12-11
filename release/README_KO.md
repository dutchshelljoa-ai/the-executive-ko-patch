# The Executive 한글화 개선 패치 (방식 B: 창작마당 4종 모드 + 선택형 BepInEx 동적 폰트)

GitHub 저장소: https://github.com/dutchshelljoa-ai/the-executive-ko-patch

## 1. 구성 안내

### A. 창작마당 호환 4종 모드 (`mods/` 및 `TheExecutive_KO_Workshop_4Mods_v1.0.zip`)
원본 `Data/`를 전혀 건드리지 않는 공식 모드 포맷이며, **기존 게임의 정적 폰트 1,986자 화이트리스트**를 100% 준수해 BepInEx 없이도 글자 깨짐(`□`) 없이 바로 동작합니다.

1. **`TheExecutive_KO_Core`** (`context: "core"`): 메인 메뉴, 설정, 난이도, 모드 관리자 UI 수정 (`한국인` -> `한국어`, `위치ye` 오타, `\n` 노출 등)
2. **`TheExecutive_KO_Shared`** (`context: "shared"`): 핵심 용어 통일 (`소다미터/소다 점수`, `아보카도`, `평판`, `무한 모드`, `로미상`, `박스 오피스`, `평론가`), 누락·플레이스홀더(`{movie title}`, `TIM`)·오역 교정, 후반 AI 번역 사건/IP UI 전면 윤문, IP 라이선스(1,613행) & 샌드박스 영화(`Locket -> 로켓 펜던트` 등) 개선
3. **`TheExecutive_KO_Hollywood`** (`context: "hollywood"`): 파손된 할리우드 영화 1,289편 복구 + 미국 패러디 배급사 62곳 한국어화 + 감독명 버그 1건 수정
4. **`TheExecutive_KO_Chinawood`** (`context: "chinawood"`): 미번역 차이나우드 영화 6,375편 전면 한글화 + 중국 배급사 62곳 한국어화

### B. 선택형 BepInEx 동적 폰트 & UX 플러그인 (`TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip`)
게임에 이미 내장된 `NotoSansKR` 폰트(`NOTOSANSKR-VARIABLEFONT_WGHT 4`)로 런타임 Dynamic `TMP_FontAsset` 폴백을 생성합니다.
- **11,172자 전체 한글 지원**: 유저가 직접 입력하는 스튜디오명·영화 제목·시놉시스나 타 모드 한글까지 깨짐(`□`) 완전 해소
- **영문 UI 드롭다운에서도 `한국어` 정상 표시** (`PatchLanguageDropdownName`)
- **한국식 날짜 어순 적용** (`1970년 1월`, `1970년 1분기` 등 — `PatchKoreanDateFormat`)
- **동적 조사 자동 보정** (`이(가)`, `은(는)`, `을(를)`, `와(과)`, `(으)로` — `PatchKoreanParticles`)
- 각 항목은 첫 실행 후 `BepInEx/config/com.theexecutive.ko.dynamicfont.cfg`에서 개별 ON/OFF 가능합니다.

---

## 2. 설치 방법

### 방법 1: 원클릭 자동 설치 (`Install_TheExecutive_KO.cmd` — 추천)
- GitHub Releases에서 `Install_TheExecutive_KO.cmd`를 내려받아 실행하면 Steam 설치 경로를 자동 탐지하고 SHA-256 해시 검증 후 원하는 구성(4종 모드 / 전체 설치 / BepInEx만 / 완전 제거)을 자동 설치합니다.

### 방법 2: 수동 설치
1. **창작마당 4종 모드**:
   - `install_mods.ps1`을 실행하거나 `TheExecutive_KO_Workshop_4Mods_v1.0.zip` 압축을 `<게임 설치 폴더>\Mods\`에 해제하세요.
   - 게임 실행 → `모드 (Mods)` 메뉴에서 4개 모듈이 모두 활성화되어 있는지 확인하세요.
2. **(선택) BepInEx 동적 폰트 & UX 애드온**:
   - `install_bepinex_addon.ps1`을 실행하거나 `TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip`을 게임 루트(`The Executive.exe`가 있는 폴더)에 압축 해제하세요.
   - 제거 시 `Install_TheExecutive_KO.cmd`의 `[4] 패치 완전 제거`를 선택하거나 게임 루트의 `winhttp.dll`, `doorstop_config.ini`, `.doorstop_version`, `BepInEx/` 폴더만 삭제하면 완전 원복됩니다.

---

## 3. Steam 창작마당 업로드 & 컬렉션 묶기 방법

1. 4개 모드 폴더(`TheExecutive_KO_Core`, `TheExecutive_KO_Shared`, `TheExecutive_KO_Hollywood`, `TheExecutive_KO_Chinawood`)가 게임 `Mods/` 폴더에 있는 상태에서 게임 실행
2. 메인 메뉴 → **모드 (Mods)** → 우측 상단 **모더 보기 (Modder View)** 활성화
3. 각 모드의 **게시하기 (Publish)** 버튼을 눌러 Steam 창작마당에 4개 아이템 업로드 (`SteamPreview.png`와 `SteamParams.json` 이미 완비)
4. Steam 창작마당 웹페이지에서 **"컬렉션 만들기"**로 4개 모드를 하나의 컬렉션으로 묶고, 설명란에 선택형 BepInEx 동적 폰트 애드온 안내 링크(https://github.com/dutchshelljoa-ai/the-executive-ko-patch)를 함께 기재하면 구독자가 **"모두 구독"** 한 번으로 설치할 수 있습니다.
