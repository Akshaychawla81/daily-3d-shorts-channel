"""Update README.md live report table and export sanitized dashboard_data.json."""
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "upload_history.csv"
README_FILE = ROOT / "README.md"
OUT_JSON = ROOT / "work" / "dashboard_data.json"
IST = timezone(timedelta(hours=5, minutes=30))


def load_uploads() -> list[dict]:
    if not CSV_FILE.exists():
        return []
    with CSV_FILE.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def update_readme(rows: list[dict], last_updated: str, channel_name: str):
    if not README_FILE.exists():
        return
    txt = README_FILE.read_text(encoding="utf-8")
    uploaded = [r for r in rows if r.get("status") == "uploaded"]
    lines = [
        "<!-- DASHBOARD_START -->",
        "## Live Upload Report (Auto-Updated)",
        "",
        f"- **Channel:** {channel_name}",
        f"- **Total Uploaded:** {len(uploaded)}",
        f"- **Total Runs Logged:** {len(rows)}",
        f"- **Last Updated:** {last_updated}",
        "",
        "| Date (IST) | Title | Status | Link |",
        "|---|---|---|---|",
    ]
    for r in reversed(rows[-30:]):
        url = r.get("shorts_url", "")
        link = f"[Watch Short]({url})" if url else "-"
        title = (r.get("title") or "").replace("|", "-")
        lines.append(f"| {r.get('timestamp_ist', '')} | {title} | {r.get('status', '')} | {link} |")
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
    ch_name = next((r["channel_title"] for r in reversed(rows) if r.get("channel_title")), "Daily 3D Science")
    ch_id = next((r["channel_id"] for r in reversed(rows) if r.get("channel_id")), "")
    q_dir = ROOT / "queue"
    q_count = len([d for d in q_dir.iterdir() if d.is_dir() and not d.name.startswith(".")]) if q_dir.exists() else 0
    update_readme(rows, now_ist, ch_name)
    payload = {
        "channel": ch_name,
        "channel_url": f"https://www.youtube.com/channel/{ch_id}" if ch_id else "https://youtube.com",
        "schedule": "Daily at 6:30 PM IST",
        "last_updated_ist": now_ist,
        "total_uploaded": sum(1 for r in rows if r.get("status") == "uploaded"),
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
