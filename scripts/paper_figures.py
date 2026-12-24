"""Draw the white paper's figures from the results of ``paper_runs.py`` and ``paper_speed.py``.

    python scripts/paper_figures.py <folder with the 60 demo photos> --runs paper-runs

Each figure is an SVG next to the paper.  It needs matplotlib.  Some numbers are written in this
file: the tests on the Unsplash Lite Dataset, whose photos may not be published, and a few numbers
from inside RAM++.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Arc, FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image, ImageOps

INK, MUTED, NAVY, GOLD = "#1b2733", "#5c6b7a", "#1f3a5f", "#b9770e"
GREY, ORANGE, BLUE = "#a8b3bf", "#c2570c", "#2b62a9"
PALE, HAIR = "#eef3f9", "#c9d3dd"
WIDTH = 6.93  # the text width of the page, in inches
BLUES = LinearSegmentedColormap.from_list("blues", ["#f4f8fc", "#9dbfe3", BLUE])

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8,
        "axes.titlesize": 8.5,
        "axes.titleweight": "bold",
        "axes.titlecolor": NAVY,
        "axes.titlelocation": "left",
        "axes.labelcolor": INK,
        "axes.edgecolor": "#9aa7b4",
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "legend.frameon": False,
        "legend.fontsize": 8,
        "lines.linewidth": 1.8,
        "svg.hashsalt": "pypensieve",
        "image.composite_image": False,  # keep every photo as its own small picture
    }
)

SNOW_BIKE = "man-riding-a-bicycle-in-a-snowstorm.jpg"
BOULDER = "boulder-in-snowy-mountains.jpg"
BICYCLE = "bicycle-02.jpg"
CAT = "cat-sleeping-curled-up.jpg"
DOG_WATER = "golden-retriever-shaking-off-water.jpg"
RED_CAR = "red-smart-car-side-view-driveway.jpg"
COFFEE = "coffee-cup-on-modern-table.jpg"
CITY = "hong-kong-skyscrapers-in-a-night-of.jpg"
SUNSET = "juan-griego-sunset.jpg"
PALM = "palm-tree-in-key-west-florida.jpg"


# The similarity of 4,000 random pairs of photos, counted in 80 equal steps from -1 to 1.  The
# first number is the step where the counts start.
RAW_PAIRS = (75, (1, 66, 1008, 2490, 435))
CENTRED_PAIRS = (17, (
    2, 3, 4, 9, 9, 26, 26, 64, 78, 82, 87, 116, 116, 139, 134, 134, 172, 180, 169, 144, 161, 148,
    138, 161, 146, 143, 122, 136, 115, 132, 83, 113, 68, 69, 75, 62, 70, 54, 37, 33, 42, 29, 30, 30,
    19, 19, 11, 7, 8, 11, 9, 7, 8, 2, 6, 0, 2,
))  # fmt: skip
# Numbers from one block of 32 between two layers of RAM++, and the steps of the two rulers.
BETWEEN_LAYERS = (0.001, 0.002, 0.010, 0.013, 0.025, 0.051, 0.080)
COARSE, FINE = 0.01284, 0.00280


class Demo:
    """The 60 demo photos and what Pensieve computed for them."""

    def __init__(self, photos, runs):
        self.photos, self.runs = photos, runs
        data = np.load(runs / "demo.npz")
        self.files = list(data["files"])
        self.tags = list(data["tags"])
        self.scores = data["scores"].astype(float)
        self.vectors = data["vectors"].astype(float)
        self.limits, self.pixels, self.data = data["limits"], data["pixels"], data
        self.captions = list(data["captions"])
        self.speed = json.loads((runs / "speed.json").read_text())["sizes"]

    def closeness(self, caption):
        return self.vectors @ self.data["caption_vectors"][self.captions.index(caption)]

    def together(self, caption):
        found = self.data[f"caption_tags_{self.captions.index(caption)}"]
        return np.exp(np.log(self.scores[:, found].clip(1e-6)).mean(axis=1))

    def order(self, caption):
        """The app's own order, best first."""
        return self.data[f"caption_order_{self.captions.index(caption)}"]

    def likeness(self, number):
        centred = self.scores - self.scores.mean(axis=0)
        centred /= np.linalg.norm(centred, axis=1, keepdims=True)
        return centred @ centred[number]

    def picture(self, name, shape=(4, 3), pixels=300):
        """A photo, cut to a shape around its middle."""
        name = name if isinstance(name, str) else self.files[name]
        photo = ImageOps.exif_transpose(Image.open(self.photos / name)).convert("RGB")
        size = (pixels, round(pixels * shape[1] / shape[0]))
        return np.asarray(ImageOps.fit(photo, size, Image.Resampling.LANCZOS))


def standard(values):
    return (values - values.mean()) / values.std()


