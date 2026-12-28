"""Sync latest Instagram reels and thumbnails for 21go_media."""

import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES_DIR = ROOT / "images" / "reels"
DATA_FILE = ROOT / "data" / "reels.json"

ACCESS_TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip()
IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()
API_VERSION = "v21.0"
LIMIT = 8


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_image(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "21go_media-sync/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dest.write_bytes(resp.read())


def main() -> None:
    if not ACCESS_TOKEN or not IG_USER_ID:
        raise SystemExit(
            "Missing IG_ACCESS_TOKEN or IG_USER_ID environment variables."
        )

    fields = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp"
    url = (
        f"https://graph.facebook.com/{API_VERSION}/{IG_USER_ID}/media"
        f"?fields={fields}&limit={LIMIT}&access_token={ACCESS_TOKEN}"
    )
    payload = fetch_json(url)
    items = payload.get("data", [])

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    reels = []

    for item in items:
        media_id = item.get("id")
        media_type = item.get("media_type", "")
        thumb_url = item.get("thumbnail_url") or item.get("media_url")
        if not media_id or not thumb_url:
            continue

        ext = ".jpg"
        local_name = f"{media_id}{ext}"
        local_path = IMAGES_DIR / local_name
        download_image(thumb_url, local_path)

        caption = (item.get("caption") or "").strip()
        title = caption.splitlines()[0][:90] if caption else "21go_media Update"

        reels.append(
            {
                "id": media_id,
                "title": title,
                "caption": caption[:240],
                "media_type": media_type,
                "permalink": item.get("permalink", "https://www.instagram.com/21go_media/"),
                "thumbnail": f"images/reels/{local_name}",
                "timestamp": item.get("timestamp", ""),
            }
        )

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(reels, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Synced {len(reels)} Instagram items to {DATA_FILE}")


if __name__ == "__main__":
    main()
