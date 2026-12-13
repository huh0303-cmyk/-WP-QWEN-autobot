"""서울저널 채널에 '비공개'로만 올리고, 실제 비공개 상태를 다시 조회해 확인한다."""
from core import HOME, job_dir, metadata, save

CHANNEL_ID = "UChRUdHZlXSjftAqBtdDNEWA"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
SECRET = HOME / "client_secret.json"
TOKEN = HOME / "youtube_token.json"


def credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.exists() else None
    if creds and creds.valid:
        return creds
    if creds and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not SECRET.exists():
            raise RuntimeError(f"업로드 권한 없음: OAuth 데스크톱 클라이언트 파일을 {SECRET} 에 두고 "
                               "'유튜브 연결.bat'을 한 번 실행하세요")
        creds = InstalledAppFlow.from_client_secrets_file(str(SECRET), SCOPES).run_local_server(port=0)
    HOME.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return creds


def client():
    from googleapiclient.discovery import build

    yt = build("youtube", "v3", credentials=credentials(), cache_discovery=False)
    items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    got = items[0]["id"] if items else "없음"
    if got != CHANNEL_ID:
        TOKEN.unlink(missing_ok=True)  # 다른 채널 토큰은 남기지 않는다
        raise RuntimeError(f"채널이 다릅니다(로그인 {got}, 필요 {CHANNEL_ID}). 서울저널 채널로 다시 연결하세요")
    return yt


def request_body(job):
    title, desc = metadata(job)
    return {"snippet": {"title": title[:100], "description": desc[:4900], "categoryId": "25",
                        "defaultLanguage": "ko"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}


def upload(job, yt=None):
    if not job["status"]["mp4"]:
        raise RuntimeError("자막 MP4가 아직 없습니다")
    if job["status"]["upload"] or job.get("video_id"):
        raise RuntimeError(f"이미 올린 작업입니다: {job.get('video_id')} (중복 업로드 차단)")
    from googleapiclient.http import MediaFileUpload

    yt = yt or client()
    req = yt.videos().insert(part="snippet,status", body=request_body(job),
                             media_body=MediaFileUpload(str(job_dir(job["id"]) / "short.mp4"),
                                                        mimetype="video/mp4", resumable=True))
    response = None
    while response is None:
        _, response = req.next_chunk(num_retries=3)
    job["video_id"] = response["id"]
    job["studio_url"] = f"https://studio.youtube.com/video/{response['id']}/edit"
    save(job)  # 확인이 실패해도 다시 올리지 않도록 먼저 기록
    return confirm(job, yt)


def confirm(job, yt=None):
    yt = yt or client()
    items = yt.videos().list(part="snippet,status", id=job["video_id"]).execute().get("items", [])
    if not items:
        raise RuntimeError("업로드 응답은 받았지만 영상 조회가 안 됩니다. Studio에서 확인하세요")
    status, snippet = items[0]["status"], items[0]["snippet"]
    if status["privacyStatus"] != "private" or snippet["channelId"] != CHANNEL_ID or status.get("publishAt"):
        raise RuntimeError(f"비공개 확인 실패: {status['privacyStatus']} — 지금 Studio에서 확인하세요")
    job["status"]["upload"] = True
    return save(job)


if __name__ == "__main__":
    client()
    print("서울저널 채널 연결 확인 완료")