def as_jpeg(match):
    """Photos are much smaller as JPEG, and nobody sees the difference."""
    picture = Image.open(io.BytesIO(base64.b64decode(re.sub(r"\s", "", match[1])))).convert("RGB")
    if min(picture.size) < 60:
        return match[0]
    file = io.BytesIO()
    picture.save(file, "JPEG", quality=86)
    return f"data:image/jpeg;base64,{base64.b64encode(file.getvalue()).decode()}"


def save(fig, out, name):
    file = io.StringIO()
    fig.savefig(file, format="svg", metadata={"Date": None}, facecolor="white")
    plt.close(fig)
    text = re.sub(r"data:image/png;base64,([^\"]+)", as_jpeg, file.getvalue())
    (out / f"{name}.svg").write_text(text, encoding="utf-8")


def canvas(height, width=WIDTH):
    """An empty drawing, measured in inches from the bottom left."""
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, width), ylim=(0, height))
    ax.axis("off")
    return fig, ax


def place(ax, picture, x, y, width, edge=None):
    height = width * picture.shape[0] / picture.shape[1]
    ax.imshow(picture, extent=(x, x + width, y, y + height), interpolation="none", zorder=3)
    if edge:
        ax.add_patch(Rectangle((x, y), width, height, fill=False, ec=edge, lw=1.8, zorder=4))
    ax.set(xlim=ax.get_xlim(), ylim=ax.get_ylim())
    return height


def box(ax, x, y, width, height, face=PALE, edge=BLUE, lw=0.8, radius=0.05, zorder=1):
    shape = f"round,pad=0,rounding_size={radius}"
    ax.add_patch(
        FancyBboxPatch(
            (x, y), width, height, boxstyle=shape, fc=face, ec=edge, lw=lw, zorder=zorder
        )
    )


def arrow(ax, start, end, color=MUTED, lw=1.1, **more):
    style = {"arrowstyle": "-|>", "mutation_scale": 8, "shrinkA": 0, "shrinkB": 0, "zorder": 2}
    ax.add_patch(FancyArrowPatch(start, end, color=color, lw=lw, **(style | more)))


def say(ax, x, y, text, size=8, color=INK, ha="center", va="center", **more):
    return ax.text(x, y, text, fontsize=size, color=color, ha=ha, va=va, zorder=5, **more)


# --- the figures, in the order of the paper ---------------------------------------------------


