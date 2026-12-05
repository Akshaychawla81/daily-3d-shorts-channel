"""YouTube Shorts uploader using official YouTube Data API v3.
Defaults to separate OAuth files (channel2_client_secret.json / channel2_token.json)
so this new channel stays completely isolated from PopZap Science."""

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]
IST = timezone(timedelta(hours=5, minutes=30))
ROOT_DIR = Path(__file__).resolve().parent
LOCAL_AUTH_DIR = Path.home() / "faceless-shorts"


def resolve_auth_file(arg_val: str | None, env_name: str, primary_name: str, fallback_name: str) -> Path:
    if arg_val:
        return Path(arg_val)
    if os.environ.get(env_name):
        return Path(os.environ[env_name])
    for cand in [
        ROOT_DIR / primary_name,
        LOCAL_AUTH_DIR / primary_name,
        ROOT_DIR / fallback_name,
        LOCAL_AUTH_DIR / fallback_name,
    ]:
        if cand.exists():
            return cand
    return LOCAL_AUTH_DIR / primary_name


def get_authenticated_service(secrets_file: Path, token_file: Path):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_info(json.loads(token_file.read_text(encoding="utf-8-sig")), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing YouTube credentials...", flush=True)
            creds.refresh(Request())
            token_file.write_text(creds.to_json(), encoding="utf-8")
        else:
            if not secrets_file.exists():
                raise SystemExit(f"Missing OAuth client secrets file: {secrets_file}")
            if os.environ.get("CI"):
                raise SystemExit("YT_TOKEN_JSON missing/expired in CI. Re-authorize locally and update the GitHub secret.")
            flow = InstalledAppFlow.from_client_config(json.loads(secrets_file.read_text(encoding="utf-8-sig")), scopes=SCOPES)
            creds = flow.run_local_server(port=8080, prompt="consent", access_type="offline")
            token_file.parent.mkdir(parents=True, exist_ok=True)
            token_file.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def resolve_publish_at(spec: str, now_utc: datetime | None = None) -> str:
    raw = (spec or "").strip()
    if not raw:
        return ""
    now = now_utc or datetime.now(timezone.utc)
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", raw)
    if m:
        hh, mm = int(m.group(1)), int(m.group(2))
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now + timedelta(minutes=10):
            target += timedelta(days=1)
        return target.strftime("%Y-%m-%dT%H:%M:%SZ")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    target = parsed.astimezone(timezone.utc)
    if target <= now + timedelta(minutes=2):
        raise ValueError(f"Explicit publishAt must be in the future: {raw}")
    return target.strftime("%Y-%m-%dT%H:%M:%SZ")


def upload_video(youtube, video_path: Path, title: str, description: str, tags: list[str], category_id: str, privacy_status: str, made_for_kids: bool, publish_at: str):
    from googleapiclient.http import MediaFileUpload

    effective_privacy = "private" if publish_at else privacy_status
    body = {
        "snippet": {"title": title[:100], "description": description, "tags": tags, "categoryId": str(category_id), "defaultLanguage": "en"},
        "status": {"privacyStatus": effective_privacy, "selfDeclaredMadeForKids": made_for_kids, "embeddable": True},
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
    media = MediaFileUpload(str(video_path), chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = youtube.videos().insert(part=",".join(body.keys()), body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp.get("id", "")
    print(f"Uploaded! https://youtube.com/shorts/{vid}", flush=True)
    return vid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", help="Project/queue directory or MP4 file")
    ap.add_argument("--auth-only", action="store_true", help="Authorize channel2_token.json and print channel info")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="public")
    ap.add_argument("--category", default="27")
    ap.add_argument("--secrets", default=None)
    ap.add_argument("--token", default=None)
    ap.add_argument("--made-for-kids", choices=["true", "false"], default=os.environ.get("YT_MADE_FOR_KIDS", "false").lower())
    ap.add_argument("--publish-at-utc", default=os.environ.get("YT_PUBLISH_AT_UTC", ""))
    args = ap.parse_args()

    secrets_file = resolve_auth_file(args.secrets, "YT_CLIENT_SECRET_PATH", "channel2_client_secret.json", "client_secret.json")
    token_file = resolve_auth_file(args.token, "YT_TOKEN_PATH", "channel2_token.json", "channel2_token.json")
    youtube = get_authenticated_service(secrets_file, token_file)

    res = youtube.channels().list(part="snippet", mine=True).execute()
    items = res.get("items", [])
    ch_id = items[0]["id"] if items else ""
    ch_title = items[0]["snippet"]["title"] if items else ""
    print(f"Authenticated YouTube channel: {ch_title} ({ch_id}) | token saved at: {token_file}", flush=True)
    if args.auth_only:
        return
    if not args.target:
        raise SystemExit("Provide target path or --auth-only")

    target_path = Path(args.target).resolve()
    if target_path.is_dir():
        mp4s = sorted((target_path / "renders").glob("*.mp4"))
        if not mp4s:
            raise SystemExit(f"No MP4 found in {target_path / 'renders'}")
        video_path = mp4s[0]
        meta_p = target_path / "script.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8-sig")) if meta_p.exists() else {}
        title = meta.get("yt_title") or f"{target_path.name} #Shorts"
        desc = meta.get("yt_description") or f"{title}\n\n#Shorts"
        tags = meta.get("yt_tags") or ["Shorts", "Engineering", "ScienceFacts"]
    else:
        video_path = target_path
        title = f"{video_path.stem} #Shorts"
        desc = f"{title}\n\n#Shorts"
        tags = ["Shorts"]

    publish_at = resolve_publish_at(args.publish_at_utc)
    vid = upload_video(youtube, video_path, title, desc, tags, args.category, args.privacy, args.made_for_kids == "true", publish_at)

    csv_p = ROOT_DIR / "upload_history.csv"
    is_new = not csv_p.exists()
    with csv_p.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if is_new:
            w.writerow(["timestamp_ist", "channel_id", "channel_title", "video_id", "shorts_url", "title", "status"])
        w.writerow([datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), ch_id, ch_title, vid, f"https://youtube.com/shorts/{vid}", title, "uploaded"])


if __name__ == "__main__":
    main()
