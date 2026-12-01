"""
Earthquake project p1
Downloads the last 30 days of earthquakes (magnitude 2.5+) from the USGS
and draws them on an interactive world map.
"""

import requests
import folium

# --- 1. Get the data -------------------------------------------------------
URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_month.geojson"

response = requests.get(URL, timeout=30)
response.raise_for_status()          # stop with an error if the download failed
data = response.json()

quakes = data["features"]            # a list, one item per earthquake
print(f"Downloaded {len(quakes)} earthquakes")


# --- 2. Decide how each quake should look ----------------------------------
def depth_colour(depth_km):

    if depth_km < 70:
        return "orange"   # shallow
    elif depth_km < 300:
        return "green"    # intermediate
    else:
        return "blue"     # deep


def magnitude_size(mag):
    """bigger circles for bigger earthquakes"""
    return max(mag, 1) * 1.5


# --- 3. Build the map ------------------------------------------------------
# folium.Map creates an empty, zoomable map. location = [latitude, longitude].

quake_map = folium.Map(
    location=[0, 150],
    zoom_start=2,
    #tiles="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    #attr="&copy; OpenStreetMap contributors &copy; CARTO",
    tiles = "OpenStreetMap",
    world_copy_jump=True
)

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
  <i>Circle size = magnitude</i>
</div>
"""
quake_map.get_root().html.add_child(folium.Element(legend))


# --- 5. Save ---------------------------------------------------------------
quake_map.save("earthquakes.html")
print("Saved earthquakes.html - open it in your browser!")