def idea(demo, out):
    fig, ax = canvas(2.75)
    box(ax, 0.05, 1.02, 1.95, 1.68)
    say(ax, 1.02, 2.57, "Your photos", weight="bold", color=NAVY)
    shown = (CAT, RED_CAR, SNOW_BIKE, SUNSET, DOG_WATER, COFFEE, PALM, CITY, BICYCLE)
    for i, name in enumerate(shown):
        place(ax, demo.picture(name, pixels=160), 0.14 + 0.6 * (i % 3), 2.0 - 0.45 * (i // 3), 0.57)
    box(ax, 0.05, 0.08, 1.95, 0.78)
    say(ax, 1.02, 0.68, "What you remember", weight="bold", color=NAVY)
    say(ax, 1.02, 0.42, "“a bicycle in the snow”", size=9, style="italic", color=INK)
    say(ax, 1.02, 0.21, "or a photo of something similar", size=7, color=MUTED)

    box(ax, 2.62, 0.72, 1.42, 1.32, face=NAVY, edge=NAVY)
    say(ax, 3.33, 1.68, "Pensieve", size=11, weight="bold", color="white")
    say(ax, 3.33, 1.36, "two models look at\neach photo once", size=7.5, color="#d5e0ee")
    say(ax, 3.33, 0.98, "all on your computer", size=7.5, color="#f3c9a5")
    arrow(ax, (2.05, 1.72), (2.58, 1.52))
    arrow(ax, (2.05, 0.5), (2.58, 1.02))

    column, width = 4.65, 2.23
    for y in (1.88, 0.98, 0.08):
        box(ax, column, y, width, 0.8)
        arrow(ax, (4.08, 1.38), (column - 0.04, y + 0.4))
    say(ax, column + 0.1, 2.52, "Browse by date and tag", weight="bold", color=NAVY, ha="left")
    x = column + 0.1
    for text, w in (("2019", 0.42), ("July", 0.38), ("dog", 0.36), ("snow", 0.42)):
        box(ax, x, 2.03, w, 0.24, face="white", edge=GREY, radius=0.1)
        say(ax, x + w / 2, 2.145, text, size=7.5)
        x += w + 0.07
    say(ax, column + 0.1, 1.62, "Search with words", weight="bold", color=NAVY, ha="left")
    say(ax, column + 0.1, 1.26, "the photo you\nwere thinking of", size=7.5, ha="left")
    place(ax, demo.picture(SNOW_BIKE), column + 1.28, 1.05, 0.88)
    say(ax, column + 0.1, 0.72, "Search with a photo", weight="bold", color=NAVY, ha="left")
    order = np.argsort(-demo.likeness(demo.files.index(CAT)), kind="stable")[1:4]
    for i, number in enumerate(order):
        place(ax, demo.picture(int(number), pixels=160), column + 0.1 + 0.69 * i, 0.13, 0.65)
    save(fig, out, "idea")


def pixels(demo, out):
    """A photo as the models get it: a grid of numbers."""
    photo = ImageOps.exif_transpose(Image.open(demo.photos / CAT)).convert("RGB")
    small = np.asarray(photo.resize((384, 384), Image.Resampling.BILINEAR))
    left, top, n = 206, 226, 8
    patch = small[top : top + n, left : left + n]
    fig, ax = canvas(2.3)
    size = 1.9
    place(ax, small, 0.05, 0.05, size)
    scale = size / 384
    x, y = 0.05 + left * scale, 0.05 + size - (top + n) * scale
    ax.add_patch(Rectangle((x, y), n * scale, n * scale, fc="none", ec=ORANGE, lw=1.2, zorder=6))
    for column, numbers in ((2.55, False), (5.0, True)):
        cell = size / n
        for i in range(n):
            for j in range(n):
                color = "white" if numbers else patch[i, j] / 255
                at = (column + j * cell, 0.05 + size - (i + 1) * cell)
                edge = HAIR if numbers else color
                ax.add_patch(Rectangle(at, cell, cell, fc=color, ec=edge, lw=0.4, zorder=3))
                if numbers:
                    say(ax, at[0] + cell / 2, at[1] + cell / 2, str(patch[i, j, 0]), size=6.6)
        ax.add_patch(Rectangle((column, 0.05), size, size, fc="none", ec=ORANGE, lw=1.4, zorder=6))
    for x, text in (
        (0.05, "384 × 384 pixels"),
        (2.55, "64 of them, enlarged"),
        (5.0, "How red each one is, 0 to 255"),
    ):
        say(ax, x, 2.12, text, ha="left", size=8.5, weight="bold", color=NAVY)
    arrow(ax, (0.05 + (left + n) * scale + 0.04, y + 0.02), (2.5, 1.0), color=ORANGE, zorder=6)
    arrow(ax, (4.5, 1.0), (4.95, 1.0), color=ORANGE)
    save(fig, out, "pixels")


def neighbours(demo, out):
    """The nearest photos by colour, and by what they show."""
    query = demo.files.index(CAT)
    flat = demo.pixels.reshape(len(demo.pixels), -1)
    by_pixel = np.argsort(np.linalg.norm(flat - flat[query], axis=1), kind="stable")[1:5]
    by_content = np.argsort(-demo.likeness(query), kind="stable")[1:5]
    fig, ax = canvas(2.42)
    say(ax, 0.05, 2.3, "The example", ha="left", size=8.5, weight="bold", color=NAVY)
    place(ax, demo.picture(CAT, (3, 4)), 0.05, 0.25, 1.42)
    for y, title, found in (
        (1.36, "Closest in colour, pixel by pixel", by_pixel),
        (0.08, "Closest in content, with Pensieve", by_content),
    ):
        say(ax, 1.95, y + 0.94, title, ha="left", size=8.5, weight="bold", color=NAVY)
        for i, number in enumerate(found):
            place(ax, demo.picture(int(number)), 1.95 + 1.25 * i, y - 0.05, 1.18)
    save(fig, out, "neighbours")


def tags(demo, out):
    number = demo.files.index(SNOW_BIKE)
    scores = demo.scores[number]
    order = np.argsort(-scores, kind="stable")[:14][::-1]
    fig = plt.figure(figsize=(WIDTH, 2.95))
    ax = fig.add_axes([0, 0.34, 0.28, 0.6])
    ax.imshow(demo.picture(SNOW_BIKE, pixels=420), interpolation="none")
    ax.set_anchor("N")
    ax.axis("off")
    ax = fig.add_axes([0.405, 0.23, 0.27, 0.69])
    kept = scores[order] > demo.limits[order]
    colors = [BLUE if k else GREY for k in kept]
    ax.barh(range(14), scores[order], height=0.62, color=colors)
    for y, tag in enumerate(order):
        ax.plot([demo.limits[tag]] * 2, [y - 0.42, y + 0.42], color=INK, lw=1.4)
    ax.set_yticks(range(14), [demo.tags[t] for t in order])
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.set(xlim=(0, 1.02), xlabel="score", xticks=(0, 0.5, 1))
    ax.set_title("The 14 highest scores")
    for x, color, text in ((0.405, BLUE, "shown as a tag"), (0.56, GREY, "below its limit")):
        fig.patches.append(
            Rectangle((x, 0.02), 0.014, 0.034, fc=color, ec="none", transform=fig.transFigure)
        )
        fig.text(x + 0.02, 0.036, text, fontsize=7.5, color=INK, va="center")
    fig.lines.append(
        plt.Line2D([0.71, 0.71], [0.012, 0.062], color=INK, lw=1.4, transform=fig.transFigure)
    )
    fig.text(0.72, 0.036, "limit of this tag", fontsize=7.5, color=INK, va="center")
    ax = fig.add_axes([0.765, 0.23, 0.22, 0.69])
    ax.hist(scores, bins=np.linspace(0, 1, 41), color=BLUE, rwidth=0.86)
    ax.set(xlim=(0, 1), xlabel="score", yticks=(0, 200, 400, 600), xticks=(0, 0.5, 1))
    ax.set_title("All 4,585 scores")
    ax.annotate(
        "the 11 tags\nare in here",
        (0.86, 12),
        (0.8, 230),
        ha="center",
        fontsize=7.5,
        color=INK,
        arrowprops={"arrowstyle": "-|>", "color": MUTED, "lw": 0.9},
    )
    save(fig, out, "tags")


def clip(demo, out):
    """Angles between a caption and photos, and a table of closeness."""
    fig = plt.figure(figsize=(WIDTH, 2.95))
    ax = fig.add_axes([0, 0.04, 0.37, 0.86])
    ax.set(xlim=(-0.12, 1.42), ylim=(-0.32, 1.42), aspect="equal")
    ax.axis("off")
    fig.text(0.0, 0.955, "The real angles", fontsize=8.5, weight="bold", color=NAVY, va="center")
    near = demo.closeness("a sleeping cat")
    ax.annotate("", (0, 1.05), (0, 0), arrowprops={"arrowstyle": "-|>", "color": ORANGE, "lw": 2})
    ax.text(-0.03, 1.13, "“a sleeping cat”", fontsize=8, color=INK, ha="left", va="center")
    for name, radius, at in ((CAT, 0.3, (1.05, 0.33)), (SNOW_BIKE, 0.52, (1.05, -0.05))):
        cosine = near[demo.files.index(name)]
        angle = np.degrees(np.arccos(cosine))
        tip = (1.02 * np.sin(np.radians(angle)), 1.02 * np.cos(np.radians(angle)))
        ax.annotate("", tip, (0, 0), arrowprops={"arrowstyle": "-|>", "color": BLUE, "lw": 2})
        ax.add_patch(Arc((0, 0), 2 * radius, 2 * radius, theta1=90 - angle, theta2=90, color=MUTED))
        middle = np.radians(angle * 0.52)
        spot = ((radius + 0.09) * np.sin(middle), (radius + 0.09) * np.cos(middle))
        ax.text(*spot, f"{angle:.0f}°", fontsize=8, color=INK, ha="center", va="center")
        picture = demo.picture(name)
        ax.imshow(picture, extent=(at[0], at[0] + 0.36, at[1], at[1] + 0.27), interpolation="none")
    ax.set(xlim=(-0.05, 1.44), ylim=(-0.12, 1.25))

    captions = (
        ("a sleeping cat", CAT),
        ("a dog in the water", DOG_WATER),
        ("a red car", RED_CAR),
        ("a cup of coffee", COFFEE),
        ("a bicycle in the snow", SNOW_BIKE),
        ("city skyline at night", CITY),
    )
    columns = [demo.files.index(name) for _, name in captions]
    table = np.array([demo.closeness(caption)[columns] for caption, _ in captions])
    ax = fig.add_axes([0.545, 0.02, 0.455, 0.66])
    ax.imshow(table, cmap=BLUES, vmin=0.1, vmax=0.32, aspect="auto", interpolation="nearest")
    for i, row in enumerate(table):
        for j, value in enumerate(row):
            best = i == j
            ax.text(
                j,
                i,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if best else INK,
                weight="bold" if best else "normal",
            )
    ax.set_xticks(np.arange(5) + 0.5, minor=True)
    ax.set_yticks(np.arange(5) + 0.5, minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", length=0)
    ax.set_xticks([])
    ax.set_yticks(range(6), [caption for caption, _ in captions], color=INK)
    ax.spines[:].set_visible(False)
    fig.text(
        0.545, 0.955, "Closeness of 6 captions and 6 photos", fontsize=8.5, weight="bold",
        color=NAVY, va="center",
    )  # fmt: skip
    for j, number in enumerate(columns):
        small = fig.add_axes([0.547 + 0.0758 * j, 0.7, 0.0715, 0.2])
        small.imshow(demo.picture(number, (1, 1), 160), interpolation="none")
        small.axis("off")
    save(fig, out, "clip")


def steps(demo, out):
    """The whole calculation for one caption and five photos."""
    caption = "a bicycle in the snow"
    words = [demo.tags.index("bicycle"), demo.tags.index("snow")]
    both, close = demo.together(caption), demo.closeness(caption)
    total = (standard(both) + standard(close)) / 2
    order = np.argsort(-total, kind="stable")
    assert (order == demo.order(caption)).all(), "not the order of the app"
    rows = [*order[:4], demo.files.index(CAT)]
    fig, ax = canvas(3.62)
    x = (0.08, 1.38, 1.98, 2.78, 3.62, 4.55, 5.35, 6.35)
    top = 3.14
    say(ax, 1.68, 3.5, "tag scores", size=7.5, color=MUTED)
    say(ax, 4.95, 3.5, "caption against photo", size=7.5, color=MUTED)
    ax.plot([1.18, 2.18], [3.4, 3.4], color=HAIR, lw=0.8)
    ax.plot([4.25, 5.7], [3.4, 3.4], color=HAIR, lw=0.8)
    heads = ("", "bicycle", "snow", "together", "standard", "closeness", "standard", "total")
    for at, head in zip(x, heads, strict=True):
        say(ax, at, 3.24, head, weight="bold", color=NAVY)
    ax.plot([0, WIDTH], [top - 0.03] * 2, color=NAVY, lw=0.8)
    for i, number in enumerate(rows):
        y = top - 0.33 - 0.62 * i
        place(ax, demo.picture(int(number)), x[0], y - 0.27, 0.72)
        values = (
            f"{demo.scores[number, words[0]]:.2f}",
            f"{demo.scores[number, words[1]]:.2f}",
            f"{both[number]:.2f}",
            f"{standard(both)[number]:+.1f}",
            f"{close[number]:.2f}",
            f"{standard(close)[number]:+.1f}",
            f"{total[number]:+.1f}",
        )
        for at, value in zip(x[1:], values, strict=True):
            last = at == x[-1]
            value = value.replace("-", "−")
            say(ax, at, y, value, size=10 if last else 9, weight="bold" if last else "normal")
        place_number = int(np.flatnonzero(order == number)[0]) + 1
        say(ax, 6.72, y, f"#{place_number}", size=7.5, color=MUTED)
        ax.plot([0, WIDTH], [y - 0.31] * 2, color=HAIR, lw=0.5)
    save(fig, out, "steps")


def scales(demo, out):
    """Two kinds of scores, before and after they get the same scale."""
    caption = "a bicycle in the snow"
    both, close = demo.together(caption), demo.closeness(caption)
    fig = plt.figure(figsize=(WIDTH, 2.75))
    ax = fig.add_axes([0.12, 0.16, 0.36, 0.72])
    rng = np.random.default_rng(1)
    for y, values, color in ((1, both, BLUE), (0, close, ORANGE)):
        spread = y + rng.uniform(-0.17, 0.17, len(values))
        ax.plot(values, spread, "o", ms=4.5, mew=0.5, mec="white", color=color, alpha=0.85)
    ax.set(xlim=(0, 1.04), ylim=(-0.5, 1.5), xlabel="value")
    ax.set_yticks([1, 0], ["tags\ntogether", "closeness"], color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Before: two different scales")

    ax = fig.add_axes([0.575, 0.16, 0.415, 0.72])
    a, b = standard(both), standard(close)
    for total in (0, 2, 4):
        ax.plot([2 * total + 3, 2 * total - 7], [-3, 7], color=HAIR, lw=0.8, zorder=1)
    paper = {"fc": "white", "ec": "none", "pad": 1}
    for total, spot in ((0, (1.75, -1.75)), (2, (5.85, -1.75)), (4, (5.85, 2.25))):
        ax.text(
            *spot, f"total {total}", fontsize=7, color=MUTED, ha="right", va="center", bbox=paper
        )
    ax.plot(a, b, "o", ms=5, mew=0.6, mec="white", color=BLUE, zorder=3)
    for name, spot in ((SNOW_BIKE, (2.75, 3.3)), (BICYCLE, (-0.35, 3.45)), (BOULDER, (3.3, 0.95))):
        i = demo.files.index(name)
        width = 1.55
        height = width * 0.75 * (7.5 / 8.2) * (0.415 * WIDTH) / (0.72 * 2.75)
        ax.imshow(
            demo.picture(name, pixels=200),
            extent=(spot[0], spot[0] + width, spot[1], spot[1] + height),
            interpolation="none",
            aspect="auto",
            zorder=2,
        )
        near = (np.clip(a[i], spot[0], spot[0] + width), np.clip(b[i], spot[1], spot[1] + height))
        ax.plot([a[i], near[0]], [b[i], near[1]], color=MUTED, lw=0.8, zorder=1)
    ax.set(xlim=(-2.2, 6), ylim=(-2.2, 5.3))
    ax.set(xlabel="tags together, standard units", ylabel="closeness, standard units")
    ax.set_title("After: the same scale, so they can be added")
    save(fig, out, "scales")


def captions_test(demo, out):
    """Results on the Unsplash Lite Dataset, 1,998 photos: 500 captions each."""
    fig = plt.figure(figsize=(WIDTH, 2.05))
    ax = fig.add_axes([0.105, 0.2, 0.375, 0.66])
    names, found = ("Tags only", "CLIP only", "Both, half and half"), (53.8, 59.8, 64.2)
    ax.barh((2, 1, 0), found, height=0.5, color=(GREY, GREY, ORANGE))
    for y, value in zip((2, 1, 0), found, strict=True):
        ax.text(value + 1.2, y, f"{value:.0f}%", va="center", color=INK, weight="bold")
    ax.set_yticks((2, 1, 0), [name.replace(", ", ",\n") for name in names], color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set(xlim=(0, 80), xticks=(0, 20, 40, 60, 80), xlabel="right photo in the top 10, %")
    ax.set_title("500 captions")
    ax = fig.add_axes([0.575, 0.2, 0.385, 0.66])
    share = np.linspace(0, 100, 11)
    tuned = (55.2, 58.8, 62.6, 65.8, 66.0, 67.6, 66.6, 64.4, 64.4, 62.8, 60.2)
    ax.plot(share, tuned, color=BLUE)
    ax.plot(50, 67.6, "o", ms=8, color=ORANGE, mec="white", mew=1.4, zorder=3)
    ax.annotate(
        "half and half, 68%", (50, 67.6), (0, 8), textcoords="offset points", ha="center", color=INK
    )
    ax.set(xlim=(0, 100), ylim=(0, 80), yticks=(0, 20, 40, 60, 80))
    ax.set_xticks((0, 25, 50, 75, 100), ("tags\nonly", "", "", "", "CLIP\nonly"))
    ax.set_title("500 others: how much should CLIP count?")
    ax.set_ylabel("in the top 10, %")
    save(fig, out, "captions-test")


def centring(demo, out):
    """How alike two random photos look, before and after the usual scores are taken away."""
    fig = plt.figure(figsize=(WIDTH, 1.75))
    charts = (
        (RAW_PAIRS, GREY, "Raw scores: all pairs look alike"),
        (CENTRED_PAIRS, BLUE, "Usual scores taken away"),
    )
    for i, ((first, counts), color, title) in enumerate(charts):
        ax = fig.add_axes([0.02 + 0.51 * i, 0.27, 0.45, 0.6])
        middle = -1 + 0.025 * (first + 0.5 + np.arange(len(counts)))
        ax.bar(middle, counts, width=0.0225, color=color)
        ax.set(
            xlim=(-1, 1.02),
            yticks=[],
            xticks=(-1, -0.5, 0, 0.5, 1),
            xlabel="similarity of two random photos",
        )
        ax.spines["left"].set_visible(False)
        ax.set_title(title)
    save(fig, out, "centring")


def examples(demo, out):
    fig, ax = canvas(3.27)
    say(ax, 0.05, 3.17, "The example", ha="left", size=8.5, weight="bold", color=NAVY)
    say(ax, 1.75, 3.17, "The four closest photos", ha="left", size=8.5, weight="bold", color=NAVY)
    for row, name in enumerate((SUNSET, CITY, SNOW_BIKE)):
        number, y = demo.files.index(name), 2.21 - 1.02 * row
        place(ax, demo.picture(name, (3, 2)), 0.05, y, 1.2, edge=ORANGE)
        likeness = demo.likeness(number)
        order = np.argsort(-likeness, kind="stable")
        assert (order == demo.data["photo_orders"][number]).all(), "not the order of the app"
        for i, other in enumerate(order[1:5]):
            x = 1.75 + 1.3 * i
            place(ax, demo.picture(int(other), (3, 2)), x, y, 1.2)
            say(ax, x + 1.2, y - 0.09, f"{likeness[other]:.2f}", size=8, ha="right")
    save(fig, out, "examples")


def rounding(demo, out):
    """Two rulers for the same numbers, and the errors measured inside the model."""
    low, high = -0.0055, 0.088
    fig = plt.figure(figsize=(WIDTH, 2.75))
    ax = fig.add_axes([0.0, 0.02, 0.6, 0.89])
    ax.set(xlim=(low, high), ylim=(-0.4, 3.0))
    ax.axis("off")
    ax.set_title("The same seven numbers on two rulers")
    ax.plot([0.0008], [2.72], "o", ms=5, color=BLUE, mec="white", mew=0.6)
    ax.text(0.0028, 2.72, "the number", fontsize=7.5, color=MUTED, va="center")
    ax.plot([0.021, 0.0235], [2.84, 2.6], color=ORANGE, lw=1.1)
    ax.text(0.0255, 2.72, "where it is rounded to", fontsize=7.5, color=MUTED, va="center")
    shown = np.array(BETWEEN_LAYERS)
    for y, step, text in (
        (1.5, COARSE, "One ruler for the whole list: marks 0.0128 apart"),
        (0.0, FINE, "A new ruler for every 32 numbers: marks 0.0028 apart"),
    ):
        marks = np.arange(0, high, step)
        ax.plot([low, high], [y, y], color=MUTED, lw=0.8)
        ax.vlines(marks, y - 0.13, y, color=INK, lw=0.8)
        rounded = np.round(shown / step) * step
        for value, mark in zip(shown, rounded, strict=True):
            ax.plot([value, mark], [y + 0.36, y + 0.03], color=ORANGE, lw=1.1)
        ax.plot(shown, np.full(len(shown), y + 0.4), "o", ms=5, color=BLUE, mec="white", mew=0.6)
        ax.text(0.0, y + 0.74, text, color=INK, ha="left", va="center")
    for mark, text in ((0, "two on\none mark"), (COARSE, "two on\none mark")):
        ax.text(mark, 1.17, text, ha="center", va="center", color=MUTED, fontsize=6.6)
    ax.text(0, -0.28, "0", ha="center", va="center", color=MUTED)
    ax.text(0.08, -0.28, "0.08", ha="center", va="center", color=MUTED)
    ax = fig.add_axes([0.765, 0.17, 0.225, 0.74])
    y = np.array([3.2, 2.5, 0.9, 0.2])
    ax.barh(y, (2.53, 0.70, 0.86, 0.55), height=0.52, color=(GREY, ORANGE, GREY, ORANGE))
    for at, value in zip(y, (2.53, 0.70, 0.86, 0.55), strict=True):
        ax.text(value + 0.07, at, f"{value:.1f}%", va="center", color=INK)
    ax.set_yticks(y, ("one ruler", "every 32", "one per column", "every 32"), color=INK)
    ax.tick_params(axis="y", length=0)
    ax.text(0.05, 3.85, "numbers between layers", color=MUTED, va="center", fontsize=7.5)
    ax.text(0.05, 1.55, "the model's own weights", color=MUTED, va="center", fontsize=7.5)
    ax.set(xlim=(0, 3), ylim=(-0.2, 4.1), xlabel="typical error, %", xticks=(0, 1, 2, 3))
    ax.set_title("Typical error inside RAM++", x=-0.42)
    save(fig, out, "rounding")


def layout(demo, out):
    """The same scores, written to disk photo by photo or tag by tag."""
    fig, ax = canvas(2.45)
    names = ("beach", "bicycle", "dog", "snow", "tree")
    cell, rows = 0.25, 5
    for left, title, by_tag in (
        (0.95, "In the database: photo by photo", False),
        (4.55, "In the search copy: tag by tag", True),
    ):
        say(ax, left - 0.72, 2.33, title, ha="left", size=8.5, weight="bold", color=NAVY)
        across = [f"photo {i}" for i in range(1, 6)] if by_tag else names
        down = names if by_tag else [f"photo {i}" for i in range(1, 6)]
        for i in range(rows):
            y = 1.65 - cell * i
            say(ax, left - 0.06, y + cell / 2, down[i], size=7, ha="right")
            for j in range(5):
                wanted = (names[i] if by_tag else names[j]) in ("bicycle", "snow")
                at = (left + 0.33 * j, y)
                color = ORANGE if wanted else "#dfe6ee"
                ax.add_patch(Rectangle(at, 0.33, cell, fc=color, ec="white", lw=1.2, zorder=2))
        for j, name in enumerate(across):
            say(ax, left + 0.33 * j + 0.165, 1.99, name, size=6.4, color=MUTED)
        say(ax, left - 0.72, 0.2, "on disk", size=7, color=MUTED, ha="left")
        for k in range(25):
            i, j = divmod(k, 5)
            wanted = (names[i] if by_tag else names[j]) in ("bicycle", "snow")
            color = ORANGE if wanted else "#dfe6ee"
            at = (left - 0.3 + 0.1 * k, 0.1)
            ax.add_patch(Rectangle(at, 0.1, 0.2, fc=color, ec="white", lw=0.8, zorder=2))
    save(fig, out, "layout")


def speed(demo, out):
    photos = np.array([row["photos"] for row in demo.speed]) / 1000
    get = lambda key: np.array([row[key] for row in demo.speed])  # noqa: E731
    fig = plt.figure(figsize=(WIDTH, 2.2))
    a = fig.add_axes([0.07, 0.19, 0.4, 0.68])
    b = fig.add_axes([0.575, 0.19, 0.4, 0.68])
    reading = np.full(len(photos), np.median(get("reading_ms")))
    a.fill_between(photos, 0, reading, color=ORANGE, alpha=0.25, lw=0)
    a.fill_between(photos, reading, reading + get("comparing_ms"), color=BLUE, alpha=0.25, lw=0)
    a.plot(photos, reading, color=ORANGE)
    a.plot(photos, reading + get("comparing_ms"), color=BLUE)
    a.text(97, 9, "CLIP reads the caption", ha="right", va="center", color=INK)
    a.text(97, 37, "compare it with every photo", ha="right", va="center", color=INK)
    a.set_title("Search with a short caption")
    b.fill_between(photos, 0, get("photo_ms"), color=BLUE, alpha=0.25, lw=0)
    b.plot(photos, get("photo_ms"), color=BLUE)
    b.text(97, 18, "compare it with every photo", ha="right", va="center", color=INK)
    b.set_title("Search with a photo that is already tagged")
    for ax in (a, b):
        ax.set(xlim=(0, 100), ylim=(0, 100), xlabel="photos in the library, thousands")
        ax.set(xticks=(0, 25, 50, 75, 100), yticks=(0, 25, 50, 75, 100))
    a.set_ylabel("milliseconds")
    save(fig, out, "speed")


def parts(demo, out):
    """The programs and the files."""
    fig, ax = canvas(3.3)
    box(ax, 0.03, 0.03, 5.55, 3.22, face="#fbfcfe", edge=GREY, radius=0.08)
    say(ax, 0.15, 3.08, "Your computer", ha="left", weight="bold", color=MUTED)

    def part(x, y, width, height, title, text, dark=False):
        box(ax, x, y, width, height, NAVY if dark else PALE, NAVY if dark else BLUE)
        color = "white" if dark else NAVY
        lines = text.count("\n") + 1
        say(ax, x + width / 2, y + height / 2 + 0.075 * lines, title, weight="bold", color=color)
        color = "#d5e0ee" if dark else INK
        say(ax, x + width / 2, y + height / 2 - 0.09, text, size=7, color=color, va="center")

    part(0.2, 1.92, 1.35, 0.72, "Browser tab", "what you see")
    part(2.12, 1.92, 1.45, 0.72, "The app", "pages and search", dark=True)
    part(
        2.12, 0.5, 1.45, 0.8, "The worker", "RAM++ and CLIP look\nat one photo at a time", dark=True
    )
    part(0.2, 0.54, 1.35, 0.72, "Photo folder", "read, never changed")
    box(ax, 4.02, 0.15, 1.42, 2.95, face="white", edge=GREY, radius=0.06)
    say(ax, 4.73, 2.95, "Pensieve folder", weight="bold", color=MUTED)
    part(4.12, 2.25, 1.22, 0.54, "Search copy", "tag by tag, for speed")
    part(4.12, 1.62, 1.22, 0.54, "Database", "dates, tags, scores")
    part(4.12, 0.99, 1.22, 0.54, "Thumbnails", "small previews")
    part(4.12, 0.25, 1.22, 0.54, "Models", "1.3 GB")
    part(5.92, 0.25, 0.96, 0.54, "Internet", "one download")
    both = {"arrowstyle": "<|-|>"}
    arrow(ax, (1.58, 2.28), (2.09, 2.28), **both)
    arrow(ax, (1.58, 0.9), (2.09, 0.9))
    arrow(ax, (2.84, 1.89), (2.84, 1.33))
    say(ax, 2.92, 1.61, "starts, pauses", size=6.8, color=MUTED, ha="left")
    arrow(ax, (3.6, 2.28), (3.99, 2.28), **both)
    arrow(ax, (3.6, 0.9), (3.99, 0.9), **both)
    arrow(ax, (5.89, 0.52), (5.37, 0.52), linestyle=(0, (4, 3)))
    save(fig, out, "parts")


def limits(demo, out):
    """Two captions that Pensieve gets wrong."""
    fig, ax = canvas(2.62)
    for y, caption in ((1.42, "a photo without a dog"), (0.08, "a city, but not at night")):
        say(ax, 0.05, y + 1.1, f"“{caption}”", ha="left", size=9, style="italic")
        for i, number in enumerate(demo.order(caption)[:5]):
            place(ax, demo.picture(int(number)), 0.05 + 1.385 * i, y, 1.29)
    save(fig, out, "limits")


FIGURES = (
    idea, pixels, neighbours, tags, clip, steps, scales, captions_test,
    centring, examples, rounding, layout, speed, parts, limits,
)  # fmt: skip


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("photos", type=Path)
    p.add_argument("figures", nargs="*", help="only these figures")
    p.add_argument("--runs", type=Path, default=Path("paper-runs"))
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "docs/paper")
    args = p.parse_args()
    args.out.mkdir(exist_ok=True)
    demo = Demo(args.photos, args.runs)
    for figure in FIGURES:
        if not args.figures or figure.__name__ in args.figures:
            figure(demo, args.out)
            print(figure.__name__, flush=True)


if __name__ == "__main__":
    main()
