import hashlib
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import GAME_MODS_DIR, ROOT

MODS_DIR = os.path.join(ROOT, "mods")
RELEASE_DIR = os.path.join(ROOT, "release")
PLUGIN_DLL = os.path.join(ROOT, "bepinex_plugin", "out", "TheExecutive_KO_DynamicFont.dll")
BEPINEX_DEPS = os.path.join(ROOT, "bepinex_plugin", "deps")

REPO_URL = "https://github.com/dutchshelljoa-ai/the-executive-ko-patch"
MODS_ZIP_NAME = "TheExecutive_KO_Workshop_4Mods_v1.0.zip"
BEP_ZIP_NAME = "TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip"
CMD_NAME = "Install_TheExecutive_KO.cmd"
SUMS_NAME = "SHA256SUMS.txt"

MOD_NAMES = [
    "TheExecutive_KO_Core",
    "TheExecutive_KO_Shared",
    "TheExecutive_KO_Hollywood",
    "TheExecutive_KO_Chinawood",
]

PS_FIND_GAME_ROOT = r'''function Resolve-GameRoot {
    param(
        [string]$Explicit = '',
        [bool]$AllowPrompt = $false
    )

    $candidates = New-Object System.Collections.Generic.List[string]
    if (-not [string]::IsNullOrWhiteSpace($Explicit)) {
        $candidates.Add($Explicit.Trim().Trim('"'))
    }
    if (-not [string]::IsNullOrWhiteSpace($env:THE_EXECUTIVE_DIR)) {
        $candidates.Add($env:THE_EXECUTIVE_DIR.Trim().Trim('"'))
    }

    try {
        $steamPath = (Get-ItemProperty -Path 'HKCU:\Software\Valve\Steam' -Name 'SteamPath' -ErrorAction Stop).SteamPath
        if (-not [string]::IsNullOrWhiteSpace($steamPath)) {
            $candidates.Add((Join-Path $steamPath 'steamapps\common\The Executive'))
            $vdfPath = Join-Path $steamPath 'steamapps\libraryfolders.vdf'
            if (Test-Path -LiteralPath $vdfPath) {
                $vdfText = Get-Content -LiteralPath $vdfPath -Raw -Encoding UTF8
                foreach ($m in [regex]::Matches($vdfText, '"path"\s+"([^"]+)"')) {
                    $lib = $m.Groups[1].Value -replace '\\\\', '\'
                    $candidates.Add((Join-Path $lib 'steamapps\common\The Executive'))
                }
            }
        }
    } catch {}

    $candidates.Add('C:\Program Files (x86)\Steam\steamapps\common\The Executive')
    foreach ($drive in @('C', 'D', 'E', 'F', 'G')) {
        $candidates.Add("${drive}:\SteamLibrary\steamapps\common\The Executive")
        $candidates.Add("${drive}:\Steam\steamapps\common\The Executive")
    }

    foreach ($c in $candidates) {
        if ([string]::IsNullOrWhiteSpace($c)) { continue }
        if (Test-Path -LiteralPath (Join-Path $c 'The Executive.exe')) {
            return $c
        }
    }

    if ($AllowPrompt) {
        Write-Host ""
        Write-Host "[!] Steam 라이브러리에서 The Executive 설치 폴더를 자동으로 찾지 못했습니다." -ForegroundColor Yellow
        while ($true) {
            $entered = (Read-Host "The Executive.exe가 있는 폴더 경로를 입력하세요 (취소는 엔터)").Trim().Trim('"')
            if ([string]::IsNullOrWhiteSpace($entered)) {
                throw "사용자가 설치를 취소했습니다."
            }
            if (Test-Path -LiteralPath (Join-Path $entered 'The Executive.exe')) {
                return $entered
            }
            Write-Host "해당 경로에서 'The Executive.exe'를 찾을 수 없습니다: $entered" -ForegroundColor Red
        }
    }

    throw "The Executive 설치 폴더를 찾을 수 없습니다. -GameRoot '<폴더 경로>' 옵션을 지정하거나 `$env:THE_EXECUTIVE_DIR을 설정하세요."
}'''


def make_mods_zip(zip_path):
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for mn in MOD_NAMES:
            mdir = os.path.join(MODS_DIR, mn)
            for root, _, files in os.walk(mdir):
                for fn in sorted(files):
                    full = os.path.join(root, fn)
                    arc = os.path.relpath(full, MODS_DIR)
                    zf.write(full, arc)
    print(f"Created {zip_path} ({os.path.getsize(zip_path):,} bytes)")


