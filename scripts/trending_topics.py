"""Fetch live @RicksClips3000 hits, Akkii Clips channel winners, and trending YouTube
engineering/design paradox Shorts via YouTube Data API v3.
"""
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from upload_to_youtube import get_authenticated_service, resolve_auth_file

QUERIES = [
    "why everyday objects engineering #shorts",
    "everyday engineering secret #shorts",
    "why engineering design secret #shorts",
    "hidden engineering everyday objects #shorts",
    "clever engineering design explained #shorts",
    "why it is shaped engineering physics #shorts",
]

NOISE_WORDS = (
    "minecraft", "roblox", "fortnite", "unboxing", "hairstyle", "makeup",
    "stationery", "dumpling", "asmr", "slime", "prank", "recipe", "edit", "movie",
)
SIGNAL_WORDS = (
    "why ", "how ", "secret", "engineer", "design", "physics", "science",
    "work", "hidden", "shape", "curve", "dent", "hole", "gap", "wheel", "train",
    "plane", "bridge", "car", "bottle", "escalator", "manhole", "reason",
)


def _is_english_title(title: str) -> bool:
    if not title:
        return False
    # Reject non-Latin scripts (Tamil, Malayalam, Hindi, CJK) while allowing standard emojis
    non_latin_letters = sum(1 for ch in title if 128 <= ord(ch) < 0x1F00 and ch.isalpha())
    alpha_ascii = sum(1 for ch in title if ("a" <= ch <= "z") or ("A" <= ch <= "Z"))
    return alpha_ascii >= 8 and non_latin_letters == 0


def _is_relevant_short(title: str) -> bool:
    if not _is_english_title(title):
        return False
    low = title.lower()
    if any(w in low for w in NOISE_WORDS):
        return False
    return any(w in low for w in SIGNAL_WORDS)


def _get_youtube():
    secrets_path = resolve_auth_file(None, "YT_CLIENT_SECRET_PATH", "channel2_client_secret.json", "client_secret.json")
    token_path = resolve_auth_file(None, "YT_TOKEN_PATH", "channel2_token.json", "channel2_token.json")
    if not token_path.exists():
        print("No channel2_token.json found; skipping live YouTube trending lookup.", flush=True)
        return None
    return get_authenticated_service(secrets_path, token_path)


def fetch_ricks_clips_titles(youtube, max_items: int = 12) -> list[dict]:
    """Fetch top & recent video titles from @RicksClips3000."""
    try:
        ch = youtube.channels().list(forHandle="RicksClips3000", part="contentDetails").execute()
        items = ch.get("items") or []
        if not items:
            return []
        uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = youtube.playlistItems().list(part="contentDetails", playlistId=uploads_id, maxResults=30).execute()
        vids = [it["contentDetails"]["videoId"] for it in pl.get("items", []) if it.get("contentDetails", {}).get("videoId")]
        if not vids:
            return []
        stats = youtube.videos().list(part="snippet,statistics", id=",".join(vids)).execute()
        out = []
        for v in stats.get("items", []):
            sn = v.get("snippet", {})
            st = v.get("statistics", {})
            out.append({
                "title": sn.get("title", ""),
                "views": int(st.get("viewCount", 0) or 0),
                "channel": sn.get("channelTitle", "RicksClips3000"),
            })
        out.sort(key=lambda x: x["views"], reverse=True)
        return out[:max_items]
    except Exception as exc:
        print(f"Warning: @RicksClips3000 lookup failed ({exc}); continuing.", flush=True)
        return []


def fetch_channel_winners(youtube, max_winners: int = 8) -> list[dict]:
    """Fetch Akkii Clips' public Shorts ranked by views (so winners guide future picks)."""
    try:
        ch = youtube.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items") or []
        if not items:
            return []
        uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = youtube.playlistItems().list(part="contentDetails", playlistId=uploads_id, maxResults=25).execute()
        vids = [it["contentDetails"]["videoId"] for it in pl.get("items", []) if it.get("contentDetails", {}).get("videoId")]
        if not vids:
            return []
        stats = youtube.videos().list(part="snippet,statistics,status", id=",".join(vids)).execute()
        winners = []
        for v in stats.get("items", []):
            if v.get("status", {}).get("privacyStatus") == "private":
                continue
            sn = v.get("snippet", {})
            st = v.get("statistics", {})
            winners.append({
                "title": sn.get("title", ""),
                "views": int(st.get("viewCount", 0) or 0),
                "likes": int(st.get("likeCount", 0) or 0),
            })
        winners.sort(key=lambda x: x["views"], reverse=True)
        return winners[:max_winners]
    except Exception as exc:
        print(f"Warning: Akkii Clips winners lookup failed ({exc}); continuing.", flush=True)
        return []


def fetch_trending_engineering_shorts(youtube, max_results: int = 12) -> list[dict]:
    """Fetch viral English engineering/design paradox Shorts across YouTube."""
    picked_queries = random.sample(QUERIES, k=min(2, len(QUERIES)))
    seen_titles = set()
    out = []
    try:
        for query in picked_queries:
            for days in (60, 180, None):
                kwargs = dict(
                    part="snippet",
                    q=query,
                    type="video",
                    videoDuration="short",
                    order="viewCount",
                    relevanceLanguage="en",
                    regionCode="US",
                    safeSearch="strict",
                    maxResults=15,
                )
                if days is not None:
                    kwargs["publishedAfter"] = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
                res = youtube.search().list(**kwargs).execute()
                vids = [it["id"]["videoId"] for it in res.get("items", []) if it.get("id", {}).get("videoId")]
                if not vids:
                    continue
                stats = youtube.videos().list(part="snippet,statistics", id=",".join(vids)).execute()
                found = 0
                for v in stats.get("items", []):
                    sn = v.get("snippet", {})
                    st = v.get("statistics", {})
                    title = sn.get("title", "")
                    key = title.lower().strip()
                    if not _is_relevant_short(title) or key in seen_titles:
                        continue
                    seen_titles.add(key)
                    out.append({
                        "title": title,
                        "channel": sn.get("channelTitle", ""),
                        "views": int(st.get("viewCount", 0) or 0),
                        "query": query,
                    })
                    found += 1
                if found >= 4:
                    break
        out.sort(key=lambda x: x["views"], reverse=True)
        return out[:max_results]
    except Exception as exc:
        print(f"Warning: YouTube trending search failed ({exc}); continuing.", flush=True)
        return []


def gather_topic_signals() -> dict:
    """Gather @RicksClips3000 hits, Akkii Clips winners, and trending YouTube engineering Shorts."""
    youtube = _get_youtube()
    if youtube is None:
        return {"ricks_clips": [], "channel_winners": [], "trending": []}

    ricks = fetch_ricks_clips_titles(youtube)
    winners = fetch_channel_winners(youtube)
    trending = fetch_trending_engineering_shorts(youtube)
    snap = {"ricks_clips": ricks, "channel_winners": winners, "trending": trending}
    snap_path = ROOT / "work" / "trending_snapshot.json"
    snap_path.parent.mkdir(parents=True, exist_ok=True)
    snap_path.write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Topic signals: {len(ricks)} @RicksClips3000, {len(trending)} trending YT Shorts, {len(winners)} channel videos",
        flush=True,
    )
    return snap


if __name__ == "__main__":
    data = gather_topic_signals()
    print("=== @RicksClips3000 Top Titles ===")
    for it in data["ricks_clips"][:8]:
        print(f"  [{it['views']:,}] {it['title']}")
    print("=== Trending Engineering Shorts ===")
    for it in data["trending"][:8]:
        print(f"  [{it['views']:,}] {it['title']} ({it['channel']})")
