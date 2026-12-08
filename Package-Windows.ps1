[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^\d+\.\d+\.\d+([.-][a-zA-Z0-9.]+)?$')]
    [string] $Version
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$dist = Join-Path $root 'dist'
$archiveName = "Spektrafilm-Darkroom-for-Capture-One-v$Version-windows-x64.zip"
$archive = Join-Path $dist $archiveName
$stage = Join-Path $dist ('stage-' + [Guid]::NewGuid().ToString('N'))
$package = Join-Path $stage 'Spektrafilm Darkroom for Capture One'
$files = @(
    'Install Spektrafilm Darkroom for Capture One.cmd', 'Install-Spektrafilm.ps1',
    'Start Spektrafilm Darkroom for Capture One.cmd', 'Start-Spektrafilm.ps1',
    'Setup LUT Export.cmd', 'Setup-LutExport.ps1', 'lut_worker.py', 'requirements-lut.txt',
    'README.md', 'LICENSE', 'THIRD-PARTY.md', 'UPSTREAM-CHANGES.md', 'stocks.json',
    'assets\Spektrafilm.ico', 'assets\Spektrafilm.png', 'panel\NativePanel.dll',
    'profiles\preview\Linear Rec.2020.icc', 'profiles\preview\ProPhoto RGB.icc',
    'renderer\SpektraStillRenderer.exe', 'renderer\SpektraHanatos2025Spectra.f32',
    'renderer\SpektraOutputGamutCompression.f32', 'renderer\SpektraOutputGamutCam16.f32',
    'renderer\SpektraReflectanceArctic2026Beta04.f32', 'renderer\SpektraReflectanceAthanor2026Beta21.f32',
    'renderer\SpektraReflectanceMallett2019.f32', 'upstream-ofx\LICENSE.txt',
    'upstream-ofx\Legal\THIRD_PARTY_NOTICES.txt', 'upstream-ofx\Legal\SPEKTRAFILM_OFX_LICENSE.txt',
    'upstream-ofx\Legal\SPEKTRAFILM_OFX_LUT_LICENSE.txt'
)
# Panels built for other Capture One builds (panel\<build>\NativePanel.dll, see Start-Spektrafilm.ps1) when present.
$panelRoot = Join-Path $root 'panel'
$files += Get-ChildItem -LiteralPath $panelRoot -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '^\d+\.\d+\.\d+\.\d+$' -and (Test-Path -LiteralPath (Join-Path $_.FullName 'NativePanel.dll') -PathType Leaf) } |
    ForEach-Object { "panel\$($_.Name)\NativePanel.dll" }
$shaders = 'Copy', 'CurveDevelop', 'Diffusion', 'Dir', 'FilmExposure', 'FormatConvert', 'Grain', 'Halation', 'PrintScan', 'ScannerPost'
$files += $shaders | ForEach-Object { "renderer\shaders\Spektra$_.comp.spv" }
$files += Get-ChildItem -LiteralPath (Join-Path $root 'profiles\export') -File |
    Where-Object { $_.Extension -in '.icc', '.json', '.md' } | ForEach-Object { "profiles\export\$($_.Name)" }
$files += 'upstream-spektrafilm\LICENSE', 'upstream-spektrafilm\SPEKTRAFILM_LICENSE.txt',
    'upstream-spektrafilm\CITATION.cff', 'upstream-spektrafilm\README.md'
$pythonSource = Join-Path $root 'upstream-spektrafilm\src\spektrafilm'
$pythonFiles = Get-ChildItem -LiteralPath $pythonSource -Recurse -File |
    Where-Object { $_.Extension -in '.py', '.json', '.npy', '.csv', '.lut', '.txt', '.md' -and $_.FullName -notmatch '[\\/]__pycache__[\\/]' }
$files += $pythonFiles | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
# The English user manual (offline HTML) is packaged as manual\.
$manualSource = Join-Path $root 'docs\manual-en'
$manualFiles = Get-ChildItem -LiteralPath $manualSource -Recurse -File |
    Where-Object { $_.Extension -in '.html', '.css', '.js', '.webp' }
$files += $manualFiles | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
# The Polish user manual is packaged as manual\pl\. It shows the English edition's images (../manual-en/img/ in the
# repository), so only its pages, style and scripts are taken; docs\manual\img holds private renders and never ships.
$polishManualSource = Join-Path $root 'docs\manual'
$polishManualFiles = Get-ChildItem -LiteralPath $polishManualSource -Recurse -File |
    Where-Object { $_.Extension -in '.html', '.css', '.js' -and $_.FullName -notmatch '[\\/]img[\\/]' }
