param([string]$InstallRoot = '', [string]$DataRoot = '', [switch]$NoLaunch, [switch]$NoShortcut)
$ErrorActionPreference = 'Stop'
try {
    $sourceRoot = [IO.Path]::GetFullPath($PSScriptRoot)
    if (-not $InstallRoot) { $InstallRoot = Join-Path $env:LOCALAPPDATA 'LondonPublisher' }
    $installPath = [IO.Path]::GetFullPath($InstallRoot)
    if (-not $DataRoot) { $DataRoot = Join-Path $env:LOCALAPPDATA 'LondonPublisherData' }
    $dataPath = [IO.Path]::GetFullPath($DataRoot)
    if ($installPath -eq [IO.Path]::GetPathRoot($installPath)) { throw '설치 위치가 올바르지 않습니다.' }
    Write-Host '[1/4] Python 확인 중...'
    $python = $null
    foreach ($candidate in @('py.exe','python.exe')) {
        $command = Get-Command $candidate -ErrorAction SilentlyContinue
        if (-not $command) { continue }
        $candidateArgs = @()
        if ($candidate -eq 'py.exe') { $candidateArgs += '-3' }
        $pythonPath = & $command.Source @candidateArgs -c "import sys; print(sys.executable if sys.version_info >= (3,11) else '')" 2>$null
        if ($LASTEXITCODE -eq 0 -and $pythonPath -and (Test-Path -LiteralPath ([string]$pythonPath))) { $python = [string]$pythonPath; break }
    }
    if (-not $python) {
        $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
        if (-not $winget) { throw 'Python 3.11 이상을 먼저 설치해 주세요: https://www.python.org/downloads/windows/' }
        Write-Host 'Python 3.12 사용자 설치를 진행합니다.'
        & $winget.Source install --id Python.Python.3.12 --exact --scope user --silent --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -ne 0) { throw 'Python 자동 설치를 완료하지 못했습니다.' }
        $python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
        if (-not (Test-Path -LiteralPath $python)) { throw 'Python 설치 후 INSTALL.bat을 다시 실행해 주세요.' }
    }
    $health = $null
    try { $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8847/health' -TimeoutSec 2 } catch {}
    if ($health -and $health.application -eq 'london-local-publisher') {
        if ($health.busy) { throw '글을 작성 중입니다. 작업이 끝난 뒤 업데이트해 주세요.' }
        $runtimePath = Join-Path $dataPath 'runtime.json'
        if (Test-Path -LiteralPath $runtimePath) {
            $runtime = Get-Content -LiteralPath $runtimePath -Raw -Encoding UTF8 | ConvertFrom-Json
            $processInfo = Get-CimInstance Win32_Process -Filter ("ProcessId=" + [int]$runtime.pid) -ErrorAction SilentlyContinue
            $expectedPython = Join-Path $installPath '.venv\Scripts\pythonw.exe'
            $expectedEntry = Join-Path $installPath 'app.py'
            $basePythonw = ''
            $venvConsole = Join-Path $installPath '.venv\Scripts\python.exe'
            if (Test-Path -LiteralPath $venvConsole) {
                $basePrefix = & $venvConsole -c "import sys; print(sys.base_prefix)"
                if ($LASTEXITCODE -eq 0 -and $basePrefix) { $basePythonw = Join-Path ([string]$basePrefix) 'pythonw.exe' }
            }
            $ownedPython = $processInfo -and ($processInfo.ExecutablePath -eq $expectedPython -or ($basePythonw -and $processInfo.ExecutablePath -eq $basePythonw))
            if ($ownedPython -and $processInfo.CommandLine -and $processInfo.CommandLine.IndexOf($expectedEntry,[StringComparison]::OrdinalIgnoreCase) -ge 0) {
                Stop-Process -Id ([int]$runtime.pid)
                Start-Sleep -Milliseconds 600
            } else { throw '기존 실행 경로를 확인할 수 없습니다. 기존 발행기를 종료한 뒤 다시 설치해 주세요.' }
        }
    }
    Write-Host '[2/4] 프로그램 설치 중...'
    New-Item -ItemType Directory -Force -Path $installPath,$dataPath | Out-Null
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    & icacls.exe $dataPath /inheritance:r /grant:r "*${sid}:(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw '접속정보 폴더의 접근 권한을 설정하지 못했습니다.' }
    $files = @('app.py','vault.py','browser_ai.py','publishing.py','requirements.txt','run.ps1','setup.ps1','RUN.bat','INSTALL.bat','README_KO.md','site_choices.json','native_host.py','extension_id.txt')
    if ($sourceRoot -ne $installPath) {
        foreach ($name in $files) {
            $sourceFile = Join-Path $sourceRoot $name
            if (Test-Path -LiteralPath $sourceFile) { Copy-Item -LiteralPath $sourceFile -Destination (Join-Path $installPath $name) -Force }
        }
        $staticPath = Join-Path $installPath 'static'
        New-Item -ItemType Directory -Force -Path $staticPath | Out-Null
        foreach ($file in Get-ChildItem -LiteralPath (Join-Path $sourceRoot 'static') -File) {
            Copy-Item -LiteralPath $file.FullName -Destination (Join-Path $staticPath $file.Name) -Force
        }
    }
    # Register only this extension, for the current Windows user.
    $extensionId = (Get-Content -LiteralPath (Join-Path $installPath 'extension_id.txt') -Raw).Trim()
    if ($extensionId -notmatch '^[a-p]{32}$') { throw 'Invalid extension identity.' }
    $hostCmd = Join-Path $installPath 'native-host.cmd'
    $hostPython = Join-Path $installPath '.venv\Scripts\python.exe'
    $hostScript = Join-Path $installPath 'native_host.py'
    [IO.File]::WriteAllText($hostCmd, ('@echo off' + "`r`n" + '"' + $hostPython + '" "' + $hostScript + '"' + "`r`n"), [Text.Encoding]::Default)
    $hostManifest = Join-Path $installPath 'native-host.json'
    $hostJson = @{name='org.korea365.london_publisher';description='London local publisher launcher';path=$hostCmd;type='stdio';allowed_origins=@("chrome-extension://$extensionId/")} | ConvertTo-Json -Depth 3
    [IO.File]::WriteAllText($hostManifest, $hostJson, (New-Object Text.UTF8Encoding($false)))
    $registryPath = 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\org.korea365.london_publisher'
    New-Item -Path $registryPath -Force | Out-Null
    Set-Item -Path $registryPath -Value $hostManifest
    Write-Host '[3/4] 필요한 구성요소 설치 중 (처음에는 시간이 걸릴 수 있습니다)...'
    $venvPython = Join-Path $installPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $venvPython)) {
        & $python -m venv (Join-Path $installPath '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'Python 실행 환경을 만들지 못했습니다.' }
    }
    & $venvPython -m pip --disable-pip-version-check --no-input install -r (Join-Path $installPath 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw '구성요소 다운로드에 실패했습니다. 인터넷 연결 후 INSTALL.bat을 다시 실행해 주세요.' }
    Write-Host '[4/4] 실행 아이콘 만들기...'
    if (-not $NoShortcut) {
        $desktop = [Environment]::GetFolderPath('Desktop')
        $shell = New-Object -ComObject WScript.Shell
        $shortcut = $shell.CreateShortcut((Join-Path $desktop '런던 웹 발행기.lnk'))
        $shortcut.TargetPath = (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe')
        $shortcut.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + (Join-Path $installPath 'run.ps1') + '"'
        $shortcut.WorkingDirectory = $installPath
        $shortcut.WindowStyle = 7
        $shortcut.Description = '사이트를 선택하고 글과 이미지를 만드는 런던 웹 발행기'
        $shortcut.Save()
    }
    Write-Host '설치 완료. 다음부터 바탕화면의 런던 웹 발행기를 누르면 됩니다.' -ForegroundColor Green
    if (-not $NoLaunch) { & (Join-Path $installPath 'run.ps1') -InstallRoot $installPath -DataRoot $dataPath }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
