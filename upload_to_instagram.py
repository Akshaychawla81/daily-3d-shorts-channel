"""Upload a rendered 9:16 MP4 video as an Instagram Reel via Meta Graph API resumable upload.

Requirements:
  1. Instagram Professional account (Creator or Business) linked to a Facebook Page
     (for graph.facebook.com Facebook Login for Business tokens).
  2. GitHub Secrets / env vars:
     - IG_USER_ID      (numeric Instagram Business/Creator Account ID)
     - IG_ACCESS_TOKEN (User or System User access token with instagram_basic,
                        instagram_content_publish, pages_read_engagement)
"""
import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_API_VERSION = os.environ.get("IG_API_VERSION", "v22.0").strip() or "v22.0"


def resolve_graph_host(token: str) -> str:
    override = os.environ.get("IG_GRAPH_HOST", "").strip()
    if override:
        return override
    # Meta's Instagram-login tokens start with "IG"; Facebook-login tokens start with "EAA".
    return "graph.instagram.com" if token.startswith("IG") else "graph.facebook.com"


def api_request(
    url: str,
    method: str = "GET",
    params: dict | None = None,
    data: bytes | None = None,
    headers: dict | None = None,
    timeout: int = 120,
    retries: int = 3,
) -> dict:
    if params and method == "GET":
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}{urllib.parse.urlencode(params)}"
    req_headers = dict(headers or {})
    body = data
    if body is None and params and method != "GET":
        body = urllib.parse.urlencode(params).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")

    last_err = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            last_err = f"HTTP {e.code} {url.split('?')[0]}: {err_body[:400]}"
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(3 * attempt)
                continue
            raise RuntimeError(last_err) from e
        except (TimeoutError, urllib.error.URLError, OSError) as e:
            last_err = f"{url.split('?')[0]}: {e}"
            if attempt < retries:
                time.sleep(3 * attempt)
                continue
            raise RuntimeError(last_err) from e
    raise RuntimeError(last_err or "Instagram API request failed")


def build_caption(meta: dict, fallback_name: str) -> str:
    title = (meta.get("yt_title") or fallback_name).replace("#Shorts", "").replace("#shorts", "").strip()
    desc = (meta.get("yt_description") or "").strip()
    # Keep description crisp and avoid duplicating YouTube-only tags
    desc_lines = [ln for ln in desc.splitlines() if ln.strip()]
    body = "\n".join(desc_lines[:4]).strip()
    tags = [t.strip().lstrip("#").replace(" ", "") for t in (meta.get("yt_tags") or []) if t.strip()]
    tags = [t for t in tags if t.lower() != "shorts"]
    for extra in ("Reels", "Engineering", "ScienceFacts", "HowItWorks"):
        if extra.lower() not in {x.lower() for x in tags}:
            tags.append(extra)
    hashtag_line = " ".join(f"#{t}" for t in tags[:8])
    parts = [p for p in (title, body if body and body != title else "", hashtag_line) if p]
    return "\n\n".join(parts)[:2150]


def verify_account(host: str, version: str, user_id: str, token: str) -> dict:
    return api_request(
        f"https://{host}/{version}/{user_id}",
        params={"fields": "id,username", "access_token": token},
        timeout=30,
    )