$files += $polishManualFiles | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
# Licences and source of the community stocks (CC BY-SA 4.0), packaged as licenses\community\.
$files += 'FOTUFILM_LICENSE.txt', 'SPEKTRAFILM_LICENSE.txt', 'SOURCE.md' |
    ForEach-Object { "upstream-ofx\Resources\data-community\$_" } |
    Where-Object { Test-Path -LiteralPath (Join-Path $root $_) -PathType Leaf }
# Film model 5 data of the reference's experimental branch and its reflectance tables (Arctic 2026, Athanor 2026;
# CC BY-SA 4.0): source, licences and credits, packaged as licenses\model5\.
$files += 'SOURCE.md', 'SPEKTRAFILM_LICENSE.txt', 'luts\ATHANOR_LICENSE-DATA.md', 'luts\ATHANOR_CREDITS.md' |
    ForEach-Object { "upstream-ofx\Resources\data-model5\$_" }
# Camera (taking) colour filters: source, spektrafilm's licence of its Hoya B&W curves (GPL-3.0), and the licence notice
# and metadata of photobiologyFilters (Pedro J. Aphalo, GPL >= 2), packaged as licenses\filters\.
$files += 'SOURCE.md', 'spektrafilm\LICENSE', 'photobiologyFilters\LICENSE-NOTICE.md', 'photobiologyFilters\DESCRIPTION' |
    ForEach-Object { "upstream-ofx\Resources\data-filters\$_" }

try {
    foreach ($relative in $files) {
        $source = Get-Item -LiteralPath (Join-Path $root $relative)
        if ($source.PSIsContainer -or ($source.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Expected an ordinary file at $relative"
        }
        $destination = Join-Path $package ((((($relative -replace '^docs\\manual-en\\', 'manual\') -replace
            '^docs\\manual\\', 'manual\pl\') -replace '^upstream-ofx\\Resources\\data-community\\', 'licenses\community\') -replace
            '^upstream-ofx\\Resources\\data-model5\\(luts\\)?', 'licenses\model5\') -replace
            '^upstream-ofx\\Resources\\data-filters\\', 'licenses\filters\')
        [void] [IO.Directory]::CreateDirectory((Split-Path -Parent $destination))
        if ($relative -match '^docs\\manual(-en)?\\[^\\]+\.html$') {
            # In the repository the editions are siblings (docs\manual-en, docs\manual) and link to each other that way;
            # in the package the English edition is manual\ and the Polish one manual\pl\, so those links are rewritten.
            $html = [IO.File]::ReadAllText($source.FullName, [Text.Encoding]::UTF8)
            $html = if ($Matches[1]) { $html.Replace('href="../manual/', 'href="pl/') } else { $html.Replace('="../manual-en/', '="../') }
            [IO.File]::WriteAllText($destination, $html, (New-Object Text.UTF8Encoding $false))
        } else {
            [IO.File]::Copy($source.FullName, $destination)
        }
    }
    $sourceUrl = "https://github.com/tkawecki/spektrafilm-darkroom-capture-one/tree/v$Version"
    @(
        "Spektrafilm Darkroom for Capture One v$Version"
        "Corresponding source and build instructions"
        $sourceUrl
    ) | Set-Content -LiteralPath (Join-Path $package 'SOURCE.txt') -Encoding ascii
    $temporaryArchive = Join-Path $stage $archiveName
    Compress-Archive -LiteralPath $package -DestinationPath $temporaryArchive -CompressionLevel Optimal
    Move-Item -LiteralPath $temporaryArchive -Destination $archive -Force
    $hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $archiveName" | Set-Content -LiteralPath "$archive.sha256" -Encoding ascii
    Write-Output $archive
} finally {
    if (Test-Path -LiteralPath $stage -PathType Container) {
        $stageItem = Get-Item -LiteralPath $stage
        $distItem = Get-Item -LiteralPath $dist
        if ($stageItem.Parent.FullName -eq $distItem.FullName -and
            $stageItem.Name -match '^stage-[a-f0-9]{32}$' -and
            !(($stageItem.Attributes -bor $distItem.Attributes) -band [IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $stageItem.FullName -Recurse -Force
        }
    }
}
