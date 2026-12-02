"""
Earthquake Explorer - step 1
Downloads the last 30 days of earthquakes (magnitude 2.5+) from the USGS
and draws them on an interactive world map.

Setup (once, in the VS Code terminal):
    pip install folium requests

Run:
    python earthquake_map.py
Then open earthquakes.html in your browser.
"""

import json
import os

import requests
import folium


def load_static_geojson(url, filename):
    """For data that never changes: download it the first time,
    then reuse the saved copy on every later run."""
    if not os.path.exists(filename):
        print(f"Downloading {filename} (first run only)...")
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        with open(filename, "w", encoding="utf-8") as f:
            f.write(r.text)
    with open(filename, encoding="utf-8") as f:
        return json.load(f)


# --- 1. Get the data -------------------------------------------------------
# USGS publishes free, live feeds. This one = all quakes M2.5+ in the past month.
URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_month.geojson"

response = requests.get(URL, timeout=30)
response.raise_for_status()          # stop with an error if the download failed
data = response.json()

quakes = data["features"]            # a list, one item per earthquake
print(f"Downloaded {len(quakes)} earthquakes")


# --- 2. Decide how each quake should look ----------------------------------
def depth_colour(depth_km):
    """Geologists group quakes by depth. Deep ones only happen where one
    plate has been pushed down under another (a subduction zone)."""
    if depth_km < 70:
        return "orange"   # shallow
    elif depth_km < 300:
        return "green"    # intermediate
    else:
        return "blue"     # deep


def magnitude_size(mag):
    """Bigger quakes get bigger circles. Magnitude is logarithmic,
    so a simple scale is fine for now."""
    return max(mag, 1) * 1.5


# --- 3. Build the map ------------------------------------------------------
# folium.Map creates an empty, zoomable map. location = [latitude, longitude].
# The background map ("tiles") comes from CARTO's free light basemap.
# We give the full web address so folium doesn't swap in a provider that needs an API key.
quake_map = folium.Map(
    location=[0, 150],
    zoom_start=2,
    #tiles="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    tiles = "OpenStreetMap",
    #attr="&copy; OpenStreetMap contributors &copy; CARTO",
    world_copy_jump=True, # keep the dots visible when you scroll past the date line
    prefer_canvas=True
)

# --- 3a. Shade the plates: major vs minor -----------------------------------
# Same dataset as the boundaries, but this file has each plate as a filled shape.
PLATE_SHAPES_URL = ("https://raw.githubusercontent.com/fraxen/tectonicplates/"
                    "master/GeoJSON/PB2002_plates.json")

# The 7 classic major plates, using the dataset's two-letter codes.
# The model splits the Indo-Australian plate into India (IN) and Australia (AU),
# so both count as major here.
MAJOR_PLATES = {"AF", "AN", "AU", "EU", "IN", "NA", "PA", "SA"}

plate_data = load_static_geojson(PLATE_SHAPES_URL, "PB2002_plates.json")

# Each plate's properties look like: {'LAYER': 'plate', 'Code': 'AF', 'PlateName': 'Africa'}
# Add two new properties to every plate: its size class and a label for hovering.
for plate in plate_data["features"]:
    props = plate["properties"]
    code = props["Code"]
    name = props["PlateName"]
    props["size"] = "Major" if code in MAJOR_PLATES else "Minor"
    props["label"] = f"{name} Plate ({props['size'].lower()})"

found_major = sorted(p["properties"]["label"] for p in plate_data["features"]
                     if p["properties"]["size"] == "Major")
print(f"Major plates found ({len(found_major)}): {found_major}")


def plate_style(feature):
    if feature["properties"]["size"] == "Major":
        fill = "#e0a96d"   # sandy orange for major plates
    else:
        fill = "#8e7cc3"   # purple for minor plates
    return {"fillColor": fill, "fillOpacity": 0.2, "weight": 0}


folium.GeoJson(
    plate_data,
    name="Plates",
    style_function=plate_style,
    smooth_factor=2,
    tooltip=folium.GeoJsonTooltip(fields=["label"], labels=False),  # hover to see the name
).add_to(quake_map)


# --- 3b. Add the tectonic plate boundaries ----------------------------------
# Peter Bird's 2003 plate boundary model, converted to GeoJSON by Hugo Ahlenius:
# https://github.com/fraxen/tectonicplates
PLATES_URL = ("https://raw.githubusercontent.com/fraxen/tectonicplates/"
              "master/GeoJSON/PB2002_boundaries.json")

boundary_data = load_static_geojson(PLATES_URL, "PB2002_boundaries.json")

# folium.GeoJson draws every line in the file in one go.
# We add it BEFORE the earthquakes so the dots sit on top of the lines.
folium.GeoJson(
    boundary_data,
    name="Plate boundaries",
    style_function=lambda feature: {"color": "red", "weight": 1.5, "opacity": 0.7},
    smooth_factor=2
).add_to(quake_map)

for quake in quakes:
    # GeoJSON stores coordinates as [longitude, latitude, depth] - note the order!
    lon, lat, depth = quake["geometry"]["coordinates"]
    mag = quake["properties"]["mag"]
    place = quake["properties"]["place"]

    if mag is None:      # a few records have no magnitude; skip them
        continue

    folium.CircleMarker(
        location=[lat, lon],                 # folium wants [lat, lon]
        radius=magnitude_size(mag),
        color=depth_colour(depth),
        fill=True,
        fill_opacity=0.6,
        weight=0.5,
        popup=f"<b>M{mag}</b><br>{place}<br>Depth: {depth:.0f} km",
    ).add_to(quake_map)


# --- 4. Add a simple legend ------------------------------------------------
legend = """
<div style="position: fixed; bottom: 30px; left: 30px; z-index: 9999;
            background: white; padding: 10px; border: 1px solid grey;
            font-size: 14px;">
  <b>Depth</b><br>
  <span style="color: orange;">&#9679;</span> Shallow (&lt; 70 km)<br>
  <span style="color: green;">&#9679;</span> Intermediate (70-300 km)<br>
  <span style="color: blue;">&#9679;</span> Deep (&gt; 300 km)<br>
  <i>Circle size = magnitude</i><br>
  <span style="color: red;">&#9473;</span> Plate boundary<br>
  <span style="color: #e0a96d;">&#9632;</span> Major plate<br>
  <span style="color: #8e7cc3;">&#9632;</span> Minor plate<br>
  <i>Hover over a plate to see its name</i>
</div>
"""
quake_map.get_root().html.add_child(folium.Element(legend))

folium.LayerControl().add_to(quake_map)
# --- 5. Save ---------------------------------------------------------------
quake_map.save("earthquakes.html")
print("Saved earthquakes.html - open it in your browser!")