def make_bepinex_zip(zip_path):
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for item in ("winhttp.dll", "doorstop_config.ini", ".doorstop_version", "changelog.txt"):
            p = os.path.join(BEPINEX_DEPS, item)
            if os.path.isfile(p):
                zf.write(p, item)
        core_dir = os.path.join(BEPINEX_DEPS, "BepInEx")
        for root, _, files in os.walk(core_dir):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, BEPINEX_DEPS)
                zf.write(full, arc)
        zf.write(PLUGIN_DLL, os.path.join("BepInEx", "plugins", "TheExecutive_KO_DynamicFont.dll"))
    print(f"Created {zip_path} ({os.path.getsize(zip_path):,} bytes)")


def build_install_cmd():
    return f'''@echo off
setlocal
chcp 65001 >nul
set "TEKO_CMD=%~f0"
set "TEKO_TMP=%TEMP%\\teko_installer_%RANDOM%%RANDOM%.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$m='#__TEKO_PS_'+'START__'; $s=([IO.File]::ReadAllText($env:TEKO_CMD,[Text.Encoding]::UTF8) -split $m,2)[1]; if(-not $s){{throw 'Installer payload marker not found'}}; [IO.File]::WriteAllText($env:TEKO_TMP,$s,(New-Object Text.UTF8Encoding $true))"
if errorlevel 1 exit /b %errorlevel%
powershell -NoProfile -ExecutionPolicy Bypass -File "%TEKO_TMP%" %*
set "TEKO_RC=%ERRORLEVEL%"
del /f /q "%TEKO_TMP%" >nul 2>&1
exit /b %TEKO_RC%
#__TEKO_PS_START__
param(
    [ValidateSet('','Mods','All','BepInEx','Uninstall')][string]$Mode = '',
    [string]$GameRoot = '',
    [string]$LocalDir = '',
    [switch]$NoPause
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
try {{
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    [Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
}} catch {{}}

$RepoUrl = '{REPO_URL}'
$RepoBase = "$RepoUrl/releases/latest/download"
$ModsZip = '{MODS_ZIP_NAME}'
$BepZip = '{BEP_ZIP_NAME}'
$SumsFile = '{SUMS_NAME}'
$ModNames = @('TheExecutive_KO_Core','TheExecutive_KO_Shared','TheExecutive_KO_Hollywood','TheExecutive_KO_Chinawood')

{PS_FIND_GAME_ROOT}

function Read-Checksums {{
    param([string]$SumsPath)
    $map = @{{}}
    foreach ($line in (Get-Content -LiteralPath $SumsPath -Encoding UTF8)) {{
        if ($line -match '^\\s*([0-9a-fA-F]{{64}})\\s+\\*?(.+?)\\s*$') {{
            $map[$matches[2].Trim()] = $matches[1].ToLowerInvariant()
        }}
    }}
    return $map
}}

function Verify-Sha256 {{
    param(
        [string]$FilePath,
        [string]$ExpectedHash,
        [string]$Label
    )
    $actual = (Get-FileHash -LiteralPath $FilePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $ExpectedHash.ToLowerInvariant()) {{
        throw "SHA-256 무결성 검증 실패 ($Label): expected=$ExpectedHash, actual=$actual"
    }}
    Write-Host "  [SHA-256 OK] $Label" -ForegroundColor DarkGreen
}}

$script:DlCacheDir = $null
$script:RemoteSums = $null

function Get-VerifiedAsset {{
    param([string]$FileName)

    $searchDir = if (-not [string]::IsNullOrWhiteSpace($LocalDir)) {{
        $LocalDir
    }} elseif (-not [string]::IsNullOrWhiteSpace($env:TEKO_CMD)) {{
        Split-Path -Parent $env:TEKO_CMD
    }} else {{
        $PSScriptRoot
    }}

    if (-not [string]::IsNullOrWhiteSpace($searchDir)) {{
        $localZip = Join-Path $searchDir $FileName
        if (Test-Path -LiteralPath $localZip) {{
            Write-Host "[로컬 파일 사용] $localZip" -ForegroundColor Cyan
            $localSumsPath = Join-Path $searchDir $SumsFile
            if (Test-Path -LiteralPath $localSumsPath) {{
                $sums = Read-Checksums -SumsPath $localSumsPath
                if (-not $sums.ContainsKey($FileName)) {{
                    throw "로컬 $SumsFile 에 '$FileName' 항목이 없습니다."
                }}
                Verify-Sha256 -FilePath $localZip -ExpectedHash $sums[$FileName] -Label $FileName
            }}
            return $localZip
        }}
    }}

    if (-not $script:DlCacheDir) {{
        $tag = "$PID" + "_" + ([Guid]::NewGuid().ToString('N').Substring(0, 8))
        $script:DlCacheDir = Join-Path $env:TEMP ("teko_dl_" + $tag)
        New-Item -ItemType Directory -Force -Path $script:DlCacheDir | Out-Null
    }}

    if (-not $script:RemoteSums) {{
        $sumsPath = Join-Path $script:DlCacheDir $SumsFile
        Write-Host "[다운로드] $SumsFile ..." -ForegroundColor Cyan
        Invoke-WebRequest -Uri "$RepoBase/$SumsFile" -OutFile $sumsPath -UseBasicParsing
        $script:RemoteSums = Read-Checksums -SumsPath $sumsPath
    }}

    if (-not $script:RemoteSums.ContainsKey($FileName)) {{
        throw "원격 $SumsFile 에 '$FileName' 해시가 없습니다."
    }}

    $dlZip = Join-Path $script:DlCacheDir $FileName
    Write-Host "[다운로드] $FileName ..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri "$RepoBase/$FileName" -OutFile $dlZip -UseBasicParsing
    Verify-Sha256 -FilePath $dlZip -ExpectedHash $script:RemoteSums[$FileName] -Label $FileName
    return $dlZip
}}

function Install-ModsPackage {{
    param([string]$TargetRoot)
    $zipPath = Get-VerifiedAsset -FileName $ModsZip
    $modsDir = Join-Path $TargetRoot 'Mods'
    New-Item -ItemType Directory -Force -Path $modsDir | Out-Null
    foreach ($mn in $ModNames) {{
        $dst = Join-Path $modsDir $mn
        if (Test-Path -LiteralPath $dst) {{
            Remove-Item -LiteralPath $dst -Recurse -Force
        }}
    }}
    Expand-Archive -LiteralPath $zipPath -DestinationPath $modsDir -Force
    Write-Host "[완료] 4종 한글화 모드 설치 완료 -> $modsDir" -ForegroundColor Green
}}

function Install-BepInExPackage {{
    param([string]$TargetRoot)
    $zipPath = Get-VerifiedAsset -FileName $BepZip
    Expand-Archive -LiteralPath $zipPath -DestinationPath $TargetRoot -Force
    Write-Host "[완료] BepInEx 동적 폰트 & UX 플러그인 설치 완료 -> $TargetRoot" -ForegroundColor Green
}}

function Uninstall-Patch {{
    param([string]$TargetRoot)
    $removed = 0
    $modsDir = Join-Path $TargetRoot 'Mods'
    foreach ($mn in $ModNames) {{
        $dst = Join-Path $modsDir $mn
        if (Test-Path -LiteralPath $dst) {{
            Remove-Item -LiteralPath $dst -Recurse -Force
            Write-Host "  제거: $dst"
            $removed++
        }}
    }}

    $bepDir = Join-Path $TargetRoot 'BepInEx'
    $hadBep = Test-Path -LiteralPath $bepDir
    $bepItems = @('winhttp.dll', 'doorstop_config.ini', '.doorstop_version', 'BepInEx')
    if ($hadBep) {{
        $bepItems += 'changelog.txt'
    }}
    foreach ($item in $bepItems) {{
        $p = Join-Path $TargetRoot $item
        if (Test-Path -LiteralPath $p) {{
            Remove-Item -LiteralPath $p -Recurse -Force
            Write-Host "  제거: $p"
            $removed++
        }}
    }}

    if ($removed -eq 0) {{
        Write-Host "[안내] 제거할 한글화 모드나 BepInEx 파일이 없습니다." -ForegroundColor Yellow
    }} else {{
        Write-Host "[완료] 패치 제거 및 원본 상태 복구 완료 (원본 Data/ 폴더 무수정)" -ForegroundColor Green
    }}
}}

$exitCode = 0
try {{
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host " The Executive 한국어 개선 패치 설치 도우미 v1.0" -ForegroundColor White
    Write-Host " GitHub: $RepoUrl" -ForegroundColor Gray
    Write-Host "============================================================" -ForegroundColor Cyan

    $selectedMode = $Mode
    if ([string]::IsNullOrWhiteSpace($selectedMode)) {{
        Write-Host ""
        Write-Host "설치할 작업을 선택하세요:"
        Write-Host "  [1] 4종 한글화 모드 설치 (창작마당 호환 / 바닐라 안전, 추천)"
        Write-Host "  [2] 4종 모드 + BepInEx 동적 폰트 & UX 애드온 전체 설치"
        Write-Host "  [3] BepInEx 동적 폰트 & UX 애드온만 추가 설치 (창작마당 구독자용)"
        Write-Host "  [4] 패치 완전 제거 / 원본 상태 복구 (4종 모드 & BepInEx 제거)"
        Write-Host "  [0] 종료"
        Write-Host ""
        $choice = (Read-Host "번호 입력 (0-4)").Trim()
        switch ($choice) {{
            '1' {{ $selectedMode = 'Mods' }}
            '2' {{ $selectedMode = 'All' }}
            '3' {{ $selectedMode = 'BepInEx' }}
            '4' {{ $selectedMode = 'Uninstall' }}
            '0' {{ Write-Host "종료합니다."; return }}
            default {{ throw "잘못된 선택입니다: '$choice'" }}
        }}
    }}

    $allowPrompt = [string]::IsNullOrWhiteSpace($Mode) -and (-not $NoPause)
    $resolvedRoot = Resolve-GameRoot -Explicit $GameRoot -AllowPrompt $allowPrompt
    Write-Host "[게임 폴더] $resolvedRoot" -ForegroundColor Gray

    switch ($selectedMode) {{
        'Mods' {{
            Install-ModsPackage -TargetRoot $resolvedRoot
            Write-Host "`n게임 실행 후 [모드 (Mods)] 메뉴에서 4개 모듈 활성화 여부를 확인하세요." -ForegroundColor Gray
        }}
        'All' {{
            Install-ModsPackage -TargetRoot $resolvedRoot
            Install-BepInExPackage -TargetRoot $resolvedRoot
            Write-Host "`n게임 실행 후 [모드 (Mods)] 메뉴에서 4개 모듈 활성화 여부를 확인하세요." -ForegroundColor Gray
        }}
        'BepInEx' {{
            Install-BepInExPackage -TargetRoot $resolvedRoot
        }}
        'Uninstall' {{
            Uninstall-Patch -TargetRoot $resolvedRoot
        }}
    }}
}} catch {{
    $exitCode = 1
    Write-Host ""
    Write-Host "[오류] $($_.Exception.Message)" -ForegroundColor Red
}} finally {{
    if ($script:DlCacheDir -and (Test-Path -LiteralPath $script:DlCacheDir)) {{
        Remove-Item -LiteralPath $script:DlCacheDir -Recurse -Force -ErrorAction SilentlyContinue
    }}
    if (-not $NoPause) {{
        Write-Host ""
        Read-Host "계속하려면 Enter 키를 누르세요" | Out-Null
    }}
}}

exit $exitCode
'''


