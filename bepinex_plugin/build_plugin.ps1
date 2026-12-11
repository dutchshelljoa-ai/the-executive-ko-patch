param(
    [string]$GameRoot = ''
)

$ErrorActionPreference = 'Stop'

function Resolve-GameRoot {
    param([string]$Explicit)

    $candidates = New-Object System.Collections.Generic.List[string]
    if (-not [string]::IsNullOrWhiteSpace($Explicit)) {
        $candidates.Add($Explicit)
    }
    if (-not [string]::IsNullOrWhiteSpace($env:THE_EXECUTIVE_DIR)) {
        $candidates.Add($env:THE_EXECUTIVE_DIR)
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
        $managedDir = Join-Path $c 'The Executive_Data\Managed'
        if (Test-Path -LiteralPath (Join-Path $managedDir 'Assembly-CSharp.dll')) {
            return $c
        }
    }

    throw "Could not find The Executive installation (The Executive_Data\Managed\Assembly-CSharp.dll). Pass -GameRoot '<path>' or set `$env:THE_EXECUTIVE_DIR."
}

$resolvedGameRoot = Resolve-GameRoot -Explicit $GameRoot
Write-Output "Detected game root: $resolvedGameRoot"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$csc = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$managed = Join-Path $resolvedGameRoot 'The Executive_Data\Managed'
$bepCore = Join-Path $root 'deps\BepInEx\core'
$outDir = Join-Path $root 'out'
$outDll = Join-Path $outDir 'TheExecutive_KO_DynamicFont.dll'
$src = Join-Path $root 'Plugin.cs'

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$refs = @(
    "$managed\mscorlib.dll",
    "$managed\netstandard.dll",
    "$managed\System.dll",
    "$managed\System.Core.dll",
    "$managed\UnityEngine.dll",
    "$managed\UnityEngine.CoreModule.dll",
    "$managed\UnityEngine.TextRenderingModule.dll",
    "$managed\UnityEngine.TextCoreFontEngineModule.dll",
    "$managed\Unity.TextMeshPro.dll",
    "$managed\Assembly-CSharp.dll",
    "$bepCore\BepInEx.dll",
    "$bepCore\0Harmony.dll"
)

$args = @(
    '/target:library',
    '/nostdlib+',
    '/noconfig',
    '/optimize+',
    '/utf8output',
    "/out:$outDll"
)
foreach ($r in $refs) {
    if (-not (Test-Path -LiteralPath $r)) {
        throw "Missing reference DLL: $r"
    }
    $args += "/reference:$r"
}
$args += $src

Write-Output "Compiling $src -> $outDll"
& $csc @args
if ($LASTEXITCODE -ne 0) {
    throw "csc.exe failed with exit code $LASTEXITCODE"
}

Write-Output "`nVerifying compiled assembly via Reflection..."
foreach ($r in $refs) {
    [System.Reflection.Assembly]::LoadFrom($r) | Out-Null
}
$built = [System.Reflection.Assembly]::LoadFrom($outDll)
$types = $built.GetTypes()
foreach ($t in $types) {
    Write-Output "  TYPE: $($t.FullName)"
}

# Verify Harmony target methods actually resolve against game Assembly-CSharp.dll
$ac = [System.Reflection.Assembly]::LoadFrom("$managed\Assembly-CSharp.dll")
$locDbGet = $ac.GetType('HollywoodInc.Data.LocDB').GetMethod('Get', [Type[]]@([string], [string], [bool]))
$locSvcGetDate = $ac.GetType('HollywoodInc.Data.LocSvc').GetMethod('GetDate', [Type[]]@($ac.GetType('HollywoodInc.Date'), $ac.GetType('DateFormats')))
$locSvcInject = $ac.GetType('HollywoodInc.Data.LocSvc').GetMethod('InjectData', [System.Reflection.BindingFlags]'Public,NonPublic,Instance', $null, [Type[]]@([string], [object], [object], [object], [object], [object], [object]), $null)

if (-not $locDbGet -or -not $locSvcGetDate -or -not $locSvcInject) {
    throw "Failed to resolve one or more Harmony target methods!"
}
Write-Output "Harmony target methods resolved OK:"
Write-Output "  - $locDbGet"
Write-Output "  - $locSvcGetDate"
Write-Output "  - $locSvcInject"
Write-Output "BUILD_PLUGIN_OK"
