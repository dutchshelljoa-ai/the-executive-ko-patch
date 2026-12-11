# Steam 창작마당 게시 & 컬렉션 생성 빠른 체크리스트 (AppID `2315430`)

Steam 계정 로그인 및 게임 내 `모드 (Mods)` 업로드는 유저 본인의 Steam 클라이언트 세션에서만 수행할 수 있습니다.
아래 2단계만 진행하면 이미 준비된 4종 모드·한국어 개선 썸네일·명료한 BBCode 안내문으로 창작마당 게시 및 1클릭 컬렉션 묶기가 완료됩니다.

---

## Step A. 게임 내 모더 기능으로 4종 모드 창작마당 게시

이미 `<게임 설치 폴더>\Mods\`에 아래 4개 폴더(`Metadata.json`, `SteamParams.json`, 새 `512×512` `SteamPreview.png`, 번역 CSV 포함)가 동기화되어 있습니다.

1. Steam에서 **The Executive - Movie Industry Tycoon** (`AppID 2315430`) 실행
2. 메인 메뉴 → **모드 (Mods)** 메뉴 진입
3. 우측 상단 **모더 보기 (Modder View)** 켜기
4. 아래 4개 모듈 각각에서 **게시하기 (Publish)** 클릭 *(게시 시 각 모드 폴더에 `SteamId.json`이 자동 생성됩니다)*:
   - `TheExecutive_KO_Core` — `[한국어 개선 패치 1/4] 코어 메뉴 & 설정`
   - `TheExecutive_KO_Shared` — `[한국어 개선 패치 2/4] 핵심 UI · 사건 · IP`
   - `TheExecutive_KO_Hollywood` — `[한국어 개선 패치 3/4] 할리우드 영화 & 배급사`
   - `TheExecutive_KO_Chinawood` — `[한국어 개선 패치 4/4] 차이나우드 전면 한글화`

---

## Step B. Steam 창작마당 4종 통합 컬렉션 생성

1. 브라우저(Steam 로그인 상태)에서 컬렉션 생성 페이지 열기:
   - https://steamcommunity.com/sharedfiles/editcollection/?appid=2315430
2. **컬렉션 브랜딩 & 소개 입력** *(파일 위치: `workshop/`)*:
   - **제목**: `The Executive 한국어 개선 패치 통합 컬렉션 (4종 세트)`
   - **브랜드 아이콘 (512×512)**: `workshop/SteamCollection_Icon.png` 업로드
   - **설명문(BBCode) & 한 줄 요약**: `workshop/COLLECTION_POST_BBCODE.txt` 내용 그대로 복사·붙여넣기
   - *(선택)* **컬렉션 본문/미디어 배너**: `workshop/SteamCollection_Banner.png` (`1280×720`) 첨부 또는 링크
3. **4개 모드 추가 & 저장**:
   - Step A에서 게시한 4개 창작마당 아이템(`Core`, `Shared`, `Hollywood`, `Chinawood`)을 순서대로 추가
   - 공개 범위(`공개 / Public`) 확인 후 **저장 및 게시** 클릭

> 이후 번역이나 안내문을 업데이트할 때는 게임 내 **모드 → 모더 보기 → 업데이트(Update)** 버튼만으로 기존 창작마당 아이템이 그대로 갱신됩니다.
