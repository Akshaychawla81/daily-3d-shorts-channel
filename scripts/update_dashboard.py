"""Update README.md live report table and export sanitized dashboard_data.json."""
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "upload_history.csv"
HISTORY_FILE = ROOT / "history.json"
README_FILE = ROOT / "README.md"
OUT_JSON = ROOT / "work" / "dashboard_data.json"
IST = timezone(timedelta(hours=5, minutes=30))


def load_uploads() -> list[dict]:
    if not CSV_FILE.exists():
        return []
    with CSV_FILE.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if HISTORY_FILE.exists():
        hist = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        ig_by_title = {}
        for item in hist.get("uploads", []):
            if item.get("title") and item.get("ig_url"):
                ig_by_title[item["title"]] = item["ig_url"]
        for r in rows:
            if not r.get("ig_url") and r.get("title") in ig_by_title:
                r["ig_url"] = ig_by_title[r["title"]]
    return rows


def update_readme(rows: list[dict], last_updated: str, channel_name: str):
    if not README_FILE.exists():
        return
    txt = README_FILE.read_text(encoding="utf-8")
    uploaded = [r for r in rows if r.get("status") == "uploaded"]
    reels_count = sum(1 for r in rows if r.get("ig_url"))
    lines = [
        "<!-- DASHBOARD_START -->",
        "## Live Upload Report (Auto-Updated)",
        "",
        f"- **Channel:** {channel_name}",
        f"- **Total Uploaded (YouTube):** {len(uploaded)}",
        f"- **Total Cross-Posted (Instagram Reels):** {reels_count}",
        f"- **Total Runs Logged:** {len(rows)}",
        f"- **Last Updated:** {last_updated}",
        "",
        "| Date (IST) | Title | Status | YouTube | Instagram |",
        "|---|---|---|---|---|",
    ]
    for r in reversed(rows[-30:]):
        url = r.get("shorts_url", "")
        ig_url = r.get("ig_url", "")
        link = f"[Watch Short]({url})" if url else "-"
        ig_link = f"[Watch Reel]({ig_url})" if ig_url else "-"
        title = (r.get("title") or "").replace("|", "-")
        lines.append(f"| {r.get('timestamp_ist', '')} | {title} | {r.get('status', '')} | {link} | {ig_link} |")
    lines.append("<!-- DASHBOARD_END -->")
    block = "\n".join(lines)
    if "<!-- DASHBOARD_START -->" in txt and "<!-- DASHBOARD_END -->" in txt:
        before = txt.split("<!-- DASHBOARD_START -->")[0]
        after = txt.split("<!-- DASHBOARD_END -->", 1)[1]
        README_FILE.write_text(before + block + after, encoding="utf-8")
    else:
        README_FILE.write_text(txt.rstrip() + "\n\n" + block + "\n", encoding="utf-8")


def main():
    rows = load_uploads()
    now_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    ch_name = next((r["channel_title"] for r in reversed(rows) if r.get("channel_title")), "Akkii Clips")
    ch_id = next((r["channel_id"] for r in reversed(rows) if r.get("channel_id")), "UCA4fJtT9O09DaltHho4vujw")
    q_dir = ROOT / "queue"
    q_count = len([d for d in q_dir.iterdir() if d.is_dir() and not d.name.startswith(".")]) if q_dir.exists() else 0
    update_readme(rows, now_ist, ch_name)
    payload = {
        "channel": ch_name,
        "channel_url": f"https://www.youtube.com/channel/{ch_id}",
        "schedule": "Daily at 8:30 PM IST",
        "last_updated_ist": now_ist,
        "total_uploaded": sum(1 for r in rows if r.get("status") == "uploaded"),
        "total_reels": sum(1 for r in rows if r.get("ig_url")),
        "queued_count": q_count,
        "uploads": rows[-30:],
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    dash_json = ROOT / "dashboard" / "data.json"
    if dash_json.parent.exists():
        dash_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
