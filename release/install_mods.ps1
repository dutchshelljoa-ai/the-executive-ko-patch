param(
    [string]$GameRoot = ''
)
$ErrorActionPreference = 'Stop'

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

$resolvedRoot = Resolve-GameRoot -Explicit $GameRoot -AllowPrompt $false
$srcMods = Join-Path (Split-Path -Parent $PSScriptRoot) 'mods'
if (-not (Test-Path -LiteralPath (Join-Path $srcMods 'TheExecutive_KO_Core'))) {
    $srcMods = $PSScriptRoot
}
$dstMods = Join-Path $resolvedRoot 'Mods'
New-Item -ItemType Directory -Force -Path $dstMods | Out-Null
$names = @('TheExecutive_KO_Core','TheExecutive_KO_Shared','TheExecutive_KO_Hollywood','TheExecutive_KO_Chinawood')
foreach ($n in $names) {
    $src = Join-Path $srcMods $n
    if (-not (Test-Path -LiteralPath $src)) {
        throw "Mod folder not found: $src"
    }
    $dst = Join-Path $dstMods $n
    if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
    Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
    Write-Output "Installed mod: $dst"
}
Write-Output 'Done. Enable all 4 modules in the in-game Mods menu if needed.'
