# smoke-models

Animated models (GLB) for the Foursquare Studio **3D** layer, used on the Belgrade PM2.5 map:
a smoke plume for each level of polluted air and a tree with gulls for clean air.

## Smoke: six levels

One plume rising from a single point, so the data point under it stays visible. Six levels for hourly
PM2.5, from a thin light wisp to a tall dark column:

| file | PM2.5 µg/m³ |
|---|---|
| `smoke-1.glb` | 25–35 |
| `smoke-2.glb` | 35–50 |
| `smoke-3.glb` | 50–75 |
| `smoke-4.glb` | 75–100 |
| `smoke-5.glb` | 100–150 |
| `smoke-6.glb` | ≥ 150 |

URL: `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v3/smoke-4.glb`, `sizeScale` 30.
Rebuild with `python3 make_smoke.py .` (levels in `specs` at the bottom).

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

Older models (single plumes, town smog, gulls alone) were removed from `main`; they stay at the tags
`v1`, `v2`, `v4` and `v5`.
