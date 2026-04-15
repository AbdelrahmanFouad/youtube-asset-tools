# YouTube Asset Tools

Python utilities for working with the **YouTube Data API v3** — resolving asset IDs to video URLs and enriching catalog data with YouTube metadata.

## 📦 Scripts

### `asset_id_to_url.py` — Asset ID → YouTube URL Resolver

Reads a CSV of YouTube Content ID **asset IDs** and finds the matching YouTube video URL for each — using the YouTube Data API v3. Built for music catalog teams who need to link internal asset records to their live YouTube presence.

**Features:**
- Auto-detects the asset ID column in your CSV (supports `asset_id`, `Asset ID`, `assetId`, etc.)
- Searches YouTube API for each asset ID + verifies snippets for confirmation
- Outputs: `video_id`, `youtube_url`, `confirmed` (True/False), `candidates`, `status`
- Configurable delay between requests to respect API quota
- Deduplicates asset IDs before querying

**Usage:**
```bash
# Set your API key
export YOUTUBE_API_KEY="your_key_here"

# Run
python asset_id_to_url.py --input assets.csv --output results.csv

# Optional flags
#   --api-key   YOUR_KEY      Override env var API key
#   --max-results 10          Max search results per asset (default: 10)
#   --delay 0.6               Seconds between requests (default: 0.6)
```

**Input CSV** (any column name containing "asset"):
```
asset_id
Ch7jKxxxxxxxxxxx
Ab3mZyxxxxxxxxxx
```

**Output CSV:**
```
asset_id | video_id | youtube_url | method | status | note | confirmed | candidates
```

**Getting a YouTube Data API v3 Key:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable "YouTube Data API v3"
3. Create an API key → restrict to YouTube Data API

## 📋 Requirements

```
requests
pandas
```

```bash
pip install requests pandas
```

## 💡 Future Ideas

- [ ] Batch resolve via YouTube CMS API (for verified asset owners)
- [ ] Match by ISRC instead of asset ID string search
- [ ] Export directly to Google Sheets

---

> Built for digital music distribution teams managing YouTube Content ID asset catalogs.
