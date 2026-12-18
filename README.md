# smoke-models

Animated models (GLB) for the Foursquare Studio **3D** layer, used on the Belgrade PM2.5 map:
an air-quality monitoring station with a blinking lamp for every US AQI category (the map uses these), plus the older
house with a smoking chimney and the tree with gulls.

## Monitoring station: a blinking lamp, smoke or gulls, US AQI categories

`aqi-0.glb` … `aqi-5.glb` follow the US AQI categories for PM2.5 (µg/m³): Good 0–9.0, Moderate 9.1–35.4,
Unhealthy for sensitive groups 35.5–55.4, Unhealthy 55.5–125.4, Very unhealthy 125.5–225.4, Hazardous ≥ 225.5.

The station is a white cabinet with two PM inlets on the roof and a weather mast (wind vane, spinning
anemometer). The lamp on top of the mast blinks in the category's EPA colour (green, yellow, orange, red,
purple, maroon), faster the worse the air is: every 2 s for Good, every 0.2 s for Hazardous. In Good air gulls
circle the station; in the other categories it stands in smoke that rises thicker, higher and darker.
The station stands right on its data point.

URL: `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v12/aqi-3.glb`, `sizeScale` 30.

Rebuild: `python3 make_sensor.py .` (it reuses parts of `make_birds.py` and `make_house_smoke.py`, so run it
from this directory). Studio's renderer ignores `emissiveFactor` without a texture, so the lit lamp's base
colour goes a little past 1 to stay bright.

## Smoke: a house with a smoking chimney, six levels

A small house with a red roof whose chimney smokes. It stands just north of its data point, so the point stays visible in front of it. The house is the same at every level; the smoke
grows taller, wider and darker with hourly PM2.5:

| file | PM2.5 µg/m³ |
|---|---|
| `house-smoke-1.glb` | 25–35 |
| `house-smoke-2.glb` | 35–50 |
| `house-smoke-3.glb` | 50–75 |
| `house-smoke-4.glb` | 75–100 |
| `house-smoke-5.glb` | 100–150 |
| `house-smoke-6.glb` | ≥ 150 |

URL: `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v8/house-smoke-4.glb`, `sizeScale` 30.
Rebuild with `python3 make_house_smoke.py .` (levels in `specs` at the bottom; the plume comes from
`make_smoke.py`). deck.gl draws only indexed meshes, so the house faces carry indices too.

## Clean air: tree and gulls

`clean-air.glb`: a leafy tree at the point, its crown swaying, with three gulls circling low over it,
for hours with PM2.5 < 25. The wings are stored with a face on each side, because Studio draws only
the front of a face. URL: `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v6/clean-air.glb`,
`sizeScale` 90. Rebuild with `python3 make_birds.py .`.

## Use in Studio

1. Add a **3D** layer, set the model to **Custom**.
2. Paste a URL from above.

Models are Z-up (Studio's Custom model uses angles 0,0,0). Studio plays model
animations at 5× speed, so the files run 5× slower than they look on the map.
`preview.html` renders the models with deck.gl the way Studio does (serve the folder over HTTP).

Older models (plumes without a house, town smog, gulls alone) were removed from `main`; they stay at the
tags `v1`–`v6` (the plain plumes `smoke-1..6.glb` at `v6`).
