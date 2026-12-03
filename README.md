# baseball-field-viz

A Python library for drawing baseball fields and spray charts from [Statcast](https://baseballsavant.mlb.com/) data.

Companion to [savant-extras](https://github.com/yasumorishima/savant-extras) — together they provide a seamless MLB analysis pipeline.

## ひと目でわかる（日本語）

**何ができる？** MLB の打球・投球データ（Statcast＝球場のカメラ・レーダーで測った打球の方向や投球の位置）を、**野球場やストライクゾーンの絵の上に**数行のコードで描ける Python のライブラリです。「どこに打っているか」「どこに投げているか」が一目でわかる図を作れます。

**使うとこうなる**（下の図はすべてこのライブラリの関数で描いたものです。データは Baseball Savant の 2025 年レギュラーシーズン）：

![大谷翔平 2025 年の打球がシーズンを通して積み上がるアニメーション](https://raw.githubusercontent.com/yasumorishima/baseball-field-viz/master/docs/images/spray_season_2025.gif)

*大谷翔平の 2025 年の打球を月ごとに積み上げたもの。赤＝本塁打、緑＝単打、灰色＝アウトなど。*

![大谷翔平 2025 年の打球図とヒットの集まる場所](https://raw.githubusercontent.com/yasumorishima/baseball-field-viz/master/docs/images/spray_ohtani_2025.png)

*左：打球 1 本 1 本の行き先（`spraychart`）。右：ヒットが集まる場所の濃淡（`draw_field` の上に seaborn の密度図を重ねたもの）。*

![山本由伸 2025 年の球種別の投球位置](https://raw.githubusercontent.com/yasumorishima/baseball-field-viz/master/docs/images/zone_yamamoto_2025.png)

*山本由伸の球種ごとの投球位置（`pitch_zone_chart`）。四角がストライクゾーン、色が濃いほどよく投げている場所。ストレートはゾーン内、スプリットとカーブはゾーンの低め〜下に集まります。*

図は [`docs/make_readme_figs.py`](docs/make_readme_figs.py) で作り直せます（実行時に Baseball Savant から公開データを取得し、データ自体はリポジトリに保存しません）。

## Installation

```bash
pip install baseball-field-viz
```

## Why this library?

pybaseball's built-in `spraychart()` doesn't support overlaying heatmaps (e.g. seaborn `kdeplot`). This library gives you a matplotlib `Axes` object directly, so you can layer any plot on top.

```python
from baseball_field_viz import draw_field
import seaborn as sns

fig, ax = plt.subplots(figsize=(10, 10))
draw_field(ax)
sns.kdeplot(data=df_t, x="x", y="y", ax=ax, cmap="Reds", fill=True, alpha=0.6)
```

## Quick Start

```python
import matplotlib.pyplot as plt
from baseball_field_viz import draw_field, spraychart, transform_coords

# Spray chart (one-liner)
fig, ax = plt.subplots(figsize=(10, 10))
spraychart(ax, df, color_by="events", title="Ohtani 2025 - Batted Balls")
plt.show()
```

## Functions

### `transform_coords(df)`

Converts Statcast `hc_x`/`hc_y` (screen pixel coordinates) to real field coordinates in feet (home plate as origin).

```python
from baseball_field_viz import transform_coords

df_t = transform_coords(df)
# Adds 'x', 'y' columns (feet)
# x = 2.5 * (hc_x - 125.42)   ← left/right (positive = right)
# y = 2.5 * (198.27 - hc_y)   ← depth (positive = outfield)
```

### `draw_field(ax, foul_distance=330, outfield_distance=340)`

Draw a baseball field on a matplotlib `Axes`.

```python
from baseball_field_viz import draw_field

fig, ax = plt.subplots(figsize=(10, 10))
draw_field(ax)
# Now overlay any plot: scatter, kdeplot, histplot, etc.
```

### `spraychart(ax, df, color_by="events", title=None)`

Draw a spray chart in one call. Internally calls `transform_coords` and `draw_field`.

```python
from baseball_field_viz import spraychart

fig, ax = plt.subplots(figsize=(10, 10))
spraychart(ax, df, color_by="events", title="Player - Season")
plt.show()
```

**`color_by` options:**

| Value | Effect |
|---|---|
| `"events"` (default) | home_run=red, triple=orange, double=blue, single=green, other=gray |
| Any column name | Categorical coloring with auto palette |

## Full Example with Heatmap

```python
from pybaseball import statcast
import duckdb
import matplotlib.pyplot as plt
import seaborn as sns
from baseball_field_viz import draw_field, transform_coords

# Fetch data
df_raw = statcast(start_dt="2025-03-01", end_dt="2025-10-31")
con = duckdb.connect()
df = con.execute("""
    SELECT * FROM df_raw
    WHERE batter = 660271  -- mlbam_id (e.g. Shohei Ohtani = 660271)
      AND hc_x IS NOT NULL AND hc_y IS NOT NULL
      AND game_type = 'R'
""").df()

df_t = transform_coords(df)

# Hits vs outs heatmap
fig, axs = plt.subplots(1, 2, figsize=(16, 8))

hits = df_t[df_t["events"].isin(["home_run", "double", "triple", "single"])]
outs = df_t[~df_t["events"].isin(["home_run", "double", "triple", "single"])]

draw_field(axs[0])
sns.kdeplot(data=hits, x="x", y="y", ax=axs[0], cmap="Reds", fill=True, alpha=0.6)
axs[0].set_xlim(-350, 350); axs[0].set_ylim(-50, 400)
axs[0].set_title("Hits Heatmap")

draw_field(axs[1])
sns.kdeplot(data=outs, x="x", y="y", ax=axs[1], cmap="Blues", fill=True, alpha=0.6)
axs[1].set_xlim(-350, 350); axs[1].set_ylim(-50, 400)
axs[1].set_title("Outs Heatmap")

plt.tight_layout()
plt.show()
```

## Strike Zone (v0.2.0)

### `draw_strike_zone(ax, sz_top=3.5, sz_bot=1.5, color="black", lw=2)`

Draw a strike zone rectangle on a matplotlib `Axes` (plate_x / plate_z coordinate system).

```python
from baseball_field_viz import draw_strike_zone

fig, ax = plt.subplots(figsize=(6, 6))
draw_strike_zone(ax, sz_top=3.5, sz_bot=1.5)
```

### `pitch_zone_chart(ax, df, sz_top=None, sz_bot=None, title=None)`

Plot the density of pitch locations (seaborn `kdeplot`) with the strike zone on top. Uses `plate_x` / `plate_z` columns (Statcast standard).
Pass one subset (e.g. one pitch type); to compare pitch types, call it once per subplot.
If `sz_top`/`sz_bot` are not provided, the mean of `df["sz_top"]`/`df["sz_bot"]` is used automatically (3.5 / 1.5 ft if those columns are missing).

```python
from pybaseball import statcast
from baseball_field_viz import pitch_zone_chart

df = statcast(start_dt="2025-03-01", end_dt="2025-10-31")
df_pitcher = df[(df["pitcher"] == 808967) & (df["game_type"] == "R")]  # mlbam_id: Yoshinobu Yamamoto

pitch_types = df_pitcher["pitch_type"].value_counts().index[:4]
fig, axs = plt.subplots(1, len(pitch_types), figsize=(5 * len(pitch_types), 5))
for ax, pt in zip(axs, pitch_types):
    pitch_zone_chart(ax, df_pitcher[df_pitcher["pitch_type"] == pt], title=f"Yamamoto 2025 - {pt}")
plt.show()
```

The strike zone is automatically sized from per-pitch Hawk-Eye measurements (`sz_top`/`sz_bot`) in the Statcast data, reflecting each batter's actual stance.

## Requirements

- Python 3.9+
- matplotlib >= 3.5
- numpy >= 1.21
- pandas >= 1.3
- seaborn >= 0.11

## Related

- [savant-extras](https://github.com/yasumorishima/savant-extras) — Statcast bat tracking data fetcher
- [pybaseball](https://github.com/jldbc/pybaseball) — Statcast data access

## License

MIT
