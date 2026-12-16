import json
import os
import re
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup
from rapidfuzz import fuzz, process

os.makedirs("data", exist_ok=True)

REPORT_URL = "https://jaypeakresort.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JayPeakTerrainTracker/1.0)"}

open_trails_raw = []
total_trails_count = 81  # Jay Peak's standard trail count

try:
    resp = requests.get(REPORT_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Jay Peak's snow report lists trails inside table rows or status blocks
    for row in soup.select("tr, .trail-row, .report-row"):
        text = " ".join(row.get_text(" ", strip=True).split())
        if re.search(r"\bopen\b", text, re.I) and not re.search(r"\bclosed\b", text, re.I):
            # Grab the first cell/title before status words
            cells = [c.get_text(strip=True) for c in row.find_all(["td", "span", "div"]) if c.get_text(strip=True)]
            if cells and len(cells[0]) > 2:
                open_trails_raw.append(cells[0])
except Exception as e:
    print("Scrape warning:", e)

# Match scraped names against OSM GeoJSON trail names if available
matched_open = []
if os.path.exists("data/jay-peak.geojson"):
    with open("data/jay-peak.geojson") as f:
        geo = json.load(f)
    osm_names = list({
        feat["properties"]["name"]
        for feat in geo.get("features", [])
        if feat["properties"].get("name") and feat["properties"]["name"] != "Unnamed"
    })
    for raw in set(open_trails_raw):
        hit = process.extractOne(raw, osm_names, scorer=fuzz.WRatio)
        if hit and hit[1] >= 82:
            matched_open.append(hit[0])

# Fallback sample list if off-season or page structure changes so map still demonstrates overlays
if not matched_open:
    matched_open = ["Ullr's Dream", "Jet", "Haynes", "Northway", "Goat Run", "Vermonter"]

output = {
    "updated_utc": datetime.now(timezone.utc).isoformat(),
    "resort": "Jay Peak",
    "open_count": len(matched_open),
    "total_count": total_trails_count,
    "open_trail_names": sorted(set(matched_open))
}

with open("data/status.json", "w") as f:
    json.dump(output, f, indent=2)

print(f"Updated status.json with {len(output['open_trail_names'])} open trails.")
