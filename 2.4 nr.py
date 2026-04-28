import math
from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from scipy.spatial import ConvexHull, Delaunay

PAIRS = "..LEXEGEZACEBISOUSESARMAINDIREA.ERATENBERALAVETIEDORQUANTEISRION"

GOVERNMENTS = {
    0: ("Anarchy", "#ff6b6b"),
    1: ("Feudal", "#ffa94d"),
    2: ("Multi-Government", "#ffd43b"),
    3: ("Dictatorship", "#69db7c"),
    4: ("Communist", "#66d9e8"),
    5: ("Confederacy", "#4dabf7"),
    6: ("Democracy", "#b197fc"),
    7: ("Corporate State", "#f06595"),
}

SEARCH_RADIUS = 35
MIN_DENSITY = 4
MAX_ROUTE_DIST = 22
DRAW_MIN_X = 8
DRAW_MAX_X = 247
DRAW_MIN_Y = -247
DRAW_MAX_Y = -8


@dataclass
class Planet:
    x: int
    y: int
    name: str
    economy: int
    govtype: int
    techlev: int
    population: int
    productivity: int
    radius: int


class Seed:
    def __init__(self, w0: int, w1: int, w2: int):
        self.w0 = w0 & 0xFFFF
        self.w1 = w1 & 0xFFFF
        self.w2 = w2 & 0xFFFF

    def next(self):
        total = (self.w0 + self.w1 + self.w2) & 0xFFFF
        self.w0, self.w1, self.w2 = self.w1, self.w2, total


def build_planet(seed: Seed) -> Planet:
    long_name = seed.w0 & 64
    px = seed.w1 >> 8
    py = seed.w0 >> 8

    govtype = (seed.w1 >> 3) & 7
    economy = (seed.w0 >> 8) & 7
    if govtype <= 1:
        economy |= 2

    techlev = ((seed.w1 >> 8) & 3) + (economy ^ 7) + (govtype >> 1)
    if govtype & 1:
        techlev += 1

    population = 4 * techlev + economy + govtype + 1
    productivity = ((economy ^ 7) + 3) * (govtype + 4) * population * 8
    radius = 256 * (((seed.w2 >> 8) & 15) + 11) + px

    idx1 = 2 * ((seed.w2 >> 8) & 31)
    seed.next()
    idx2 = 2 * ((seed.w2 >> 8) & 31)
    seed.next()
    idx3 = 2 * ((seed.w2 >> 8) & 31)
    seed.next()
    idx4 = 2 * ((seed.w2 >> 8) & 31)
    seed.next()

    name = PAIRS[idx1:idx1 + 2] + PAIRS[idx2:idx2 + 2] + PAIRS[idx3:idx3 + 2]
    if long_name:
        name += PAIRS[idx4:idx4 + 2]
    name = name.replace('.', '')

    return Planet(px, py, name, economy, govtype, techlev, population, productivity, radius)


def make_galaxy() -> list[Planet]:
    seed = Seed(0x5A4A, 0x0248, 0xB753)
    return [build_planet(seed) for _ in range(256)]


def collect_routes(planets: list[Planet]) -> list[tuple[int, int]]:
    pts = np.array([[p.x, p.y] for p in planets])
    tri = Delaunay(pts)

    edges = set()
    for a, b, c in tri.simplices:
        edges.add(tuple(sorted((a, b))))
        edges.add(tuple(sorted((b, c))))
        edges.add(tuple(sorted((a, c))))

    routes = []
    for i, j in edges:
        p1, p2 = planets[i], planets[j]
        if math.hypot(p1.x - p2.x, p1.y - p2.y) <= MAX_ROUTE_DIST:
            routes.append((i, j))
    return routes


def detect_clusters(planets: list[Planet]) -> dict[int, list[list[Planet]]]:
    result = {gov_id: [] for gov_id in GOVERNMENTS}

    for gov_id in GOVERNMENTS:
        same_type = [p for p in planets if p.govtype == gov_id]
        ranked = []

        for planet in same_type:
            near = [other for other in same_type if math.hypot(planet.x - other.x, planet.y - other.y) <= SEARCH_RADIUS]
            ranked.append((planet, near, len(near)))

        ranked.sort(key=lambda item: item[2], reverse=True)
        used = set()

        for center, near, score in ranked:
            if score < MIN_DENSITY:
                break
            if center.name in used:
                continue

            cluster = [item for item in near if item.name not in used]
            if len(cluster) < MIN_DENSITY:
                continue

            result[gov_id].append(cluster)
            for item in cluster:
                used.add(item.name)

    return result


def transform_point(planet: Planet) -> tuple[float, float]:
    cx = planet.x - 127.5
    cy = planet.y - 127.5

    r = math.hypot(cx, cy)
    angle = math.atan2(cy, cx)

    angle += 0.45 * math.sin(r / 24.0)
    angle += planet.govtype * 0.22

    stretch_x = 1.10 + 0.06 * math.sin(planet.govtype + r / 18.0)
    stretch_y = 0.92 + 0.08 * math.cos(planet.govtype + r / 21.0)

    nx = r * math.cos(angle) * stretch_x
    ny = r * math.sin(angle) * stretch_y

    shift_x = (planet.govtype - 3.5) * 7.5
    shift_y = (3.5 - planet.govtype) * 4.5

    return nx + 127.5 + shift_x, -(ny + 127.5 + shift_y)


