import os
#!/usr/bin/env python3
"""
links_assetid.py

Reads asset IDs from a CSV and finds the (first) YouTube link for each asset ID using the YouTube Data API v3.

Usage:
  python links_assetid.py --input assets.csv --output results.csv
  (optional) --api-key YOUR_KEY --max-results 10 --delay 0.6

Notes:
 - This script auto-detects an asset-id column (common names tried: asset_id, assetid, Asset ID, AssetId etc).
 - If no obvious column is found the script uses the first column as the asset id source.
 - Output fields: asset_id, video_id, youtube_url, method, status, note, confirmed (True/False), candidates
 - By default the API key is set to the key you provided; you can override with --api-key (recommended).
 - Be mindful of quota and secure your API key (restrict it in Google Cloud Console).
"""

import argparse
import csv
import time
import requests
import pandas as pd

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
DEFAULT_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")  # Set via --api-key flag or YOUTUBE_API_KEY env var  # supplied by you; consider overriding/restricting
USER_AGENT = "assetid-to-youtube-links/1.0"

COMMON_ASSET_COLUMNS = [
    "asset_id", "assetid", "asset id", "Asset ID", "AssetId", "assetId", "asset", "asset-id"
]


def find_asset_column(cols):
    lower_map = {c.lower(): c for c in cols}
    for candidate in COMMON_ASSET_COLUMNS:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    # substring match if exact not found
    for candidate in COMMON_ASSET_COLUMNS:
        for c in cols:
            if candidate.lower() in c.lower():
                return c
    # fallback to first column
    return cols[0] if cols else None


def read_asset_ids_from_csv(path, col_name=None):
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if col_name is None:
        col_name = find_asset_column(list(df.columns))
    if col_name not in df.columns:
        raise RuntimeError(f"Could not find column '{col_name}' in {path}; columns available: {df.columns.tolist()}")
    # strip and filter blanks/comments
    raw = df[col_name].astype(str).apply(lambda s: s.strip())
    entries = [s for s in raw if s and not s.startswith("#")]
    # dedupe preserving order
    seen = set(); out=[]
    for i in entries:
        if i not in seen:
            out.append(i); seen.add(i)
    return out


def youtube_search(asset_id, api_key, max_results, session):
    params = {
        "part": "snippet",
        "q": asset_id,
        "type": "video",
        "maxResults": max_results,
        "key": api_key
    }
    headers = {"User-Agent": USER_AGENT}
    r = session.get(SEARCH_URL, params=params, headers=headers, timeout=15)
    if r.status_code != 200:
        return None, f"search_http_{r.status_code}"
    j = r.json()
    items = j.get("items", [])
    video_ids = [it["id"]["videoId"] for it in items if it.get("id", {}).get("videoId")]
    return video_ids, "ok"


def get_videos_snippets(video_ids, api_key, session):
    if not video_ids:
        return {}, "no_ids"
    params = {
        "part": "snippet",
        "id": ",".join(video_ids),
        "key": api_key,
        "maxResults": len(video_ids)
    }
    headers = {"User-Agent": USER_AGENT}
    r = session.get(VIDEOS_URL, params=params, headers=headers, timeout=15)
    if r.status_code != 200:
        return {}, f"videos_http_{r.status_code}"
    j = r.json()
    out = {}
    for it in j.get("items", []):
        vid = it.get("id")
        snippet = it.get("snippet", {})
        out[vid] = {
            "title": snippet.get("title", "") or "",
            "description": snippet.get("description", "") or "",
            "channelTitle": snippet.get("channelTitle", "") or ""
        }
    return out, "ok"


def choose_confirmed(asset_id, video_ids, snippets):
    """Return (chosen_vid, confirmed_boolean, note)"""
    asset_lower = asset_id.lower()
    for vid in video_ids:
        s = snippets.get(vid, {})
        desc = s.get("description", "").lower()
        title = s.get("title", "").lower()
        ch = s.get("channelTitle", "").lower()
        if asset_lower in desc or asset_lower in title or asset_lower in ch:
            return vid, True, "confirmed_in_snippet"
    # not found -> fallback to first candidate
    return (video_ids[0], False, "not_confirmed_in_snippets") if video_ids else ("", False, "no_candidates")


def run(args):
    api_key = args.api_key or DEFAULT_API_KEY
    asset_ids = read_asset_ids_from_csv(args.input)
    if not asset_ids:
        print("No asset IDs found in input file.")
        return

    session = requests.Session()
    out_fields = ["asset_id", "video_id", "youtube_url", "method", "status", "note", "confirmed", "candidates"]

    with open(args.output, "w", newline="", encoding="utf-8") as csvf:
        writer = csv.DictWriter(csvf, fieldnames=out_fields)
        writer.writeheader()

        for idx, asset_id in enumerate(asset_ids, 1):
            print(f"[{idx}/{len(asset_ids)}] Searching: {asset_id}")
            video_ids, s = youtube_search(asset_id, api_key, args.max_results, session)
            method = "api"
            status = s
            chosen_vid = ""
            confirmed = False
            note = ""

            if not video_ids:
                writer.writerow({
                    "asset_id": asset_id,
                    "video_id": "",
                    "youtube_url": "",
                    "method": method,
                    "status": status,
                    "note": "no_search_candidates",
                    "confirmed": "False",
                    "candidates": ""
                })
                time.sleep(args.delay)
                continue

            snippets, vs = get_videos_snippets(video_ids, api_key, session)
            if vs != "ok":
                chosen_vid = video_ids[0]
                confirmed = False
                status = status + "|" + vs
                note = "failed_to_get_snippets"
            else:
                chosen_vid, confirmed, note = choose_confirmed(asset_id, video_ids, snippets)
                status = status + "|snippets_ok"

            youtube_url = f"https://www.youtube.com/watch?v={chosen_vid}" if chosen_vid else ""
            writer.writerow({
                "asset_id": asset_id,
                "video_id": chosen_vid or "",
                "youtube_url": youtube_url,
                "method": method,
                "status": status,
                "note": note,
                "confirmed": "True" if confirmed else "False",
                "candidates": ";".join(video_ids)
            })

            time.sleep(args.delay)

    print(f"Done. Results written to {args.output}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="links_assetid.py")
    p.add_argument("--input", "-i", required=True, help="Input CSV path containing an asset ID column (one per row).")
    p.add_argument("--output", "-o", required=True, help="Output CSV path.")
    p.add_argument("--api-key", "-k", required=False, help="YouTube Data API v3 key. Overrides embedded default.")
    p.add_argument("--delay", "-d", type=float, default=0.6, help="Delay (s) between queries (default 0.6).")
    p.add_argument("--max-results", "-m", type=int, default=10, help="Max search results to request per asset ID (default 10).")
    args = p.parse_args()
    run(args)

