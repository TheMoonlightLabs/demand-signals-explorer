# Agent SKILL: Deezer API Migration Adapter (`sig-015`)

This skill enables coding agents and engineers to adapt legacy Deezer API integrations to the public unauthenticated iTunes Search API and MusicBrainz before the January 2027 Deezer shutdown.

## Quick Python Usage

```python
import urllib.parse
import urllib.request
import json

def fetch_deezer_compat_tracks(query: str, limit: int = 10):
    params = urllib.parse.urlencode({"term": query, "entity": "song", "limit": str(limit)})
    url = f"https://itunes.apple.com/search?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "deezer-adapter-skill/1.0"})
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        itunes_data = json.loads(resp.read().decode("utf-8"))
    
    # Map to Deezer structure
    deezer_data = []
    for item in itunes_data.get("results", []):
        deezer_data.append({
            "id": item.get("trackId") or 0,
            "title": item.get("trackName") or "",
            "title_short": item.get("trackName", "").split("(")[0].strip(),
            "link": item.get("trackViewUrl") or "",
            "duration": int((item.get("trackTimeMillis") or 0) / 1000),
            "preview": item.get("previewUrl") or "",
            "explicit_lyrics": item.get("trackExplicitness") == "explicit",
            "artist": {
                "id": item.get("artistId") or 0,
                "name": item.get("artistName") or "",
                "picture_medium": (item.get("artworkUrl100") or "").replace("100x100bb.jpg", "250x250bb.jpg"),
            },
            "album": {
                "id": item.get("collectionId") or 0,
                "title": item.get("collectionName") or "",
                "cover_medium": (item.get("artworkUrl100") or "").replace("100x100bb.jpg", "250x250bb.jpg"),
            },
            "type": "track"
        })
    return {"data": deezer_data, "total": len(deezer_data)}
```