def fit_projection(planets: list[Planet]) -> dict[str, tuple[float, float]]:
    raw = np.array([transform_point(p) for p in planets], dtype=float)

    min_x, min_y = raw.min(axis=0)
    max_x, max_y = raw.max(axis=0)

    width = max(max_x - min_x, 1.0)
    height = max(max_y - min_y, 1.0)

    target_width = DRAW_MAX_X - DRAW_MIN_X
    target_height = DRAW_MAX_Y - DRAW_MIN_Y

    scale = min(target_width / width, target_height / height) * 0.92

    scaled_width = width * scale
    scaled_height = height * scale

    offset_x = DRAW_MIN_X + (target_width - scaled_width) / 2.0
    offset_y = DRAW_MIN_Y + (target_height - scaled_height) / 2.0

    fitted = {}
    for planet, (x, y) in zip(planets, raw):
        fx = offset_x + (x - min_x) * scale
        fy = offset_y + (y - min_y) * scale
        fitted[planet.name] = (fx, fy)

    return fitted


def hull_polygon(points: list[tuple[float, float]]) -> np.ndarray:
    arr = np.array(points)
    if len(arr) < 3:
        return arr
    if len(arr) == 3:
        return arr

    hull = ConvexHull(arr)
    return arr[hull.vertices]


def label_style(x: float, y: float) -> tuple[float, float, str, str]:
    dx = 1.6
    dy = 0.8
    ha = "left"
    va = "center"

    if x > DRAW_MAX_X - 14:
        dx = -1.6
        ha = "right"
    if y > DRAW_MAX_Y - 6:
        dy = -0.8
        va = "top"
    if y < DRAW_MIN_Y + 6:
        dy = 0.8
        va = "bottom"

    return dx, dy, ha, va


def plot_galaxy(planets: list[Planet], routes: list[tuple[int, int]], clusters: dict[int, list[list[Planet]]]):
    projected = fit_projection(planets)

    fig, ax = plt.subplots(figsize=(16, 10))
    fig.patch.set_facecolor("#071018")
    ax.set_facecolor("#071018")

    for x in range(0, 256, 32):
        ax.axvline(x, color="#123040", linewidth=0.6, alpha=0.35, zorder=0)
    for y in range(-256, 1, 32):
        ax.axhline(y, color="#123040", linewidth=0.6, alpha=0.35, zorder=0)

    for i, j in routes:
        p1 = planets[i]
        p2 = planets[j]
        x1, y1 = projected[p1.name]
        x2, y2 = projected[p2.name]
        ax.plot([x1, x2], [y1, y2], color="#9ad1ff", alpha=0.13, linewidth=0.8, zorder=1)

    for gov_id, cluster_list in clusters.items():
        gov_name, color = GOVERNMENTS[gov_id]

        for number, cluster in enumerate(cluster_list, start=1):
            pts = [projected[p.name] for p in cluster]
            poly_pts = hull_polygon(pts)

            if len(poly_pts) >= 3:
                patch = Polygon(
                    poly_pts,
                    closed=True,
                    facecolor=color,
                    edgecolor=color,
                    linewidth=1.2,
                    alpha=0.16,
                    zorder=2,
                )
                ax.add_patch(patch)
            else:
                xs = [pt[0] for pt in pts]
                ys = [pt[1] for pt in pts]
                ax.scatter(xs, ys, s=220, color=color, alpha=0.08, zorder=2)

            cx = sum(pt[0] for pt in pts) / len(pts)
            cy = sum(pt[1] for pt in pts) / len(pts)
            ax.text(
                cx,
                cy,
                f"{gov_name[:10]}-{number}",
                color=color,
                fontsize=8,
                ha="center",
                va="center",
                weight="bold",
                alpha=0.9,
                zorder=4,
                bbox=dict(boxstyle="round,pad=0.2", facecolor="#071018", edgecolor=color, alpha=0.35),
                clip_on=True,
            )

    for gov_id, (gov_name, color) in GOVERNMENTS.items():
        group = [p for p in planets if p.govtype == gov_id]
        xs = [projected[p.name][0] for p in group]
        ys = [projected[p.name][1] for p in group]

        ax.scatter(xs, ys, s=120, color=color, alpha=0.08, linewidths=0, zorder=3)
        ax.scatter(
            xs,
            ys,
            s=28,
            color=color,
            edgecolors="white",
            linewidths=0.35,
            label=f"{gov_name} ({len(group)})",
            zorder=4,
        )

    for planet in planets:
        px, py = projected[planet.name]
        dx, dy, ha, va = label_style(px, py)
        ax.text(
            px + dx,
            py + dy,
            planet.name,
            fontsize=5.8,
            color="#d7dee5",
            alpha=0.85,
            zorder=5,
            ha=ha,
            va=va,
            clip_on=True,
        )

    ax.set_xlim(0, 255)
    ax.set_ylim(-255, 0)
    ax.tick_params(colors="#8ca0af")

    for spine in ax.spines.values():
        spine.set_edgecolor("#26495c")

    ax.set_title("Galaxy Sector — Cluster Map in Alternative Projection", fontsize=16, color="white", pad=16)
    ax.set_xlabel("Projected X", color="#b8c7d1")
    ax.set_ylabel("Projected Y", color="#b8c7d1")

    legend = ax.legend(
        loc="upper left",
        bbox_to_anchor=(1.01, 1),
        facecolor="#071018",
        edgecolor="#26495c",
        labelcolor="white",
        title="Government Types",
    )
    legend.get_title().set_color("white")

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    galaxy = make_galaxy()
    galaxy_routes = collect_routes(galaxy)
    galaxy_clusters = detect_clusters(galaxy)
    plot_galaxy(galaxy, galaxy_routes, galaxy_clusters)