def upload_reel(
    video_path: Path,
    caption: str,
    user_id: str,
    token: str,
    version: str = DEFAULT_API_VERSION,
    share_to_feed: bool = True,
    thumb_offset_ms: int = 1500,
    poll_timeout_s: int = 360,
) -> dict:
    host = resolve_graph_host(token)
    acct = verify_account(host, version, user_id, token)
    username = acct.get("username") or user_id
    print(f"Authenticated Instagram account: @{username} ({user_id}) via {host}", flush=True)

    file_size = video_path.stat().st_size
    if file_size <= 0:
        raise ValueError(f"Empty video file: {video_path}")

    # Step 1: Initialize resumable Reel upload container
    init = api_request(
        f"https://{host}/{version}/{user_id}/media",
        method="POST",
        params={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true" if share_to_feed else "false",
            "thumb_offset": str(max(0, thumb_offset_ms)),
            "access_token": token,
        },
        timeout=60,
    )
    container_id = init.get("id")
    upload_uri = init.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{version}/{container_id}"
    if not container_id:
        raise RuntimeError(f"Missing container id in Meta response: {init}")

    # Step 2: Upload raw MP4 binary to Meta rupload endpoint
    mp4_bytes = video_path.read_bytes()
    rupload_resp = api_request(
        upload_uri,
        method="POST",
        data=mp4_bytes,
        headers={
            "Authorization": f"OAuth {token}",
            "offset": "0",
            "file_size": str(file_size),
            "Content-Type": "application/octet-stream",
        },
        timeout=300,
    )
    if not rupload_resp.get("success", True):
        raise RuntimeError(f"Resumable upload failed: {rupload_resp}")
    print(f"Uploaded Reel bytes ({file_size} B) -> container {container_id}", flush=True)

    # Step 3: Poll container transcoding status until FINISHED
    deadline = time.monotonic() + poll_timeout_s
    last_status = None
    while time.monotonic() < deadline:
        st = api_request(
            f"https://{host}/{version}/{container_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        )
        code = st.get("status_code") or st.get("status")
        if code != last_status:
            print(f"Instagram container {container_id} status: {code}", flush=True)
            last_status = code
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container processing failed: {st}")
        time.sleep(5)
    else:
        raise TimeoutError(f"Timed out waiting for Instagram container {container_id} (last={last_status})")

    # Step 4: Publish the Reel container
    pub = api_request(
        f"https://{host}/{version}/{user_id}/media_publish",
        method="POST",
        params={"creation_id": container_id, "access_token": token},
        timeout=60,
    )
    media_id = pub.get("id", "")
    if not media_id:
        raise RuntimeError(f"Missing media id on publish: {pub}")

    # Step 5: Fetch public permalink
    permalink = f"https://www.instagram.com/{username}/reels/" if username != user_id else "https://www.instagram.com/"
    try:
        info = api_request(
            f"https://{host}/{version}/{media_id}",
            params={"fields": "id,permalink", "access_token": token},
            timeout=30,
            retries=2,
        )
        if info.get("permalink"):
            permalink = info["permalink"]
    except Exception:
        pass

    print(f"Uploaded Reel! {permalink}", flush=True)
    return {
        "username": username,
        "user_id": user_id,
        "container_id": container_id,
        "media_id": media_id,
        "permalink": permalink,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", help="Project directory (with renders/*.mp4) or MP4 file")
    ap.add_argument("--auth-only", action="store_true", help="Verify IG_USER_ID and IG_ACCESS_TOKEN only")
    ap.add_argument("--user-id", default=os.environ.get("IG_USER_ID", ""))
    ap.add_argument("--token", default=os.environ.get("IG_ACCESS_TOKEN", ""))
    ap.add_argument("--caption", default="", help="Optional explicit caption override")
    ap.add_argument("--no-feed", action="store_true", help="Do not share Reel to main profile grid")
    ap.add_argument("--json-out", default="", help="Optional path to write JSON upload result")
    args = ap.parse_args()

    user_id = args.user_id.strip()
    token = args.token.strip()
    if not user_id or not token:
        raise SystemExit("Missing IG_USER_ID or IG_ACCESS_TOKEN")

    if args.auth_only:
        host = resolve_graph_host(token)
        info = verify_account(host, DEFAULT_API_VERSION, user_id, token)
        print(f"Instagram API OK: @{info.get('username', '?')} ({info.get('id', user_id)}) via {host}")
        return

    if not args.target:
        raise SystemExit("Provide target project directory or MP4 path")

    target_path = Path(args.target).resolve()
    if target_path.is_dir():
        mp4s = sorted((target_path / "renders").glob("*.mp4"))
        if not mp4s:
            raise SystemExit(f"No MP4 found in {target_path / 'renders'}")
        video_path = mp4s[0]
        meta_p = target_path / "script.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8-sig")) if meta_p.exists() else {}
    else:
        video_path = target_path
        meta = {}

    caption = args.caption.strip() or build_caption(meta, video_path.stem)
    res = upload_reel(
        video_path=video_path,
        caption=caption,
        user_id=user_id,
        token=token,
        share_to_feed=not args.no_feed,
    )
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
