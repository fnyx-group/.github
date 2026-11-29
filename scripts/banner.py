#!/usr/bin/env python3
"""Generate the signal field banner shown at the top of the profile.

The drawing follows scripts/champ.py of the website repository, which draws the
field behind the opening block of fnyx-group.org. It is a Truchet tiling of
quarter circles, taken from the quarter circle of the logo. Each 48px tile
holds two arcs of radius 24 that join the middles of two adjacent sides, around
two opposite corners. The orientation of each tile is drawn at random with a
fixed seed, so the drawing is reproducible.

The banner is 1280px by 400px. The tiles cover 1296px by 432px and the banner
keeps the middle, so the lines run off every edge. The background is filled,
because the profile is also shown on a light page. The white logo sits in a
clearing in the middle. Its shapes are read from the logo file, so the banner
holds no text and needs no font.

The arcs are chained into continuous curves, so the points of light travel
along the curves instead of blinking in place.

Run it from the root of the repository.

    python3 scripts/banner.py

It writes profile/assets/banner.svg, with the moving lights, and
profile/assets/banner-still.svg, the same drawing without movement, used when
reduced motion is requested.
"""

import random
import re
from pathlib import Path

COLS = 27
ROWS = 9
TILE = 48
RADIUS = TILE // 2
WIDTH = 1280
HEIGHT = 400
CROP_X = (COLS * TILE - WIDTH) // 2
CROP_Y = (ROWS * TILE - HEIGHT) // 2
SEED = 2026

# The clearing, in tiles, centred on the banner.
CLEARING_COLS = range(9, 18)
CLEARING_ROWS = range(2, 7)

BACKGROUND = "#0F0F0E"
BASE_COLOR = "#2A2925"
LIGHT_COLOR = "#EAE7DD"
STROKE_WIDTH = "1.5"
DASH = "4 182"
DASH_END = "-1860"
DURATION = "26s"

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "profile" / "assets"
LOGO = ASSETS / "fnyx-group_logo_blanc.svg"
# The logo file has 40 units of padding around its shapes, on every side.
LOGO_PADDING = 40
LOGO_WIDTH = 330


def is_empty(col, row):
    return col in CLEARING_COLS and row in CLEARING_ROWS


def arcs():
    """Return each arc as (start, corner, end), in pixels."""
    rng = random.Random(SEED)
    result = []
    for row in range(ROWS):
        for col in range(COLS):
            # Draw for every tile, so the empty ones do not shift the others.
            flip = rng.random() < 0.5
            if is_empty(col, row):
                continue
            x, y = col * TILE, row * TILE
            top = (x + RADIUS, y)
            bottom = (x + RADIUS, y + TILE)
            left = (x, y + RADIUS)
            right = (x + TILE, y + RADIUS)
            if flip:
                result.append((top, (x + TILE, y), right))
                result.append((bottom, (x, y + TILE), left))
            else:
                result.append((top, (x, y), left))
                result.append((bottom, (x + TILE, y + TILE), right))
    return result


def chains(all_arcs):
    """Join the arcs that share an end into curves, open or closed."""
    ends = {}
    for index, (start, _, end) in enumerate(all_arcs):
        ends.setdefault(start, []).append(index)
        ends.setdefault(end, []).append(index)

    used = set()

    def walk(point, index):
        points = [point]
        while index is not None and index not in used:
            used.add(index)
            start, _, end = all_arcs[index]
            point = end if point == start else start
            points.append(point)
            index = next((i for i in ends[point] if i not in used), None)
        return points

    result = []
    # Open curves first, from one of their two loose ends.
    for point in sorted(ends):
        for index in ends[point]:
            if len(ends[point]) == 1 and index not in used:
                result.append((walk(point, index), False))
    # What is left are closed loops.
    for index in range(len(all_arcs)):
        if index not in used:
            result.append((walk(all_arcs[index][0], index), True))
    return result


def sweep(start, end, corner):
    """SVG sweep flag for the quarter circle from start to end around corner."""
    ax, ay = start[0] - corner[0], start[1] - corner[1]
    bx, by = end[0] - corner[0], end[1] - corner[1]
    return 1 if ax * by - ay * bx > 0 else 0


def path_data(points, corners):
    data = [f"M{points[0][0]} {points[0][1]}"]
    for start, end in zip(points, points[1:]):
        flag = sweep(start, end, corners[(start, end)])
        data.append(f"A{RADIUS} {RADIUS} 0 0 {flag} {end[0]} {end[1]}")
    return "".join(data)


def logo():
    """The shapes of the logo file, scaled and centred on the banner."""
    text = LOGO.read_text()
    match = re.search(r'<svg[^>]*viewBox="([^"]+)"[^>]*>(.*)</svg>', text, re.S)
    vx, vy, vw, vh = (float(value) for value in match.group(1).split())
    scale = LOGO_WIDTH / (vw - 2 * LOGO_PADDING)
    # The padding is the same on every side, so centring the view box of the
    # file centres its shapes.
    cx = CROP_X + WIDTH / 2 - (vx + vw / 2) * scale
    cy = CROP_Y + HEIGHT / 2 - (vy + vh / 2) * scale
    return (
        f'<g transform="translate({cx:.3f} {cy:.3f}) scale({scale:.5f})">'
        f"{match.group(2)}</g>\n"
    )


def svg(curves, moving):
    paths = "\n".join(f'<path d="{d}"/>' for d in curves)
    animation = (
        f'<animate attributeName="stroke-dashoffset" from="0" to="{DASH_END}" '
        f'dur="{DURATION}" calcMode="linear" repeatCount="indefinite"/>\n'
        if moving
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{CROP_X} {CROP_Y} {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">\n'
        f'<rect x="{CROP_X}" y="{CROP_Y}" width="{WIDTH}" height="{HEIGHT}" fill="{BACKGROUND}"/>\n'
        f'<defs>\n<g id="c" fill="none">\n{paths}\n</g>\n</defs>\n'
        f'<use href="#c" stroke="{BASE_COLOR}" stroke-width="{STROKE_WIDTH}"/>\n'
        f'<g stroke="{LIGHT_COLOR}" stroke-width="{STROKE_WIDTH}" stroke-linecap="round" '
        f'stroke-dasharray="{DASH}" stroke-dashoffset="0">\n'
        f"{animation}"
        f'<use href="#c"/>\n'
        f"</g>\n"
        f"{logo()}"
        f"</svg>\n"
    )


def main():
    all_arcs = arcs()
    corners = {}
    for start, corner, end in all_arcs:
        corners[(start, end)] = corner
        corners[(end, start)] = corner
    rng = random.Random(SEED + 1)
    curves = []
    for points, _closed in chains(all_arcs):
        # Half the curves run the other way, so the lights cross each other.
        if rng.random() < 0.5:
            points = points[::-1]
        curves.append(path_data(points, corners))
    (ASSETS / "banner.svg").write_text(svg(curves, moving=True))
    (ASSETS / "banner-still.svg").write_text(svg(curves, moving=False))
    print(f"{len(all_arcs)} arcs in {len(curves)} curves")


if __name__ == "__main__":
    main()
