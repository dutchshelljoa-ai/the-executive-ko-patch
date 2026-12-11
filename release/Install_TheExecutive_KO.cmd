@echo off
setlocal
chcp 65001 >nul
set "TEKO_CMD=%~f0"
set "TEKO_TMP=%TEMP%\teko_installer_%RANDOM%%RANDOM%.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$m='#__TEKO_PS_'+'START__'; $s=([IO.File]::ReadAllText($env:TEKO_CMD,[Text.Encoding]::UTF8) -split $m,2)[1]; if(-not $s){throw 'Installer payload marker not found'}; [IO.File]::WriteAllText($env:TEKO_TMP,$s,(New-Object Text.UTF8Encoding $true))"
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
try {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    [Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
} catch {}

$RepoUrl = 'https://github.com/dutchshelljoa-ai/the-executive-ko-patch'
$RepoBase = "$RepoUrl/releases/latest/download"
$ModsZip = 'TheExecutive_KO_Workshop_4Mods_v1.0.zip'
$BepZip = 'TheExecutive_KO_DynamicFont_BepInEx_v1.0.zip'
$SumsFile = 'SHA256SUMS.txt'
$ModNames = @('TheExecutive_KO_Core','TheExecutive_KO_Shared','TheExecutive_KO_Hollywood','TheExecutive_KO_Chinawood')

function Resolve-GameRoot {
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
}

function Read-Checksums {
    param([string]$SumsPath)
    $map = @{}
    foreach ($line in (Get-Content -LiteralPath $SumsPath -Encoding UTF8)) {
        if ($line -match '^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$') {
            $map[$matches[2].Trim()] = $matches[1].ToLowerInvariant()
        }
    }
    return $map
}

function Verify-Sha256 {
    param(
        [string]$FilePath,
        [string]$ExpectedHash,
        [string]$Label
    )
    $actual = (Get-FileHash -LiteralPath $FilePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $ExpectedHash.ToLowerInvariant()) {
        throw "SHA-256 무결성 검증 실패 ($Label): expected=$ExpectedHash, actual=$actual"
    }
    Write-Host "  [SHA-256 OK] $Label" -ForegroundColor DarkGreen
}

$script:DlCacheDir = $null
$script:RemoteSums = $null

function Get-VerifiedAsset {
    param([string]$FileName)

    $searchDir = if (-not [string]::IsNullOrWhiteSpace($LocalDir)) {
        $LocalDir
    } elseif (-not [string]::IsNullOrWhiteSpace($env:TEKO_CMD)) {
        Split-Path -Parent $env:TEKO_CMD
    } else {
        $PSScriptRoot
    }

    if (-not [string]::IsNullOrWhiteSpace($searchDir)) {
        $localZip = Join-Path $searchDir $FileName
        if (Test-Path -LiteralPath $localZip) {
            Write-Host "[로컬 파일 사용] $localZip" -ForegroundColor Cyan
            $localSumsPath = Join-Path $searchDir $SumsFile
            if (Test-Path -LiteralPath $localSumsPath) {
                $sums = Read-Checksums -SumsPath $localSumsPath
                if (-not $sums.ContainsKey($FileName)) {
                    throw "로컬 $SumsFile 에 '$FileName' 항목이 없습니다."
                }
                Verify-Sha256 -FilePath $localZip -ExpectedHash $sums[$FileName] -Label $FileName
            }
            return $localZip
        }
    }

    if (-not $script:DlCacheDir) {
        $tag = "$PID" + "_" + ([Guid]::NewGuid().ToString('N').Substring(0, 8))
        $script:DlCacheDir = Join-Path $env:TEMP ("teko_dl_" + $tag)
        New-Item -ItemType Directory -Force -Path $script:DlCacheDir | Out-Null
    }

    if (-not $script:RemoteSums) {
        $sumsPath = Join-Path $script:DlCacheDir $SumsFile
        Write-Host "[다운로드] $SumsFile ..." -ForegroundColor Cyan
        Invoke-WebRequest -Uri "$RepoBase/$SumsFile" -OutFile $sumsPath -UseBasicParsing
        $script:RemoteSums = Read-Checksums -SumsPath $sumsPath
    }

    if (-not $script:RemoteSums.ContainsKey($FileName)) {
        throw "원격 $SumsFile 에 '$FileName' 해시가 없습니다."
    }

    $dlZip = Join-Path $script:DlCacheDir $FileName
    Write-Host "[다운로드] $FileName ..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri "$RepoBase/$FileName" -OutFile $dlZip -UseBasicParsing
    Verify-Sha256 -FilePath $dlZip -ExpectedHash $script:RemoteSums[$FileName] -Label $FileName
    return $dlZip
}

function Install-ModsPackage {
    param([string]$TargetRoot)
    $zipPath = Get-VerifiedAsset -FileName $ModsZip
    $modsDir = Join-Path $TargetRoot 'Mods'
    New-Item -ItemType Directory -Force -Path $modsDir | Out-Null
    foreach ($mn in $ModNames) {
        $dst = Join-Path $modsDir $mn
        if (Test-Path -LiteralPath $dst) {
            Remove-Item -LiteralPath $dst -Recurse -Force
        }
    }
    Expand-Archive -LiteralPath $zipPath -DestinationPath $modsDir -Force
    Write-Host "[완료] 4종 한글화 모드 설치 완료 -> $modsDir" -ForegroundColor Green
}

function Install-BepInExPackage {
    param([string]$TargetRoot)
    $zipPath = Get-VerifiedAsset -FileName $BepZip
    Expand-Archive -LiteralPath $zipPath -DestinationPath $TargetRoot -Force
    Write-Host "[완료] BepInEx 동적 폰트 & UX 플러그인 설치 완료 -> $TargetRoot" -ForegroundColor Green
}

function Uninstall-Patch {
    param([string]$TargetRoot)
    $removed = 0
    $modsDir = Join-Path $TargetRoot 'Mods'
    foreach ($mn in $ModNames) {
        $dst = Join-Path $modsDir $mn
        if (Test-Path -LiteralPath $dst) {
            Remove-Item -LiteralPath $dst -Recurse -Force
            Write-Host "  제거: $dst"
            $removed++
        }
    }

    $bepDir = Join-Path $TargetRoot 'BepInEx'
    $hadBep = Test-Path -LiteralPath $bepDir
    $bepItems = @('winhttp.dll', 'doorstop_config.ini', '.doorstop_version', 'BepInEx')
    if ($hadBep) {
        $bepItems += 'changelog.txt'
    }
    foreach ($item in $bepItems) {
        $p = Join-Path $TargetRoot $item
        if (Test-Path -LiteralPath $p) {
            Remove-Item -LiteralPath $p -Recurse -Force
            Write-Host "  제거: $p"
            $removed++
        }
    }

    if ($removed -eq 0) {
        Write-Host "[안내] 제거할 한글화 모드나 BepInEx 파일이 없습니다." -ForegroundColor Yellow
    } else {
        Write-Host "[완료] 패치 제거 및 원본 상태 복구 완료 (원본 Data/ 폴더 무수정)" -ForegroundColor Green
    }
}

$exitCode = 0
try {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host " The Executive 한국어 개선 패치 설치 도우미 v1.0" -ForegroundColor White
    Write-Host " GitHub: $RepoUrl" -ForegroundColor Gray
    Write-Host "============================================================" -ForegroundColor Cyan

    $selectedMode = $Mode
    if ([string]::IsNullOrWhiteSpace($selectedMode)) {
        Write-Host ""
        Write-Host "설치할 작업을 선택하세요:"
        Write-Host "  [1] 4종 한글화 모드 설치 (창작마당 호환 / 바닐라 안전, 추천)"
        Write-Host "  [2] 4종 모드 + BepInEx 동적 폰트 & UX 애드온 전체 설치"
        Write-Host "  [3] BepInEx 동적 폰트 & UX 애드온만 추가 설치 (창작마당 구독자용)"
        Write-Host "  [4] 패치 완전 제거 / 원본 상태 복구 (4종 모드 & BepInEx 제거)"
        Write-Host "  [0] 종료"
        Write-Host ""
        $choice = (Read-Host "번호 입력 (0-4)").Trim()
        switch ($choice) {
            '1' { $selectedMode = 'Mods' }
            '2' { $selectedMode = 'All' }
            '3' { $selectedMode = 'BepInEx' }
            '4' { $selectedMode = 'Uninstall' }
            '0' { Write-Host "종료합니다."; return }
            default { throw "잘못된 선택입니다: '$choice'" }
        }
    }

    $allowPrompt = [string]::IsNullOrWhiteSpace($Mode) -and (-not $NoPause)
    $resolvedRoot = Resolve-GameRoot -Explicit $GameRoot -AllowPrompt $allowPrompt
    Write-Host "[게임 폴더] $resolvedRoot" -ForegroundColor Gray

    switch ($selectedMode) {
        'Mods' {
            Install-ModsPackage -TargetRoot $resolvedRoot
            Write-Host "`n게임 실행 후 [모드 (Mods)] 메뉴에서 4개 모듈 활성화 여부를 확인하세요." -ForegroundColor Gray
        }
        'All' {
            Install-ModsPackage -TargetRoot $resolvedRoot
            Install-BepInExPackage -TargetRoot $resolvedRoot
            Write-Host "`n게임 실행 후 [모드 (Mods)] 메뉴에서 4개 모듈 활성화 여부를 확인하세요." -ForegroundColor Gray
        }
        'BepInEx' {
            Install-BepInExPackage -TargetRoot $resolvedRoot
        }
        'Uninstall' {
            Uninstall-Patch -TargetRoot $resolvedRoot
        }
    }
} catch {
    $exitCode = 1
    Write-Host ""
    Write-Host "[오류] $($_.Exception.Message)" -ForegroundColor Red
} finally {
    if ($script:DlCacheDir -and (Test-Path -LiteralPath $script:DlCacheDir)) {
        Remove-Item -LiteralPath $script:DlCacheDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (-not $NoPause) {
        Write-Host ""
        Read-Host "계속하려면 Enter 키를 누르세요" | Out-Null
    }
}

exit $exitCode
