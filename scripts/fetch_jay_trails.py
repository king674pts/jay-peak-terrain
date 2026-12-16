import json
import os
import requests

os.makedirs("data", exist_ok=True)

# Overpass API endpoint split cleanly so nothing truncates
OVERPASS_HOST = "https://overpass-api.de"
OVERPASS_PATH = "/api/interpreter"

# Jay Peak coordinates: 44.9379, -72.5045 (4500m radius covers Stateside, Tramside, and West Bowl)
query = """
[out:json][timeout:25];
(
  way["piste:type"](around:4500,44.9379,-72.5045);
  way["aerialway"](around:4500,44.9379,-72.5045);
);
out geom;
"""

resp = requests.post(OVERPASS_HOST + OVERPASS_PATH, data={"data": query}, timeout=30)
resp.raise_for_status()

features = []
for el in resp.json().get("elements", []):
    if "geometry" not in el:
        continue
    coords = [[pt["lon"], pt["lat"]] for pt in el["geometry"]]
    tags = el.get("tags", {})
    features.append({
        "type": "Feature",
        "properties": {
            "name": tags.get("name", "Unnamed"),
            "difficulty": tags.get("piste:difficulty", "unknown"),
            "piste_type": tags.get("piste:type"),
            "aerialway": tags.get("aerialway")
        },
        "geometry": {
            "type": "LineString",
            "coordinates": coords
        }
    })

with open("data/jay-peak.geojson", "w") as f:
    json.dump({"type": "FeatureCollection", "features": features}, f)

print(f"Saved {len(features)} trails and lifts to data/jay-peak.geojson")
