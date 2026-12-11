import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import DATA_DIR, ROOT

WHITELIST = json.load(open(os.path.join(ROOT, "whitelist_chars.json"), "r", encoding="utf-8"))
WL_HANGUL = set(WHITELIST["hangul"])


def load_csv(rel):
    p = os.path.join(DATA_DIR, rel)
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def check_wl(label, d):
    bad = {}
    for k, v in d.items():
        s = re.sub(r"<[^>]+>", "", v)
        b = [ch for ch in s if 0xAC00 <= ord(ch) <= 0xD7A3 and ch not in WL_HANGUL]
        if b:
            bad[k] = ("".join(sorted(set(b))), v)
    if bad:
        print(f"[{label}] OUT-OF-1986 CHARS ({len(bad)} keys):")
        for k, (chars, v) in bad.items():
            print(f"  {k}: missing={chars!r} | {v[:70]!r}")
    else:
        print(f"[{label}] All {len(d)} entries pass 1986 Hangul whitelist!")
    return len(bad)


def build_core():
    _, rows = load_csv(r"Core\Localization\Localization.csv")
    src = {r[0]: r for r in rows if r and r[0].strip()}

    overrides = {
        "Settings.Language.ko": "한국어",
        "MainMenu.Endless.ComingSoon": "무한 모드\r\n곧 출시 예정!",
        "MainMenu.Endless.Available": "무한 모드\r\n이용 가능!",
        "MainMenu.AutoSave.ComingSoon": "자동 저장\r\n곧 출시!",
        "MainMenu.AutoSave.Available": "자동 저장\r\n이용 가능!",
        "MainMenu.IPMarketplace.ComingSoon": "IP 마켓플레이스\r\n곧 출시!",
        "MainMenu.IPMarketplace.Available": "IP 마켓플레이스 이용 가능!",
        "MainMenu.Metasave.Available": "메타세이브\r\n이용 가능!",
        "MainMenu.Synopses": "나만의 시놉시스\r\n작성 가능!",
        "MainMenu.Sandbox.Available": "샌드박스 모드\r\n이용 가능!",
        "Difficulty.Hard": "<b>어려움</b>\r\n일반 대출",
        "Difficulty.vHard": "<b>매우 어려움</b>\r\n일반 대출",
        "Difficulty.Sandbox": "<b>샌드박스</b>\r\n자금 무제한",
        "Difficulty.Sandbox-desc": (
            "돈은 환상에 불과합니다. 진정한 재산은 창의력입니다!\r\n"
            "시작 자금: <b>무제한</b>\r\n"
            "시작 시점의 소재 개수: <b>모든 소재 잠금 해제</b>\r\n"
            "시작 연구 포인트: <b>50,000</b>\r\n"
            "진행 목표 안내 없음"
        ),
        "Hollywood.Description": "미국 영화 산업의 중심지로 발을 내딛으세요. 인력, 배급사, 경쟁사 모두 할리우드를 바탕으로 합니다.",
        "Chinawood.Description": "베이징에 스튜디오를 열고 현지 영화 산업을 뒤흔들 준비를 하세요. 인력, 배급사, 경쟁사 모두 중국 시장을 바탕으로 합니다.",
        "Mods.Context.Hollywood": "할리우드",
        "Mods.Context.Chinawood": "차이나우드",
        "Mods.Context.core": "코어",
        "Mods.List.Header": "로컬 / Steam 창작마당 모드",
        "TT.Mods.Invalid.Content": "모드에 Steam에서 요구하는 모든 에셋(설명, 아이콘 등)이 포함되어 있지 않습니다. 자세한 내용은 모드 안내 문서를 확인하세요.",
        "TT.Mods.Failure.Content": "이 모드를 업로드하는 중 오류가 발생했습니다. 자세한 오류 정보는 로그 파일을 확인하세요.",
        "TT.Mods.MoveFirst.Header": "첫 번째 위치로 이동",
        "TT.Mods.MoveLast.Header": "마지막 위치로 이동",
        "Mod.SubscribeNote": "팁: 게임 실행 중에 모드를 구독하셨나요? 게임을 재시작하면 이곳에 표시됩니다!",
        "HUD.SaveDelete.Label": "계속 진행하시겠습니까?\r\n이 슬롯의 저장 데이터가 영구적으로 삭제됩니다.",
        "Telemetry.description": (
            "안녕하세요! <b>The Executive</b>의 개선에 도움을 주시면 감사하겠습니다!\r\n"
            "익명으로 제공되는 게임 데이터를 공유해 주시면 플레이어 경험을 개선하는 데 큰 도움이 됩니다. "
            "게임 밸런스를 조정하고, 온보딩을 강화하며, 게임 기능을 개선하는 데 활용됩니다.\r\n"
            "개인 정보는 수집하지 않으며 설정 메뉴에서 언제든지 게임 데이터 공유를 중지할 수 있습니다."
        ),
    }

    # Verify keys exist (except Mods.Context.core)
    for k in overrides:
        if k != "Mods.Context.core" and k not in src:
            raise KeyError(f"Core key not found: {k}")

    out_path = os.path.join(ROOT, "work", "core_overrides.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(overrides, f, ensure_ascii=False, indent=2)
    return check_wl("Core", overrides)


def build_shared_main():
    h, rows = load_csv(r"Shared\Localization\Localization.csv")
    en_i, ko_i = h.index("en"), h.index("ko")

    # Map lowercase key -> latest record (matches LocDB.Append)
    src = {}
    for r in rows:
        if not r or not r[0].strip():
            continue
        src[r[0].strip().lower()] = (r[0].strip(), r[en_i], r[ko_i])

    # Exact manual rewrites & bugfixes
    manual = {
        "Staffing.Promote.Cost": "+ {0}/월",
        "Tutorials.ResearchScreen.AncillariesTab": "부가 사업 탭에서는 새로운 수익원을 잠금 해제할 수 있습니다.",
        "TT.DistribType.Presales.Header": "선판매 <b><color=#D50007>(개발 중)</color></b>",
        "TT.Analytics.InsightsSummary.Header": "인사이트 요약 <b><color=#D50007>(개발 중)</color></b>",
        "TT.MovieLibrary.CompetitionTab.Header": "경쟁 <b><color=#D50007>(개발 중)</color></b>",
        "TT.Talent.Participations.Content": "인력이 요구하는 상여금입니다. 상여금은 영화 수익의 일정 비율만큼 지급됩니다.",
        "ReviewResults.Sodascore.Desc2": "환상적입니다!",
        "Block.SecondMovie": "도전은 계속됩니다!",
        "TotalBO.YourTheatricalShare": "극장 상영 수익 스튜디오 몫",
        "TotalBO.RankingCardHeader": "월간 박스 오피스 성적표",
        "Tech.OfficeLarge.Desc": "대형 사무실에 입주하여 팀 정원을 한층 더 늘릴 수 있습니다.",
        "Ancillaries.Glossary.razzierack.desc": "평론가들이 싫어하는 영화",
        "Movieoverview.InTheater": "극장 상영 중",

        # Color grading error titles (remove awkward ~하다)
        "Incidents.incident-color-grading-error-review-positive.Title": "{2}의 예술적 도박, 대성공",
        "Incidents.incident-color-grading-error-review-negative.Title": "{2}의 예술적 도박, 실패로 끝나다",
        "Incidents.incident-directormeltdown-assitants-fail.Title": "{2}의 혹평에는 다 이유가 있다",
        "Incidents.incident-actorinjury-rush-fail.Title": "{2}, 실망스러운 성적 기록",
        "Incidents.incident-controversialcast.Title": "{2} 출연진, 스캔들에 휘말리다",

        # Bad press incident (fix hardcoded TIM -> {0} and polish)
        "Incidents.incident-upset-crew-bad-press": (
            "{2} 제작진이 장시간 촬영과 열악한 근무 환경에 항의하며 급여 인상을 요구했다가 갑작스레 해고되고 전원 교체되었습니다. "
            "{1} 대표는 공식 성명에서 '합의가 불가능한 견해 차이'라고 밝혔지만, 내부자들은 정당한 대우를 요구한 직원들에 대한 보복성 조치였다고 주장합니다.\n"
            "이 결정으로 {0}의 평판이 손상되었으며, 불매 운동과 노동법 위반 조사 요구가 거세지고 있습니다."
        ),

        # Romys Awards
        "Awards.Romys": "로미상",
        "Awards.Romys.Nomination.NotifDescKey": "올해 로미상 후보 목록이 발표되었습니다.",
        "Awards.Romys.Ceremony.NotifDescKey": "수상작은... 올해 로미상의 주인공을 확인하세요!",

        # Endless mode & Time running out
        "Incidents.IncidentTimesRunningOut.Title": "막이 내릴 시간: 마지막 필름이 다가옵니다!",
        "Incidents.IncidentTimesRunningOut": (
            "어느덧 여정의 종착지(2020년)가 가까워졌습니다. 점수 정산 화면으로 넘어가기 전에 마지막 영화들을 멋지게 마무리해 보세요.\n"
            "하지만 걱정하지 마세요! 엔딩 이후에도 무한 모드로 계속 플레이할 수 있습니다."
        ),
        "Endless.NewsFlash.Content": (
            "The Executive 클리어를 축하드립니다! 저희 게임을 플레이해 주셔서 진심으로 감사드립니다. "
            "즐거운 시간을 보내셨다면 친구들에게도 추천해 주세요—여러분의 추천 하나하나가 작은 인디 스튜디오인 저희에게 큰 힘이 됩니다.\n\n"
            "아직 더 만들고 싶은 영화가 남아 있나요? 무한 모드로 뛰어들어 여정을 이어가세요!"
        ),
        "Endless.Accept.Title": "무한 모드!",

        # Distribution postpone / resume
        "DistribType.Postpone": "선택 보류",
        "DistribType.Resume": "재개",

        # IP & Franchise (L2912..L2960)
        "TT.IP.Unavailable.Content": "이 IP/프랜차이즈는 사용할 수 없습니다. 경고가 3회 누적되어 라이선스 각색 권리를 상실했습니다.",
        "Franchise.NewIP.World": "라이선스 IP 각색",
        "Franchise.LicensedIP": "라이선스 IP",
        "Franchise.LostIP": "상실된 IP",
        "Franchise.LostFranchise": "기존 프랜차이즈 (IP 상실)",
        "IPSourcing.Header": "발굴할 IP 유형 선택",
        "TT.HUDIP.Header": "지식재산권 (IP)",
        "TT.HUDIP.Content": (
            "지식재산권(IP)을 매입하면 소설, 만화, 게임 등 다른 매체의 인기 작품을 각색해 영화 프랜차이즈를 구축할 수 있습니다.\n\n"
            "<b><color=#A8C3D4>연구 조건</color></b>: IP 마켓플레이스"
        ),
        "FranchiseNamePopup.Desc": "새 프랜차이즈를 만듭니다. 프랜차이즈 이름을 지정하고, 새 지식재산권(IP)에 속한다면 IP 이름도 함께 정하세요.",
        "Tech.ip-marketplace.Desc": "IP 마켓플레이스를 개방해 다양한 매체의 인기 작품을 각색할 수 있는 판권을 구매할 수 있습니다.",
        "IP.Buy": "IP 구매",
        "IP.Period": "최대 제작 간격",
        "IP.Sourcing.Desc": "참고: 발굴하는 IP의 인기도는 스튜디오 평판과 직원 역량 수준에 따라 달라집니다.",
        "TT.Licensingconstraints.Content": (
            "매입한 IP에는 다음과 같은 라이선스 조건이 따를 수 있습니다.\n"
            "- IP 내 각 영화의 최소 아보카도 점수\n"
            "- IP 내 각 영화의 최소 소다 점수\n"
            "- IP 후속작 제작 간 허용되는 최대 기간\n"
            "이 조건 중 하나라도 어기면 경고가 1회 부여됩니다. 경고가 3회 누적되면 해당 IP를 상실합니다."
        ),
        "Tasks.IPMarketplace.Expiring": "마감 임박 IP 수",
        "Tasks.IPMarketplace.Forsale": "판매 중인 IP 수",
        "TT.IP.ForSale.Header": "판매 중인 IP 수",
        "TT.IP.AtRisk.Header": "마감 기한이 임박한 IP 수",
        "IP.Title": "지식재산권 (IP)",
        "IP.Strike.NotifDescKey": "보유한 IP '{0}'에 경고가 발생했습니다.",
        "IP.Loss.NotifDescKey": "경고 3회 누적으로 '{0}' IP를 상실했습니다.",
        "IP.SellPopup.Label": (
            "'{0}' IP를 판매하시겠습니까?\n"
            "해당 IP로 이미 제작한 영화는 계속 소유하지만, 앞으로 이 IP 기반의 영화나 프랜차이즈를 새로 만들거나 IP를 다시 구매할 수는 없습니다."
        ),
        "IP.Lost.short": "상실",
        "TT.IP.Lost.header": "상실",

        # 5 Late Incidents (L2961..L3010): natural Korean, polite tone, NO fixed particles after {0..5}, NO mistranslations
        "Incidents.twin-scandal.title": "비밀 쌍둥이 스캔들, 할리우드를 강타하다",
        "Incidents.twin-scandal.desc": (
            "주연 배우 {5} 측에 고난도 장면을 대신 촬영해 온 숨겨진 일란성 쌍둥이가 있었다는 사실이 폭로되어 영화계가 술렁이고 있습니다. "
            "피로 때문이라고 보기엔 앞뒤가 맞지 않는 연기 기복을 눈치챈 한 스태프의 제보로 이 속임수가 세상에 드러났습니다."
        ),
        "Incidents.twin-scandal.damage-control": "엄격한 비밀유지계약서를 작성하고 쌍둥이의 흔적을 지우기 위해 장면을 재편집해 사건을 덮습니다:",
        "Incidents.twin-scandal.damage-control.effect": (
            "• 제작비 변동 없이 유지\n"
            "• 박스 오피스 흥행 잠재력 유지\n"
            "• 어색한 재편집 여파로 평론가 평점이 소폭 하락할 수 있음"
        ),
        "Incidents.twin-scandal.embrace-scandal": "오히려 스캔들을 정면 돌파하여, 배우 {5}와(과) 쌍둥이의 이색 협업작으로 대대적인 홍보에 나섭니다:",
        "Incidents.twin-scandal.embrace-scandal.effect": "• 평론가 평가와 흥행 성적이 극단적으로 엇갈릴 수 있음",
        "Incidents.twin-scandal.embrace-scandal.positive.title": "비밀 쌍둥이 스캔들… 뜻밖에도 관객들이 열광하다!",
        "Incidents.twin-scandal.embrace-scandal.positive.desc": (
            "파격적인 마케팅 전략이 황당한 할리우드 뒷이야기에 열광하는 관객들의 시선을 사로잡았습니다. "
            "과감한 승부수 덕분에 영화의 박스 오피스 성적과 아보카도미터 점수가 크게 올랐고, 관습을 깬 스튜디오의 평판도 높아졌습니다."
        ),
        "Incidents.twin-scandal.embrace-scandal.negative.title": "비밀 쌍둥이 스캔들… 싸늘하게 식어버린 팬심",
        "Incidents.twin-scandal.embrace-scandal.negative.desc": (
            "관객들은 기만당했다며 등을 돌렸고, 평론가들은 진짜 연기력 대신 '꼼수'에 기대려 한 스튜디오를 강하게 비판했습니다. "
            "이번 홍보 참사로 소다미터 점수와 박스 오피스 성적이 추락했고, 스튜디오 평판 역시 큰 타격을 입었습니다."
        ),

        "Incidents.superstitious-director.title": "미신에 빠진 감독으로 촬영 지연 사태",
        "Incidents.superstitious-director.desc": (
            "감독 {4} 측이 점성술적 믿음에 따른 '예술적 조화'를 이유로 모든 장면을 홀수 날에만 촬영해야 한다고 고집해 화제가 되고 있습니다. "
            "스튜디오가 개입하지 않으면 막대한 일정 지연과 예산 초과가 불가피한 상황입니다."
        ),
        "Incidents.superstitious-director.strict-scheduling": "감독에게 촬영 관련 미신을 접고 표준 촬영 일정에 따르도록 강하게 지시합니다:",
        "Incidents.superstitious-director.strict-scheduling.effect": (
            "• 제작비와 촬영 기간 정상 유지\n"
            "• 감독의 불만으로 평론가 평점 소폭 하락\n"
            "• 제작 갈등 소식으로 스튜디오 평판 소폭 하락"
        ),
        "Incidents.superstitious-director.play-along": "감독의 점성술 신념을 존중하여 홀수 날에만 촬영을 진행하도록 허용합니다:",
        "Incidents.superstitious-director.play-along.effect": (
            "• 제작비와 촬영 기간 대폭 증가\n"
            "• 중간 확률로 박스 오피스 및 평론가 평점이 크게 상승"
        ),
        "Incidents.superstitious-director.play-along.positive.title": "미신에 빠진 감독의 고집… 전화위복이 되다!",
        "Incidents.superstitious-director.play-along.positive.desc": (
            "창작의 자유를 만끽한 {4} 감독은 스스로 걸작이라 자부하는 작품을 완성해 냈습니다. "
            "'걸작'까지는 과장일 수 있으나, 평론가들은 감독의 독특한 예술적 비전에 호응하며 관객들에게 관람을 적극 추천했습니다!"
        ),
        "Incidents.superstitious-director.play-along.negative.title": "미신에 빠진 감독의 고집… 최악의 결과로 끝나다!",
        "Incidents.superstitious-director.play-along.negative.desc": (
            "감독 {4}의 미신 탓에 촬영 일정이 엉망으로 뒤엉켰습니다. 제작 기간은 한없이 길어지고 비용은 치솟았지만, 작품의 완성도는 전혀 나아지지 않았습니다.\n"
            "터무니없는 요구를 수용한 스튜디오의 평판마저 하락하고 말았습니다."
        ),

        "Incidents.alien-abduction.title": "외계인 납치 주장으로 촬영 차질 빚어져",
        "Incidents.alien-abduction.desc": (
            "사흘 동안 종적을 감췄던 주연 배우 {5} 측이 외계인에게 납치되었다가 돌아왔다고 주장해 팬들이 충격에 빠졌습니다. "
            "배우 측 주장에 따르면 외계인이 텔레파시로 심오한 계시를 전해주었으며, 그 덕분에 '영적으로 깨어나 완전히 새로 태어난 기분'이라고 합니다. "
            "스튜디오는 이 소동을 홍보에 이용할지, 아니면 현실에 기반해 촬영을 수습할지 결정해야 합니다."
        ),
        "Incidents.alien-abduction.hire-detective": "배우의 황당한 주장 뒤에 숨은 진실을 파헤치기 위해 사립 탐정을 고용합니다:",
        "Incidents.alien-abduction.hire-detective.positive.title": "외계인 접촉? 알고 보니 술집 잠적!",
        "Incidents.alien-abduction.hire-detective.positive.desc": (
            "조사 결과, 주연 배우 {5} 측은 사실 외진 술집에서 사흘 내내 술독에 빠져 지낸 것으로 밝혀졌습니다. "
            "익명의 제보자가 이를 언론에 흘리면서 외계인 접촉이 아닌 피로 누적에 따른 일탈로 보도되었습니다. "
            "망신을 당한 배우는 마음을 다잡고 빠르게 복귀해 영화 홍보에 전념했고, 다행히 흥행에는 악영향을 미치지 않았습니다."
        ),
        "Incidents.alien-abduction.lean-into-it": "기이한 소동을 역이용해 '지구를 뛰어넘는 열연'이라는 홍보 문구를 내걸고 마케팅을 펼칩니다:",
        "Incidents.alien-abduction.lean-into-it.positive.title": "외계인 납치설, 전 세계 관객의 호기심을 자극하다!",
        "Incidents.alien-abduction.lean-into-it.positive.desc": (
            "기상천외한 뒷이야기가 전 세계 관객의 이목을 끌며 박스 오피스 성적을 끌어올렸습니다. "
            "영화 {2}은(는) 입소문을 타며 화제작으로 떠올랐고, 대담한 홍보 덕분에 스튜디오 {0}의 평판과 관객 평점까지 소폭 상승했습니다."
        ),
        "Incidents.alien-abduction.lean-into-it.negative.title": "외계인 납치설, 평론가와 관객 모두에게 비웃음만 사다",
        "Incidents.alien-abduction.lean-into-it.negative.desc": (
            "대부분의 관객은 이번 홍보를 싸구려 어그로로 치부했고, 평론가들은 배우의 망상에 편승한 {0}의 행태를 혹평했습니다. "
            "소다미터와 박스 오피스 성적이 곤두박질쳤고 스튜디오 평판도 큰 타격을 입었습니다. 다음번에는 현실적인 마케팅이나… 적어도 더 그럴듯한 연출을 택해야 할 것입니다."
        ),

        "Incidents.prop-prank.title": "촬영장 소품 바꿔치기 장난, 온라인 화제 등극",
        "Incidents.prop-prank.desc": (
            "영화 {2} 촬영장에서 누군가 몰래 소품을 우스꽝스러운 물건으로 바꿔치기하고 있습니다. 평범한 소품 자리에 고무 닭이 놓여 있거나 배경에 우스꽝스러운 대형 모자가 등장하는 식입니다. "
            "처음엔 골칫거리였지만 유출된 촬영본이 온라인에서 뜻밖의 인기를 얻으면서, 일부 팬들은 원안 대신 유쾌한 장난 소품을 본편에 그대로 남겨 달라고 요청하고 있습니다."
        ),
        "Incidents.prop-prank.restore-original": "터무니없는 소품을 모두 치우고 작품의 예술적 완성도를 지키기 위해 원래의 비전에 충실합니다:",
        "Incidents.prop-prank.restore-original.effect": (
            "• 재촬영 및 소품 교체로 제작비 소폭 증가\n"
            "• 평론가 및 관객 평점에는 영향 없음"
        ),
        "Incidents.prop-prank.embrace-madness": "바이럴 열풍에 올라타 기괴한 소품 교체를 독특한 창작 의도로 적극 홍보합니다. 대박이 나거나 심한 역풍을 맞을 수 있는 도박입니다.",
        "Incidents.prop-prank.embrace-madness.effect": "• 관객 반응이 극호 또는 극혐으로 크게 갈릴 확률이 높음",
        "Incidents.prop-prank.embrace-madness.positive.title": "소품 바꿔치기 장난으로 영화가 '필수 관람작'이 되다!",
        "Incidents.prop-prank.embrace-madness.positive.desc": (
            "황당한 상황을 정면 돌파한 것이 신의 한 수였습니다! 관객들은 유쾌하고 엉뚱한 창의성에 열광했고, "
            "관객 평점과 박스 오피스 성적이 함께 뛰어올랐습니다. 재치 있는 모험을 감행한 스튜디오 평판도 소폭 상승했습니다."
        ),
        "Incidents.prop-prank.embrace-madness.negative.title": "소품 바꿔치기 장난으로 영화가 웃음거리가 되다!",
        "Incidents.prop-prank.embrace-madness.negative.desc": (
            "평론가와 관객 모두 장난이 도를 넘었다며, 탄탄할 수 있었던 영화를 싸구려로 망쳤다고 지적했습니다. "
            "소다미터 점수는 타격을 입었지만, 어쩌면 훗날 '너무 못 만들어서 오히려 명작인' 컬트 영화가 될 조짐일지도 모릅니다."
        ),

        "Incidents.incident-haunted-set.Title": "유령 출몰 촬영장, 제작 현장 아수라장",
        "Incidents.incident-haunted-set": (
            "개봉을 앞둔 공포 블록버스터 {2} 촬영장이 불미스러운 이유로 연일 뉴스에 오르내리고 있습니다. "
            "조명 깜빡임과 갑작스러운 냉기, 촬영 스튜디오 구석에 숨어 있는 그림자 목격담까지 기이한 현상이 잇따르며 출연진과 제작진이 극도로 동요하고 있습니다. "
            "일부 스태프는 촬영지를 옮기기 전까지 복귀를 거부하며 파업에 들어갔습니다. \"이제 단순한 미신이 아닙니다. 여기엔 분명 무언가 있어요.\" 한 스태프가 떨며 말했습니다.\n"
            "CEO {1} 대표는 이제 오싹한 기로에 섰습니다. 유령 없는 새 촬영지로 옮겨 제작을 정상화할 것인가, 아니면 이 오싹한 소문을 바이럴 마케팅에 활용할 것인가?"
        ),
        "Incidents.incident-haunted-set-embrace": (
            "전체 스태프에게 특별 보너스를 지급하고 괴담을 겁내지 않는 새 인력을 충원합니다. "
            "현재 촬영지를 유지한 채 '실제 유령 출몰 세트장'을 대담한 마케팅 요소로 내세웁니다."
        ),
        "Incidents.incident-haunted-set-embrace.effect": (
            "• 촬영 비용 대폭 증가\n"
            "• 낮은 확률로 {2}의 유령 괴담이 화제를 모아 박스 오피스 성적이 크게 상승"
        ),
        "Incidents.incident-haunted-set-relocate": "동요하는 스태프들을 달래기 위해 유령 소문이 없는 새로운 촬영지로 이동합니다.",
        "Incidents.incident-haunted-set-embrace-success.Title": "유령 괴담 화제로 {2}, 박스 오피스 돌풍!",
        "Incidents.incident-haunted-set-embrace-success": (
            "유령이 출몰하는 촬영장 괴담이 전 세계 헤드라인을 장식하며 박스 오피스 흥행 보증수표로 변했습니다. "
            "유령 목격담부터 스태프의 촬영 거부 소동까지, 영화 {2}을(를) 둘러싼 으스스한 소문은 관객들의 호기심을 폭발시켰습니다.\n"
            "그 결과는? 예상을 훌쩍 뛰어넘는 티켓 판매량으로 개봉 첫 주 대성공을 거두었습니다! 진짜 유령 탓이든 영리한 홍보 덕분이든, {2} 흥행에 날개가 돋쳤습니다."
        ),
    }

    overrides = {}
    for k_low, (orig_key, en, ko) in src.items():
        if orig_key in manual:
            overrides[orig_key] = manual[orig_key]
            continue

        # Check automated term & style cleanups for remaining rows
        new_ko = ko
        if orig_key == "TT.HUDHomeEnt.Content":
            pass
        # Replace 사이다 terminology
        if "사이다" in new_ko and orig_key != "Reviews.A.Comedy.11":
            new_ko = new_ko.replace("사이다미터", "소다미터").replace("사이다 점수", "소다 점수").replace("사이다 <", "소다 <")
        # Replace 박스오피스 -> 박스 오피스
        if "박스오피스" in new_ko:
            new_ko = new_ko.replace("박스오피스", "박스 오피스")
        # Replace 비평가 -> 평론가
        if "비평가" in new_ko:
            new_ko = new_ko.replace("비평가", "평론가")
        # Replace Prestige '명성' -> '평판' (only when EN mentions prestige)
        if re.search(r"\bprestige\b", en, re.I) and "명성" in new_ko:
            new_ko = new_ko.replace("명성", "평판")
        # Replace 끝없는 모드 -> 무한 모드
        if "끝없는 모드" in new_ko:
            new_ko = new_ko.replace("끝없는 모드", "무한 모드")

        # Clean up minor phrasing in StatusChange & Welcome/Tutorials where '당신의' feels very MT
        if orig_key == "StatusChange.CultMovie.Info":
            new_ko = "축하합니다!\n제작한 영화가 컬트 영화 반열에 올랐습니다!"
        elif orig_key == "StatusChange.ClassicMovie.info":
            new_ko = "축하합니다!\n제작한 영화가 클래식 영화 반열에 올랐습니다!"
        elif orig_key == "StudioReel.Victory":
            new_ko = "스튜디오의 여정은 여기까지입니다..."
        elif orig_key == "Endgame.Win.Content":
            new_ko = (
                "전설적인 스튜디오를 일궈내어 70년대부터 오늘날까지 영화 산업에 지대한 영향을 미쳤습니다. "
                "수많은 명작들은 빛나는 유산으로 남았고, 평론가와 관객, 그리고 역사가 그 비전을 오래도록 기억할 것입니다. "
                "은막은 영원히 당신의 것입니다!"
            )

        if new_ko != ko:
            overrides[orig_key] = new_ko

    # Fix duplicated key in manual/src case sensitivity check: TT.Talent.Participations.Content
    # Also ensure 'TT.Ancillaries.CultClassic.Content' and 'Tutorials.AdditionalFeatures.FeatureCard.Content' and 'TT.AdditionalFeatures.ScoreRequirement.Content' got converted properly
    out_path = os.path.join(ROOT, "work", "shared_main_overrides.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(overrides, f, ensure_ascii=False, indent=2)

    return check_wl("SharedMain", overrides)


if __name__ == "__main__":
    e1 = build_core()
    e2 = build_shared_main()
    if e1 or e2:
        raise SystemExit(1)
