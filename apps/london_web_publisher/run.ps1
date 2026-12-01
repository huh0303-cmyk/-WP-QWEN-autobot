param([string]$InstallRoot = '', [string]$DataRoot = '', [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
if (-not $InstallRoot) { $InstallRoot = Join-Path $env:LOCALAPPDATA 'LondonPublisher' }
if (-not $DataRoot) { $DataRoot = Join-Path $env:LOCALAPPDATA 'LondonPublisherData' }
$installPath = [IO.Path]::GetFullPath($InstallRoot)
$dataPath = [IO.Path]::GetFullPath($DataRoot)
$origin = 'http://127.0.0.1:8847'
try {
    $health = $null
    try { $health = Invoke-RestMethod -Uri "$origin/health" -TimeoutSec 2 } catch {}
    if ($health -and $health.application -ne 'london-local-publisher') {
        throw '8847 포트를 다른 프로그램이 사용하고 있습니다.'
    }
    if (-not $health) {
        $python = Join-Path $installPath '.venv\Scripts\pythonw.exe'
        $entry = Join-Path $installPath 'app.py'
        if (-not (Test-Path -LiteralPath $python) -or -not (Test-Path -LiteralPath $entry)) {
            throw '먼저 INSTALL.bat을 실행해 설치해 주세요.'
        }
        $previousDataPath = $env:LONDON_PUBLISHER_DATA
        try {
            $env:LONDON_PUBLISHER_DATA = $dataPath
            Start-Process -FilePath $python -ArgumentList @(('"' + $entry + '"')) -WorkingDirectory $installPath -WindowStyle Hidden | Out-Null
        } finally { $env:LONDON_PUBLISHER_DATA = $previousDataPath }
        for ($attempt=0; $attempt -lt 30; $attempt++) {
            Start-Sleep -Milliseconds 500
            try { $health = Invoke-RestMethod -Uri "$origin/health" -TimeoutSec 2 } catch {}
            if ($health -and $health.application -eq 'london-local-publisher') { break }
        }
    }
    if (-not $health -or $health.application -ne 'london-local-publisher') {
        throw '발행기를 시작하지 못했습니다. INSTALL.bat으로 복구 설치해 주세요.'
    }
    $runtime = Get-Content -LiteralPath (Join-Path $dataPath 'runtime.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $launchUrl = [Uri]$runtime.url
    if ($runtime.application -ne 'london-local-publisher' -or $launchUrl.Scheme -ne 'http' -or $launchUrl.Host -ne '127.0.0.1' -or $launchUrl.Port -ne 8847) {
        throw '실행 정보를 확인할 수 없습니다.'
    }
    if (-not $NoBrowser) { Start-Process -FilePath $launchUrl.AbsoluteUri | Out-Null }
    Write-Host '런던 웹 발행기를 실행했습니다.'
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
