"""Publish The Executive Korean Workshop mods and collection via official steam_api64.dll."""

import argparse
import ctypes
from ctypes import byref, c_bool, c_char_p, c_int32, c_uint32, c_uint64, c_void_p, create_string_buffer
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import GAME_MODS_DIR, GAME_ROOT, ROOT

APP_ID = 2315430
MODS_DIR = os.path.join(ROOT, "mods")
WORK_DIR = os.path.join(ROOT, "work")
WORKSHOP_DIR = os.path.join(ROOT, "workshop")
IDS_PATH = os.path.join(WORK_DIR, "steam_workshop_ids.json")

MOD_NAMES = [
    "TheExecutive_KO_Core",
    "TheExecutive_KO_Shared",
    "TheExecutive_KO_Hollywood",
    "TheExecutive_KO_Chinawood",
]

K_EWORKSHOP_COMMUNITY = 0
K_EWORKSHOP_COLLECTION = 2
K_VISIBILITY_PUBLIC = 0
K_ERESULT_OK = 1

CB_CREATE_ITEM = 3403
CB_SUBMIT_UPDATE = 3404
CB_ADD_DEPENDENCY = 3412


class CreateItemResult_t(ctypes.Structure):
    _pack_ = 8
    _fields_ = [
        ("m_eResult", c_int32),
        ("m_nPublishedFileId", c_uint64),
        ("m_bUserNeedsToAcceptWorkshopLegalAgreement", c_bool),
    ]


class SubmitItemUpdateResult_t(ctypes.Structure):
    _pack_ = 8
    _fields_ = [
        ("m_eResult", c_int32),
        ("m_bUserNeedsToAcceptWorkshopLegalAgreement", c_bool),
        ("m_nPublishedFileId", c_uint64),
    ]


class AddUGCDependencyResult_t(ctypes.Structure):
    _pack_ = 8
    _fields_ = [
        ("m_eResult", c_int32),
        ("m_nPublishedFileId", c_uint64),
        ("m_nChildPublishedFileId", c_uint64),
    ]


assert ctypes.sizeof(CreateItemResult_t) == 24
assert CreateItemResult_t.m_eResult.offset == 0
assert CreateItemResult_t.m_nPublishedFileId.offset == 8
assert CreateItemResult_t.m_bUserNeedsToAcceptWorkshopLegalAgreement.offset == 16

assert ctypes.sizeof(SubmitItemUpdateResult_t) == 16
assert SubmitItemUpdateResult_t.m_eResult.offset == 0
assert SubmitItemUpdateResult_t.m_bUserNeedsToAcceptWorkshopLegalAgreement.offset == 4
assert SubmitItemUpdateResult_t.m_nPublishedFileId.offset == 8

assert ctypes.sizeof(AddUGCDependencyResult_t) == 24
assert AddUGCDependencyResult_t.m_eResult.offset == 0
assert AddUGCDependencyResult_t.m_nPublishedFileId.offset == 8
assert AddUGCDependencyResult_t.m_nChildPublishedFileId.offset == 16


