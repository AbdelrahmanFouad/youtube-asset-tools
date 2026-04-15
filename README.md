# 🔍 YouTube Asset Tools

Resolve YouTube Content ID **asset IDs to video URLs** using the YouTube Data API v3 — with snippet-based confirmation, batch CSV processing, and quota-aware rate limiting.

## How It Works

```
assets.csv (one asset ID per row)
       │
       ▼
┌──────────────────────────────────┐
│  1. CSV Ingestion                │
│     • Auto-detect asset column   │  Tries: asset_id, AssetId, Asset ID...
│     • Deduplicate + strip blanks │
│     • Fallback to first column   │
└──────────────┬───────────────────┘
               ▼
┌──────────────────────────────────┐
│  2. YouTube Search API           │  /v3/search?q={asset_id}&type=video
│     • Up to N candidates per ID  │
│     • Configurable delay (quota) │
│     • Session-based HTTP pooling │
└──────────────┬───────────────────┘
               ▼
┌──────────────────────────────────┐
│  3. Snippet Verification         │  /v3/videos?id={candidates}
│     • Fetches title, description,│
│       channel name for each      │
│     • Checks if asset ID appears │
│       in any snippet field       │
│     • confirmed = True/False     │
└──────────────┬───────────────────┘
               ▼
┌──────────────────────────────────┐
│  4. Results CSV                  │
│     • asset_id, video_id, url    │
│     • method, status, note       │
│     • confirmed (True/False)     │
│     • all candidate video IDs    │
└──────────────────────────────────┘
```

## ✨ Key Features

| Feature | Detail |
|---------|--------|
| **Auto Column Detection** | Tries 8+ common column name variants, falls back to first column |
| **Two-Pass Verification** | Search API → Video Snippets API. Confirms match by checking if asset ID appears in title/description/channel |
| **Quota-Aware** | Configurable delay between requests (default 0.6s) — avoids hitting YouTube API daily quota |
| **Deduplication** | Strips duplicate asset IDs, preserving order |
| **Full Audit Trail** | Output CSV includes method, status code chain, confirmation flag, and all candidate video IDs |

## 🚀 Usage

```bash
# Set your API key
export YOUTUBE_API_KEY="your_key_here"

python asset_id_to_url.py --input assets.csv --output results.csv
```

| Flag | Default | Description |
|------|---------|-------------|
| `--input` / `-i` | *required* | Input CSV with asset ID column |
| `--output` / `-o` | *required* | Output CSV path |
| `--api-key` / `-k` | `$YOUTUBE_API_KEY` | YouTube Data API v3 key |
| `--max-results` / `-m` | `10` | Max search results per asset ID |
| `--delay` / `-d` | `0.6` | Seconds between API requests |

## 📋 Requirements

```bash
pip install requests pandas
```

**Getting a YouTube Data API v3 Key:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable **YouTube Data API v3**
3. Create an API key → restrict to YouTube Data API only

## 💡 Future Ideas

- [ ] Batch resolve via YouTube CMS API (for verified asset owners)
- [ ] Match by ISRC instead of asset ID string search
- [ ] Export directly to Google Sheets
- [ ] Rate limit auto-throttle based on quota monitoring

---

> Built for digital music distribution teams managing YouTube Content ID asset catalogs — linking thousands of internal asset records to their live YouTube presence.
