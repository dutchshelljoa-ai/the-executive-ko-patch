# Steam 창작마당 게시 현황 & 컬렉션 공개 안내 (`AppID 2315430`)

## 1. 게시 완료된 4종 모드 (현재 공개 / 구독 가능)
4개 모듈 모두 공식 `steam_api64.dll` (`ISteamUGC`)를 통해 창작마당에 공개 게시(`visibility=0`) 완료되었으며, `SteamId.json` 및 상호 링크까지 동기화되어 있습니다.

- **1/4 코어 (`TheExecutive_KO_Core`)**: https://steamcommunity.com/sharedfiles/filedetails/?id=3854359629
- **2/4 핵심 UI · 사건 · IP (`TheExecutive_KO_Shared`)**: https://steamcommunity.com/sharedfiles/filedetails/?id=3854359658
- **3/4 할리우드 (`TheExecutive_KO_Hollywood`)**: https://steamcommunity.com/sharedfiles/filedetails/?id=3854359691
- **4/4 차이나우드 (`TheExecutive_KO_Chinawood`)**: https://steamcommunity.com/sharedfiles/filedetails/?id=3854359720

## 2. 통합 컬렉션 최종 공개 (1클릭)
통합 컬렉션 아이템(**ID `3854359747`**)도 제목·아이콘(`SteamCollection_Icon.png`)·BBCode 설명문·4종 모드 연결까지 이미 업로드되어 있습니다. Steam 정책상 컬렉션 최초 공개 전환만 웹에서 작성자 본인이 1회 눌러 주시면 타인에게도 즉시 열립니다:

1. Steam 로그인 상태의 브라우저에서 아래 페이지 열기:
   - 컬렉션 보기: https://steamcommunity.com/sharedfiles/filedetails/?id=3854359747
   - *(필요 시 컬렉션 편집 화면: https://steamcommunity.com/sharedfiles/editcollection/?id=3854359747 )*
2. 상단/우측의 **게시(Publish)** 버튼 클릭 *(원할 경우 `workshop/SteamCollection_Banner.png`도 미디어로 추가 가능)*

## 3. 향후 업데이트 방법
번역이나 썸네일 수정 후 아래 순서로 재배포하면 기존 창작마당 아이템과 로컬 게임 `Mods/`가 그대로 갱신됩니다:
```powershell
python tools\make_previews.py
python tools\build_mods.py
python tools\validate_mods.py --target mods
python tools\publish_workshop.py
python tools\package_release.py
```
