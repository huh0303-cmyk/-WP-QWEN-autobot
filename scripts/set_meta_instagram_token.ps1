<#
  Instagram 토큰을 클립보드에서 읽어 정확한 계정인지 확인한 뒤 GitHub 환경 META-SOCIAL에 저장한다.
  토큰 값은 화면에 출력하지 않는다.
  사용법: Meta 토큰 팝업에서 "복사"를 누른 직후
    powershell -ExecutionPolicy Bypass -File scripts\set_meta_instagram_token.ps1 KOREAN_SOS1
#>
param([Parameter(Mandatory=$true)][ValidateSet('KOREAN_SOS1','ENGLISH_SOS1','JAPANESE_SOS1','CHINESE_SOS1','SEOUL_JISOO1','SEOUL_JOURNAL1')][string]$Account)
$ErrorActionPreference = 'Stop'
$expected = @{ KOREAN_SOS1='korean_sos1'; ENGLISH_SOS1='english_sos1'; JAPANESE_SOS1='japanese_sos1'; CHINESE_SOS1='chinese.sos1'; SEOUL_JISOO1='seoul_jisoo1'; SEOUL_JOURNAL1='seoul_journal1' }[$Account]
$repo = 'huh0303-cmyk/-WP-QWEN-autobot'
$token = (Get-Clipboard -Raw).Trim()
if (-not $token -or $token.Length -lt 50 -or $token -match '\s') { Write-Host "클립보드에 토큰이 없습니다. Meta 팝업에서 '복사'를 다시 누르세요."; exit 2 }
try {
  $me = Invoke-RestMethod -Uri 'https://graph.instagram.com/v25.0/me?fields=user_id,username' -Headers @{ Authorization = "Bearer $token" }
} catch { Write-Host "토큰 확인 실패: Meta가 이 토큰을 거부했습니다. 저장하지 않았습니다."; exit 3 }
if ($me.username -ne $expected) { Write-Host "계정 불일치: 토큰 계정은 @$($me.username), 기대 계정은 @$expected. 저장하지 않았습니다."; exit 4 }
$token | gh secret set "META_INSTAGRAM_${Account}_ACCESS_TOKEN" --env META-SOCIAL -R $repo
if ($LASTEXITCODE -ne 0) { Write-Host "GitHub 시크릿 저장 실패"; exit 5 }
gh variable set "META_INSTAGRAM_${Account}_USER_ID" --env META-SOCIAL -R $repo --body "$($me.user_id)"
if ($LASTEXITCODE -ne 0) { Write-Host "GitHub 변수 저장 실패"; exit 6 }
Set-Clipboard -Value ' '
$token = $null
Write-Host "저장 완료: @$($me.username) (user_id $($me.user_id)). 클립보드는 비웠습니다."
