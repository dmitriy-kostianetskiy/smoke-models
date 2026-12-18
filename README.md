# smoke-models

Animated smoke-plume models (GLB) for the Foursquare Studio **3D** layer.

## Clean air: tree and birds (v6)

`clean-air.glb`: a leafy tree at the point, its crown swaying, with three gulls circling low over it.
`birds.glb` is the gulls alone. Both from `python3 make_birds.py .`. In v6 the wings are stored with a face
on each side, because Studio draws only the front of a face. URL:
`https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v6/clean-air.glb`, `sizeScale` 90.

## Clean air: birds (v4, v5)

`birds.glb` (v5, coloured like gulls: white body, grey wings with black tips, yellow beak): three birds circling over the point, flapping and banking into the turn, for hours with
good air (PM2.5 < 25). URL: `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v5/birds.glb`,
`sizeScale` 30. Rebuild with `python3 make_birds.py .`.

## Six plume levels (v3)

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
Rebuild with `python3 make_smoke.py . smoke-1 smoke-2 smoke-3 smoke-4 smoke-5 smoke-6`.

## Town smog (v2)

A neighbourhood of stove chimneys: many small plumes spread over an area, bent by the wind, feeding a
low, billowing haze over the roofs. Six levels for hourly PM2.5:

| file | PM2.5 µg/m³ | chimneys | look |
|---|---|---|---|
| `smog-1.glb` | 25–35 | 5 | thin light haze |
| `smog-2.glb` | 35–50 | 8 | |
| `smog-3.glb` | 50–75 | 12 | |
| `smog-4.glb` | 75–100 | 16 | |
| `smog-5.glb` | 100–150 | 20 | |
| `smog-6.glb` | ≥ 150 | 26 | wide, thick, dark |

URL: `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v2/smog-4.glb`, `sizeScale` 30 for a
city view. Rebuild with `python3 make_town_smoke.py .` (levels in `LEVELS` at the bottom).

## Single plumes (v1)

| file | puffs | look |
|---|---|---|
| `smoke-light.glb` | 6 | light grey, short plume |
| `smoke-medium.glb` | 10 | grey |
| `smoke-heavy.glb` | 16 | dark, tall, drifting |

## Use in Studio

1. Add a **3D** layer, set the model to **Custom**.
2. Paste a URL, e.g. `https://cdn.jsdelivr.net/gh/dmitriy-kostianetskiy/smoke-models@v1/smoke-heavy.glb`
3. `sizeScale` 10 ≈ a 200–400 m plume; use 30–80 for a city-wide view.

Models are Z-up (Studio's Custom model uses angles 0,0,0). Studio plays model
animations at 5× speed, so the files run 5× slower than they look on the map.

## Rebuild

```
python3 make_smoke.py .
```

Tweak `specs` at the bottom of `make_smoke.py` for colour, height, puff count or speed.
`preview.html` renders the models with deck.gl the way Studio does (serve the folder over HTTP).
