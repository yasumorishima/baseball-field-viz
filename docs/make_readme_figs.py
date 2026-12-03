"""Draw the README figures with this library's own functions.

Data: public Baseball Savant Statcast search (regular season 2025), downloaded
at run time into a cache directory outside the repository (never committed).
Every number in a title or label is computed from that data.

    pip install -e . pillow
    python docs/make_readme_figs.py            # writes docs/images/*.png, *.gif
"""
import io
import os
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from baseball_field_viz import draw_field, pitch_zone_chart, spraychart, transform_coords  # noqa: E402

plt.rcParams["font.family"] = "WenQuanYi Zen Hei"  # apt install fonts-wqy-zenhei
plt.rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parent / "images"
CACHE = Path(os.environ.get("FIELDVIZ_CACHE", Path.home() / ".cache" / "baseball-field-viz-readme"))
OHTANI, YAMAMOTO = 660271, 808967
EVENT_JA = {"home_run": "本塁打", "triple": "三塁打", "double": "二塁打", "single": "単打", "other": "アウトなど"}


def savant(player_type, player_id):
    """Regular-season 2025 pitches for one player (Savant CSV, cached)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{player_type}_{player_id}_2025.csv"
    if not path.exists():
        q = {
            "all": "true", "type": "details", "player_type": player_type,
            f"{'batters' if player_type == 'batter' else 'pitchers'}_lookup[]": player_id,
            "hfSea": "2025|", "hfGT": "R|",
            "game_date_gt": "2025-03-01", "game_date_lt": "2025-11-30",
        }
        req = Request("https://baseballsavant.mlb.com/statcast_search/csv?" + urlencode(q),
                      headers={"User-Agent": "baseball-field-viz-readme-figures"})
        path.write_bytes(urlopen(req, timeout=120).read())
    df = pd.read_csv(path)
    # Savant ignores unknown parameters and may return other seasons: check what came back.
    assert (df["game_year"] == 2025).all() and (df["game_type"] == "R").all(), "not 2025 regular season"
    key = "batter" if player_type == "batter" else "pitcher"
    assert (df[key] == player_id).all(), "wrong player"
    return df


PITCH_JA = {"4-Seam Fastball": "ストレート", "Split-Finger": "スプリット", "Curveball": "カーブ",
            "Cutter": "カットボール", "Slider": "スライダー", "Sinker": "シンカー", "Sweeper": "スイーパー"}


def ja_legend(ax, fontsize=10):
    """Re-label spraychart's legend ("home_run (55)" -> "本塁打 (55)") and move it off the outfield."""
    handles, labels = ax.get_legend_handles_labels()
    labels = [f"{EVENT_JA.get(lb.split(' ', 1)[0], lb.split(' ', 1)[0])} {lb.split(' ', 1)[1]}" for lb in labels]
    ax.legend(handles, labels, loc="lower left", fontsize=fontsize, framealpha=0.85)


def fig_spray(bat):
    bb = bat[bat["hc_x"].notna() & bat["hc_y"].notna()]
    hr = int((bb["events"] == "home_run").sum())
    hr_right = int(((bb["events"] == "home_run") & (transform_coords(bb)["x"] > 0)).sum())
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.9))
    spraychart(axs[0], bb, color_by="events")
    ja_legend(axs[0])
    axs[0].set_title(f"打球 {len(bb)} 本の行き先（色＝結果）", fontsize=14)
    t = transform_coords(bb)
    hits = t[t["events"].isin(["home_run", "triple", "double", "single"])]
    draw_field(axs[1])
    sns.kdeplot(data=hits, x="x", y="y", ax=axs[1], cmap="Reds", fill=True, alpha=0.6)
    axs[1].set_xlim(-350, 350)
    axs[1].set_ylim(-50, 420)
    axs[1].set_title(f"ヒット {len(hits)} 本が集まる場所（濃いほど多い）", fontsize=14)
    for ax in axs:
        ax.set_xlabel("左右（フィート）")
        ax.set_ylabel("本塁からの距離（フィート）")
    fig.suptitle(f"大谷翔平 2025 レギュラーシーズン：本塁打 {hr} 本のうち {hr_right} 本がライト方向", fontsize=16)
    fig.text(0.99, 0.01, "Data: Baseball Savant (MLBAM)", ha="right", fontsize=9, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(OUT / "spray_ohtani_2025.png", dpi=110)
    plt.close(fig)


def gif_season(bat):
    bb = bat[bat["hc_x"].notna() & bat["hc_y"].notna()].copy()
    bb["month"] = pd.to_datetime(bb["game_date"]).dt.month
    months = sorted(bb["month"].unique())
    frames = []
    for m in months:
        sub = bb[bb["month"] <= m]
        hr = int((sub["events"] == "home_run").sum())
        fig, ax = plt.subplots(figsize=(6.4, 5.6))
        spraychart(ax, sub, color_by="events")
        ja_legend(ax, fontsize=9)
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.set_title(f"大谷翔平 2025：{m}月末までの打球 {len(sub)} 本\n本塁打 {hr} 本", fontsize=14)
        fig.text(0.99, 0.01, "Data: Baseball Savant (MLBAM)", ha="right", fontsize=8, color="gray")
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, dpi=80)
        plt.close(fig)
        frames.append(Image.open(buf).convert("RGB").quantize(colors=64))
    durations = [900] * (len(frames) - 1) + [3000]
    frames[0].save(OUT / "spray_season_2025.gif", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=True)


def fig_zone(pit):
    name = pit["player_name"].iloc[0]
    top = pit["pitch_name"].value_counts().head(3)
    fig, axs = plt.subplots(1, 3, figsize=(13, 6.2))
    for ax, (pt, n) in zip(axs, top.items()):
        pitch_zone_chart(ax, pit[pit["pitch_name"] == pt], title=f"{PITCH_JA.get(pt, pt)}（{pt}、{n} 球）")
        ax.set_xlabel("左右（フィート、捕手から見て）")
        ax.set_ylabel("高さ（フィート）")
    fig.suptitle(f"山本由伸（{name}）2025：球種ごとに投げる場所が違う（四角＝ストライクゾーン）", fontsize=15)
    fig.text(0.01, 0.01, "Data: Baseball Savant (MLBAM)", ha="left", fontsize=9, color="gray")
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    fig.savefig(OUT / "zone_yamamoto_2025.png", dpi=100)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    bat = savant("batter", OHTANI)
    bat = bat[bat["events"].notna()]  # one row per plate appearance's final pitch
    fig_spray(bat)
    gif_season(bat)
    fig_zone(savant("pitcher", YAMAMOTO))
    for p in sorted(OUT.iterdir()):
        print(p.name, p.stat().st_size)