def write_scripts_and_docs():
    install_mods_ps1 = f'''param(
    [string]$GameRoot = ''
)
$ErrorActionPreference = 'Stop'

{PS_FIND_GAME_ROOT}

$resolvedRoot = Resolve-GameRoot -Explicit $GameRoot -AllowPrompt $false
$srcMods = Join-Path (Split-Path -Parent $PSScriptRoot) 'mods'
if (-not (Test-Path -LiteralPath (Join-Path $srcMods 'TheExecutive_KO_Core'))) {{
    $srcMods = $PSScriptRoot
}}
$dstMods = Join-Path $resolvedRoot 'Mods'
New-Item -ItemType Directory -Force -Path $dstMods | Out-Null
$names = @('TheExecutive_KO_Core','TheExecutive_KO_Shared','TheExecutive_KO_Hollywood','TheExecutive_KO_Chinawood')
foreach ($n in $names) {{
    $src = Join-Path $srcMods $n
    if (-not (Test-Path -LiteralPath $src)) {{
        throw "Mod folder not found: $src"
    }}
    $dst = Join-Path $dstMods $n
    if (Test-Path -LiteralPath $dst) {{ Remove-Item -LiteralPath $dst -Recurse -Force }}
    Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
    Write-Output "Installed mod: $dst"
}}
Write-Output 'Done. Enable all 4 modules in the in-game Mods menu if needed.'
'''

    install_bep_ps1 = f'''param(
    [string]$GameRoot = ''
)
$ErrorActionPreference = 'Stop'

{PS_FIND_GAME_ROOT}

$resolvedRoot = Resolve-GameRoot -Explicit $GameRoot -AllowPrompt $false
$zipPath = Join-Path $PSScriptRoot '{BEP_ZIP_NAME}'
if (-not (Test-Path -LiteralPath $zipPath)) {{
    throw "Missing ZIP: $zipPath"
}}
Expand-Archive -LiteralPath $zipPath -DestinationPath $resolvedRoot -Force
Write-Output "Installed BepInEx + TheExecutive_KO_DynamicFont.dll into: $resolvedRoot"
Write-Output "Config will be created at: $resolvedRoot\\BepInEx\\config\\com.theexecutive.ko.dynamicfont.cfg after first launch."
'''

    readme = f"""# The Executive 한글화 개선 패치 (방식 B: 창작마당 4종 모드 + 선택형 BepInEx 동적 폰트)

GitHub 저장소: {REPO_URL}

## 1. 구성 안내

### A. 창작마당 호환 4종 모드 (`mods/` 및 `{MODS_ZIP_NAME}`)
원본 `Data/`를 전혀 건드리지 않는 공식 모드 포맷이며, **기존 게임의 정적 폰트 1,986자 화이트리스트**를 100% 준수해 BepInEx 없이도 글자 깨짐(`□`) 없이 바로 동작합니다.

1. **`TheExecutive_KO_Core`** (`context: "core"`): 메인 메뉴, 설정, 난이도, 모드 관리자 UI 수정 (`한국인` -> `한국어`, `위치ye` 오타, `\\n` 노출 등)
2. **`TheExecutive_KO_Shared`** (`context: "shared"`): 핵심 용어 통일 (`소다미터/소다 점수`, `아보카도`, `평판`, `무한 모드`, `로미상`, `박스 오피스`, `평론가`), 누락·플레이스홀더(`{{movie title}}`, `TIM`)·오역 교정, 후반 AI 번역 사건/IP UI 전면 윤문, IP 라이선스(1,613행) & 샌드박스 영화(`Locket -> 로켓 펜던트` 등) 개선
3. **`TheExecutive_KO_Hollywood`** (`context: "hollywood"`): 파손된 할리우드 영화 1,289편 복구 + 미국 패러디 배급사 62곳 한국어화 + 감독명 버그 1건 수정
4. **`TheExecutive_KO_Chinawood`** (`context: "chinawood"`): 미번역 차이나우드 영화 6,375편 전면 한글화 + 중국 배급사 62곳 한국어화

### B. 선택형 BepInEx 동적 폰트 & UX 플러그인 (`{BEP_ZIP_NAME}`)
게임에 이미 내장된 `NotoSansKR` 폰트(`NOTOSANSKR-VARIABLEFONT_WGHT 4`)로 런타임 Dynamic `TMP_FontAsset` 폴백을 생성합니다.
- **11,172자 전체 한글 지원**: 유저가 직접 입력하는 스튜디오명·영화 제목·시놉시스나 타 모드 한글까지 깨짐(`□`) 완전 해소
- **영문 UI 드롭다운에서도 `한국어` 정상 표시** (`PatchLanguageDropdownName`)
- **한국식 날짜 어순 적용** (`1970년 1월`, `1970년 1분기` 등 — `PatchKoreanDateFormat`)
- **동적 조사 자동 보정** (`이(가)`, `은(는)`, `을(를)`, `와(과)`, `(으)로` — `PatchKoreanParticles`)
- 각 항목은 첫 실행 후 `BepInEx/config/com.theexecutive.ko.dynamicfont.cfg`에서 개별 ON/OFF 가능합니다.

---

## 2. 설치 방법

### 방법 1: 원클릭 자동 설치 (`{CMD_NAME}` — 추천)
- GitHub Releases에서 `{CMD_NAME}`를 내려받아 실행하면 Steam 설치 경로를 자동 탐지하고 SHA-256 해시 검증 후 원하는 구성(4종 모드 / 전체 설치 / BepInEx만 / 완전 제거)을 자동 설치합니다.

### 방법 2: 수동 설치
1. **창작마당 4종 모드**:
   - `install_mods.ps1`을 실행하거나 `{MODS_ZIP_NAME}` 압축을 `<게임 설치 폴더>\\Mods\\`에 해제하세요.
   - 게임 실행 → `모드 (Mods)` 메뉴에서 4개 모듈이 모두 활성화되어 있는지 확인하세요.
2. **(선택) BepInEx 동적 폰트 & UX 애드온**:
   - `install_bepinex_addon.ps1`을 실행하거나 `{BEP_ZIP_NAME}`을 게임 루트(`The Executive.exe`가 있는 폴더)에 압축 해제하세요.
   - 제거 시 `{CMD_NAME}`의 `[4] 패치 완전 제거`를 선택하거나 게임 루트의 `winhttp.dll`, `doorstop_config.ini`, `.doorstop_version`, `BepInEx/` 폴더만 삭제하면 완전 원복됩니다.

---

## 3. Steam 창작마당 업로드 & 컬렉션 묶기 방법

1. 4개 모드 폴더(`TheExecutive_KO_Core`, `TheExecutive_KO_Shared`, `TheExecutive_KO_Hollywood`, `TheExecutive_KO_Chinawood`)가 게임 `Mods/` 폴더에 있는 상태에서 게임 실행
2. 메인 메뉴 → **모드 (Mods)** → 우측 상단 **모더 보기 (Modder View)** 활성화
3. 각 모드의 **게시하기 (Publish)** 버튼을 눌러 Steam 창작마당에 4개 아이템 업로드 (`SteamPreview.png`와 `SteamParams.json` 이미 완비)
4. Steam 창작마당 웹페이지에서 **"컬렉션 만들기"**로 4개 모드를 하나의 컬렉션으로 묶고, 설명란에 선택형 BepInEx 동적 폰트 애드온 안내 링크({REPO_URL})를 함께 기재하면 구독자가 **"모두 구독"** 한 번으로 설치할 수 있습니다.
"""

    with open(os.path.join(RELEASE_DIR, "install_mods.ps1"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(install_mods_ps1)
    with open(os.path.join(RELEASE_DIR, "install_bepinex_addon.ps1"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(install_bep_ps1)
    # Batch + PS1 hybrid MUST use UTF-8 without BOM + CRLF so cmd.exe parses @echo off cleanly.
    with open(os.path.join(RELEASE_DIR, CMD_NAME), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(build_install_cmd())
    with open(os.path.join(RELEASE_DIR, "README_KO.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)
    print(f"Wrote install_mods.ps1, install_bepinex_addon.ps1, {CMD_NAME}, README_KO.md")


def write_sha256_sums(sums_path):
    targets = [MODS_ZIP_NAME, BEP_ZIP_NAME, CMD_NAME]
    lines = []
    for name in targets:
        p = os.path.join(RELEASE_DIR, name)
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        lines.append(f"{h.hexdigest().lower()}  {name}")
    with open(sums_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {sums_path}")


def deploy_mods_to_game():
    if not os.path.isdir(os.path.dirname(GAME_MODS_DIR)):
        print(f"Skipping deploy to {GAME_MODS_DIR}: game directory not found.")
        return
    os.makedirs(GAME_MODS_DIR, exist_ok=True)
    for mn in MOD_NAMES:
        src = os.path.join(MODS_DIR, mn)
        dst = os.path.join(GAME_MODS_DIR, mn)
        steam_id_path = os.path.join(dst, "SteamId.json")
        saved_steam_id = None
        if os.path.isfile(steam_id_path):
            with open(steam_id_path, "rb") as f:
                saved_steam_id = f.read()
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        if saved_steam_id is not None:
            with open(os.path.join(dst, "SteamId.json"), "wb") as f:
                f.write(saved_steam_id)
        print(f"Deployed {mn} -> {dst}")


def main():
    os.makedirs(RELEASE_DIR, exist_ok=True)
    make_mods_zip(os.path.join(RELEASE_DIR, MODS_ZIP_NAME))
    make_bepinex_zip(os.path.join(RELEASE_DIR, BEP_ZIP_NAME))
    write_scripts_and_docs()
    write_sha256_sums(os.path.join(RELEASE_DIR, SUMS_NAME))
    deploy_mods_to_game()


if __name__ == "__main__":
    main()
