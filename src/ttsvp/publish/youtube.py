"""YouTube publishing plugin (optional).

OAuth desktop flow, resumable video upload, and optional playlist add via the
YouTube Data API v3. A lower-level SRT caption upload helper is available on
the publisher class, but the CLI currently exposes video upload and playlist
add only.

Credentials are file paths supplied by the caller (never committed):
- client_secrets: OAuth client (Desktop app) JSON from Google Cloud Console
- token: cached OAuth token (created on first run)

Both default to environment variables so nothing is hardcoded:
- TTSVP_YT_CLIENT_SECRETS, TTSVP_YT_TOKEN

All google-api imports are deferred to call time; install with the `youtube`
extra (`pip install -e ".[youtube]"`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
CATEGORY_EDUCATION = "27"


@dataclass
class UploadResult:
    video_id: str
    url: str


def _resolve(path: str | Path | None, env_var: str) -> Path:
    p = path or os.environ.get(env_var)
    if not p:
        raise RuntimeError(
            f"Missing credentials: pass it explicitly or set {env_var}."
        )
    return Path(p)


class YouTubePublisher:
    def __init__(
        self,
        client_secrets: str | Path | None = None,
        token: str | Path | None = None,
    ):
        self.client_secrets = _resolve(client_secrets, "TTSVP_YT_CLIENT_SECRETS")
        self.token = _resolve(token, "TTSVP_YT_TOKEN")
        self._service = None

    # ── auth ────────────────────────────────────────────────
    def _authenticate(self):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build

        creds = None
        if self.token.exists():
            creds = Credentials.from_authorized_user_file(str(self.token), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.client_secrets.exists():
                    raise RuntimeError(f"client_secrets not found: {self.client_secrets}")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.client_secrets), SCOPES
                )
                creds = flow.run_local_server(port=8080)
            self.token.write_text(creds.to_json(), encoding="utf-8")

        return build("youtube", "v3", credentials=creds)

    @property
    def service(self):
        if self._service is None:
            self._service = self._authenticate()
        return self._service

    # ── operations ──────────────────────────────────────────
    def upload(
        self,
        video_file: str | Path,
        *,
        title: str,
        description: str = "",
        tags: list[str] | None = None,
        privacy: str = "unlisted",
        category_id: str = CATEGORY_EDUCATION,
        made_for_kids: bool = False,
    ) -> UploadResult:
        from googleapiclient.http import MediaFileUpload

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags or [],
                "categoryId": category_id,
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": made_for_kids,
                "madeForKids": made_for_kids,
            },
        }
        media = MediaFileUpload(str(video_file), chunksize=1024 * 1024, resumable=True)
        request = self.service.videos().insert(
            part=",".join(body.keys()), body=body, media_body=media
        )
        response = None
        while response is None:
            _, response = request.next_chunk()
        video_id = response["id"]
        return UploadResult(video_id=video_id, url=f"https://www.youtube.com/watch?v={video_id}")

    def upload_caption(
        self, video_id: str, srt_file: str | Path, *, language: str = "en", name: str = ""
    ) -> str:
        from googleapiclient.http import MediaFileUpload

        request = self.service.captions().insert(
            part="snippet",
            body={"snippet": {"videoId": video_id, "language": language, "name": name}},
            media_body=MediaFileUpload(str(srt_file)),
        )
        return request.execute()["id"]

    def add_to_playlist(self, video_id: str, playlist_id: str) -> str:
        request = self.service.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        )
        return request.execute()["id"]
