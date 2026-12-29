param([Parameter(Mandatory=$true)][string]$JobPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$job = Get-Content -LiteralPath $JobPath -Raw -Encoding UTF8 | ConvertFrom-Json
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice = $speaker.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -eq 'ko-KR' } | Select-Object -First 1
if (-not $voice) { throw 'Korean Windows speech voice is unavailable' }
$speaker.SelectVoice($voice.VoiceInfo.Name)
foreach ($line in $job.lines) {
    $wav = Join-Path $job.out_dir ($line.id + '.wav')
    $speaker.SetOutputToWaveFile($wav)
    try { $speaker.Speak([string]$line.text) }
    finally { $speaker.SetOutputToNull() }
}
$speaker.Dispose()