def load_ids():
    data = {}
    if os.path.isfile(IDS_PATH):
        with open(IDS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    # Also respect existing SteamId.json written in GAME_MODS_DIR
    for mn in MOD_NAMES:
        sid_path = os.path.join(GAME_MODS_DIR, mn, "SteamId.json")
        if os.path.isfile(sid_path) and mn not in data:
            try:
                obj = json.load(open(sid_path, "r", encoding="utf-8"))
                if obj.get("id"):
                    data[mn] = int(obj["id"])
            except Exception:
                pass
    return data


def save_ids(data):
    os.makedirs(WORK_DIR, exist_ok=True)
    with open(IDS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_game_steam_id(mod_name, pub_id):
    dst_dir = os.path.join(GAME_MODS_DIR, mod_name)
    if os.path.isdir(dst_dir):
        sid_path = os.path.join(dst_dir, "SteamId.json")
        with open(sid_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("{\n\"id\": " + str(int(pub_id)) + "\n}")


class SteamClient:
    """Thin ctypes wrapper around Valve's flat steam_api64.dll exports."""

    def __init__(self):
        plugin_dir = os.path.join(GAME_ROOT, "The Executive_Data", "Plugins", "x86_64")
        dll_path = os.path.join(plugin_dir, "steam_api64.dll")
        if not os.path.isfile(dll_path):
            raise FileNotFoundError(f"steam_api64.dll not found: {dll_path}")

        os.environ["SteamAppId"] = str(APP_ID)
        os.environ["SteamGameId"] = str(APP_ID)
        ctypes.windll.kernel32.SetEnvironmentVariableA(b"SteamAppId", str(APP_ID).encode("ascii"))
        ctypes.windll.kernel32.SetEnvironmentVariableA(b"SteamGameId", str(APP_ID).encode("ascii"))

        self._dll_dir_handle = os.add_dll_directory(plugin_dir) if hasattr(os, "add_dll_directory") else None
        self.dll = ctypes.CDLL(dll_path)
        self._bind()
        self._initialized = False

    def _bind(self):
        d = self.dll
        d.SteamAPI_InitFlat.argtypes = [c_void_p]
        d.SteamAPI_InitFlat.restype = c_int32
        d.SteamAPI_Shutdown.argtypes = []
        d.SteamAPI_Shutdown.restype = None
        d.SteamAPI_RunCallbacks.argtypes = []
        d.SteamAPI_RunCallbacks.restype = None

        d.SteamAPI_SteamUser_v023.argtypes = []
        d.SteamAPI_SteamUser_v023.restype = c_void_p
        d.SteamAPI_SteamFriends_v017.argtypes = []
        d.SteamAPI_SteamFriends_v017.restype = c_void_p
        d.SteamAPI_SteamUtils_v010.argtypes = []
        d.SteamAPI_SteamUtils_v010.restype = c_void_p
        d.SteamAPI_SteamUGC_v020.argtypes = []
        d.SteamAPI_SteamUGC_v020.restype = c_void_p

        d.SteamAPI_ISteamUser_BLoggedOn.argtypes = [c_void_p]
        d.SteamAPI_ISteamUser_BLoggedOn.restype = c_bool
        d.SteamAPI_ISteamUser_GetSteamID.argtypes = [c_void_p]
        d.SteamAPI_ISteamUser_GetSteamID.restype = c_uint64
        d.SteamAPI_ISteamFriends_GetPersonaName.argtypes = [c_void_p]
        d.SteamAPI_ISteamFriends_GetPersonaName.restype = c_char_p

        d.SteamAPI_ISteamUtils_IsAPICallCompleted.argtypes = [c_void_p, c_uint64, ctypes.POINTER(c_bool)]
        d.SteamAPI_ISteamUtils_IsAPICallCompleted.restype = c_bool
        d.SteamAPI_ISteamUtils_GetAPICallResult.argtypes = [
            c_void_p, c_uint64, c_void_p, c_int32, c_int32, ctypes.POINTER(c_bool)
        ]
        d.SteamAPI_ISteamUtils_GetAPICallResult.restype = c_bool

        d.SteamAPI_ISteamUGC_CreateItem.argtypes = [c_void_p, c_uint32, c_int32]
        d.SteamAPI_ISteamUGC_CreateItem.restype = c_uint64
        d.SteamAPI_ISteamUGC_StartItemUpdate.argtypes = [c_void_p, c_uint32, c_uint64]
        d.SteamAPI_ISteamUGC_StartItemUpdate.restype = c_uint64
        d.SteamAPI_ISteamUGC_SetItemTitle.argtypes = [c_void_p, c_uint64, c_char_p]
        d.SteamAPI_ISteamUGC_SetItemTitle.restype = c_bool
        d.SteamAPI_ISteamUGC_SetItemDescription.argtypes = [c_void_p, c_uint64, c_char_p]
        d.SteamAPI_ISteamUGC_SetItemDescription.restype = c_bool
        d.SteamAPI_ISteamUGC_SetItemVisibility.argtypes = [c_void_p, c_uint64, c_int32]
        d.SteamAPI_ISteamUGC_SetItemVisibility.restype = c_bool
        d.SteamAPI_ISteamUGC_SetItemContent.argtypes = [c_void_p, c_uint64, c_char_p]
        d.SteamAPI_ISteamUGC_SetItemContent.restype = c_bool
        d.SteamAPI_ISteamUGC_SetItemPreview.argtypes = [c_void_p, c_uint64, c_char_p]
        d.SteamAPI_ISteamUGC_SetItemPreview.restype = c_bool
        d.SteamAPI_ISteamUGC_SubmitItemUpdate.argtypes = [c_void_p, c_uint64, c_char_p]
        d.SteamAPI_ISteamUGC_SubmitItemUpdate.restype = c_uint64
        d.SteamAPI_ISteamUGC_GetItemUpdateProgress.argtypes = [
            c_void_p, c_uint64, ctypes.POINTER(c_uint64), ctypes.POINTER(c_uint64)
        ]
        d.SteamAPI_ISteamUGC_GetItemUpdateProgress.restype = c_int32
        d.SteamAPI_ISteamUGC_AddDependency.argtypes = [c_void_p, c_uint64, c_uint64]
        d.SteamAPI_ISteamUGC_AddDependency.restype = c_uint64

    def __enter__(self):
        err_buf = create_string_buffer(1024)
        rc = self.dll.SteamAPI_InitFlat(err_buf)
        if rc != 0:
            err_msg = err_buf.value.decode("utf-8", "replace")
            raise RuntimeError(f"SteamAPI_InitFlat failed (code={rc}): {err_msg}")
        self._initialized = True

        self.user = self.dll.SteamAPI_SteamUser_v023()
        self.friends = self.dll.SteamAPI_SteamFriends_v017()
        self.utils = self.dll.SteamAPI_SteamUtils_v010()
        self.ugc = self.dll.SteamAPI_SteamUGC_v020()

        if not self.dll.SteamAPI_ISteamUser_BLoggedOn(self.user):
            raise RuntimeError("Steam client is not logged on.")
        steam_id = self.dll.SteamAPI_ISteamUser_GetSteamID(self.user)
        persona = self.dll.SteamAPI_ISteamFriends_GetPersonaName(self.friends).decode("utf-8", "replace")
        print(f"Steam authenticated: {persona} (SteamID={steam_id}, AppID={APP_ID})")
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._initialized:
            self.dll.SteamAPI_Shutdown()
            self._initialized = False
        if self._dll_dir_handle is not None:
            self._dll_dir_handle.close()

    def wait_call(self, call_handle, struct_cls, callback_id, timeout=180.0, progress_handle=None):
        if not call_handle:
            raise RuntimeError(f"Steam API call handle is 0 for callback {callback_id}")
        deadline = time.monotonic() + timeout
        io_failed = c_bool(False)
        last_log = 0.0
        while time.monotonic() < deadline:
            self.dll.SteamAPI_RunCallbacks()
            done = self.dll.SteamAPI_ISteamUtils_IsAPICallCompleted(self.utils, call_handle, byref(io_failed))
            if done:
                if io_failed.value:
                    raise RuntimeError(f"Steam API call I/O failure for callback {callback_id}")
                out = struct_cls()
                res_failed = c_bool(False)
                ok = self.dll.SteamAPI_ISteamUtils_GetAPICallResult(
                    self.utils, call_handle, byref(out), ctypes.sizeof(struct_cls), callback_id, byref(res_failed)
                )
                if not ok or res_failed.value:
                    raise RuntimeError(f"GetAPICallResult failed for callback {callback_id} (ok={ok}, failed={res_failed.value})")
                return out
            if progress_handle and time.monotonic() - last_log > 2.0:
                proc = c_uint64(0)
                tot = c_uint64(0)
                st = self.dll.SteamAPI_ISteamUGC_GetItemUpdateProgress(self.ugc, progress_handle, byref(proc), byref(tot))
                if tot.value > 0:
                    print(f"    upload progress: status={st} ({proc.value}/{tot.value} bytes)")
                last_log = time.monotonic()
            time.sleep(0.1)
        raise TimeoutError(f"Timed out waiting for Steam callback {callback_id}")

    def create_item(self, file_type):
        h = self.dll.SteamAPI_ISteamUGC_CreateItem(self.ugc, APP_ID, file_type)
        return self.wait_call(h, CreateItemResult_t, CB_CREATE_ITEM)

    def update_item(
        self,
        pub_id,
        title,
        description,
        visibility=None,
        content_dir=None,
        preview_file=None,
        change_note="Update",
    ):
        uh = self.dll.SteamAPI_ISteamUGC_StartItemUpdate(self.ugc, APP_ID, int(pub_id))
        if not uh:
            raise RuntimeError(f"StartItemUpdate failed for {pub_id}")
        if not self.dll.SteamAPI_ISteamUGC_SetItemTitle(self.ugc, uh, title.encode("utf-8")):
            raise RuntimeError(f"SetItemTitle failed for {pub_id}")
        if not self.dll.SteamAPI_ISteamUGC_SetItemDescription(self.ugc, uh, description.encode("utf-8")):
            raise RuntimeError(f"SetItemDescription failed for {pub_id}")
        if visibility is not None:
            if not self.dll.SteamAPI_ISteamUGC_SetItemVisibility(self.ugc, uh, visibility):
                raise RuntimeError(f"SetItemVisibility failed for {pub_id}")
        if content_dir is not None:
            if not self.dll.SteamAPI_ISteamUGC_SetItemContent(self.ugc, uh, os.path.abspath(content_dir).encode("utf-8")):
                raise RuntimeError(f"SetItemContent failed for {pub_id}: {content_dir}")
        if preview_file is not None:
            if not self.dll.SteamAPI_ISteamUGC_SetItemPreview(self.ugc, uh, os.path.abspath(preview_file).encode("utf-8")):
                raise RuntimeError(f"SetItemPreview failed for {pub_id}: {preview_file}")
        ch = self.dll.SteamAPI_ISteamUGC_SubmitItemUpdate(self.ugc, uh, change_note.encode("utf-8"))
        return self.wait_call(ch, SubmitItemUpdateResult_t, CB_SUBMIT_UPDATE, progress_handle=uh)

    def add_dependency(self, parent_id, child_id):
        h = self.dll.SteamAPI_ISteamUGC_AddDependency(self.ugc, int(parent_id), int(child_id))
        return self.wait_call(h, AddUGCDependencyResult_t, CB_ADD_DEPENDENCY)


def build_collection_description(ids):
    lines = []
    labels = [
        ("TheExecutive_KO_Core", "1/4 코어 (Core · 27행)", "메뉴 · 설정 · 난이도 · 모드 UI"),
        ("TheExecutive_KO_Shared", "2/4 핵심 UI · 사건 · IP (Shared · 1,604행)", "용어 통일 · 사건 · IP · 샌드박스"),
        ("TheExecutive_KO_Hollywood", "3/4 할리우드 (Hollywood · 1,343행)", "파손 영화 1,285편 복구 · 배급사 57곳"),
        ("TheExecutive_KO_Chinawood", "4/4 차이나우드 (Chinawood · 6,423행)", "미번역 영화 6,361편 완역 · 배급사 62곳"),
    ]
    for mn, label, scope in labels:
        mid = ids[mn]
        lines.append(f"[*][url=https://steamcommunity.com/sharedfiles/filedetails/?id={mid}][b]{label}[/b][/url] — {scope}")
    items_block = "\n".join(lines)
    return (
        "[b]The Executive 한국어 개선 4종 통합 컬렉션 (총 9,397행)[/b]\n"
        "바닐라 한국어의 오역·용어 불일치·번역 누락·로마자/LLM 파손 영화 제목과 100% 영문 미번역 차이나우드를 한 번에 교정합니다.\n\n"
        "[h2]포함된 4종 모드 ([모두 구독] 권장)[/h2]\n"
        "[list]\n"
        f"{items_block}\n"
        "[/list]\n\n"
        "[h2]특징 및 안내[/h2]\n"
        "[list]\n"
        "[*]게임 기본 1,986자 정적 폰트 0깨짐 검증 → [b]창작마당 구독만으로[/b] 글자 깨짐(□) 없이 정상 출력\n"
        "[*]원본 Data/ 무수정(Diff 덮어쓰기) · 기존 세이브 및 게임 업데이트 호환\n"
        "[*]구독 후 게임 내 [b]모드 (Mods)[/b] 메뉴에서 4개 모듈 활성화 확인 후 플레이\n"
        "[*]선택형 BepInEx 동적 폰트(직접 입력 11,172자 · 영문 UI '한국어' · 한국식 날짜 · 자동 조사): [url=https://github.com/dutchshelljoa-ai/the-executive-ko-patch]GitHub 저장소 · 원클릭 설치기[/url]\n"
        "[/list]"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadata-only", action="store_true", help="Update title/description only on existing Workshop IDs.")
    args = ap.parse_args()

    ids = load_ids()
    legal_needed = False

    with SteamClient() as steam:
        if args.metadata_only:
            print("=== Pass 3: Cross-linking Workshop descriptions ===")
            for mn in MOD_NAMES:
                if mn not in ids:
                    raise KeyError(f"Missing published Workshop ID for {mn}")
                sp = json.load(open(os.path.join(MODS_DIR, mn, "SteamParams.json"), "r", encoding="utf-8"))
                res = steam.update_item(
                    ids[mn],
                    sp["title"],
                    sp["description"],
                    change_note="v1.0.0: Cross-link Workshop URLs and clean BBCode description",
                )
                print(f"  {mn} (id={ids[mn]}): EResult={res.m_eResult}, legal={res.m_bUserNeedsToAcceptWorkshopLegalAgreement}")
                if res.m_eResult != K_ERESULT_OK:
                    raise RuntimeError(f"Metadata update failed for {mn}: EResult={res.m_eResult}")
                if res.m_bUserNeedsToAcceptWorkshopLegalAgreement:
                    legal_needed = True
        else:
            print("=== Pass 1: Publishing 4 Korean improvement mods ===")
            for mn in MOD_NAMES:
                mdir = os.path.join(MODS_DIR, mn)
                sp = json.load(open(os.path.join(mdir, "SteamParams.json"), "r", encoding="utf-8"))
                preview = os.path.join(mdir, "SteamPreview.png")
                if mn not in ids:
                    cres = steam.create_item(K_EWORKSHOP_COMMUNITY)
                    print(f"  CreateItem({mn}): EResult={cres.m_eResult}, id={cres.m_nPublishedFileId}, legal={cres.m_bUserNeedsToAcceptWorkshopLegalAgreement}")
                    if cres.m_eResult != K_ERESULT_OK or not cres.m_nPublishedFileId:
                        raise RuntimeError(f"CreateItem failed for {mn}: EResult={cres.m_eResult}")
                    ids[mn] = int(cres.m_nPublishedFileId)
                    save_ids(ids)
                    write_game_steam_id(mn, ids[mn])
                    if cres.m_bUserNeedsToAcceptWorkshopLegalAgreement:
                        legal_needed = True
                else:
                    write_game_steam_id(mn, ids[mn])
                    print(f"  Reusing existing ID for {mn}: {ids[mn]}")

                ures = steam.update_item(
                    ids[mn],
                    sp["title"],
                    sp["description"],
                    visibility=K_VISIBILITY_PUBLIC,
                    content_dir=mdir,
                    preview_file=preview,
                    change_note="v1.0.0: Initial Korean improvement release",
                )
                print(f"  SubmitItemUpdate({mn}, id={ids[mn]}): EResult={ures.m_eResult}, legal={ures.m_bUserNeedsToAcceptWorkshopLegalAgreement}")
                if ures.m_eResult != K_ERESULT_OK:
                    raise RuntimeError(f"SubmitItemUpdate failed for {mn}: EResult={ures.m_eResult}")
                if ures.m_bUserNeedsToAcceptWorkshopLegalAgreement:
                    legal_needed = True

            print("\n=== Pass 2: Attempting Steam Workshop Collection creation ===")
            if "collection" not in ids:
                col_cres = steam.create_item(K_EWORKSHOP_COLLECTION)
                print(f"  CreateItem(COLLECTION): EResult={col_cres.m_eResult}, id={col_cres.m_nPublishedFileId}, legal={col_cres.m_bUserNeedsToAcceptWorkshopLegalAgreement}")
                if col_cres.m_eResult == K_ERESULT_OK and col_cres.m_nPublishedFileId:
                    ids["collection"] = int(col_cres.m_nPublishedFileId)
                    save_ids(ids)
                    if col_cres.m_bUserNeedsToAcceptWorkshopLegalAgreement:
                        legal_needed = True
                else:
                    ids["collection_create_eresult"] = int(col_cres.m_eResult)
                    save_ids(ids)

            if "collection" in ids:
                col_id = ids["collection"]
                col_icon = os.path.join(WORKSHOP_DIR, "SteamCollection_Icon.png")
                col_title = "The Executive 한국어 개선 패치 (4종 통합 컬렉션)"
                col_desc = build_collection_description(ids)
                col_ures = steam.update_item(
                    col_id,
                    col_title,
                    col_desc,
                    visibility=K_VISIBILITY_PUBLIC,
                    preview_file=col_icon,
                    change_note="v1.0.0: 4-module Korean improvement collection",
                )
                print(f"  SubmitItemUpdate(COLLECTION, id={col_id}): EResult={col_ures.m_eResult}, legal={col_ures.m_bUserNeedsToAcceptWorkshopLegalAgreement}")
                if col_ures.m_eResult == K_ERESULT_OK:
                    for mn in MOD_NAMES:
                        dres = steam.add_dependency(col_id, ids[mn])
                        print(f"  AddDependency(col={col_id} -> {mn}={ids[mn]}): EResult={dres.m_eResult}")
                elif col_ures.m_bUserNeedsToAcceptWorkshopLegalAgreement:
                    legal_needed = True

    print(f"\nWorkshop Legal Agreement Required: {legal_needed}")
    print("Published IDs:", json.dumps(ids, ensure_ascii=False))


if __name__ == "__main__":
    main()
