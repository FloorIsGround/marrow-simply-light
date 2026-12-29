#!/usr/bin/env python3
"""Compare all 160 rendered materials with the original sprites in a fixed gallery capture."""
from __future__ import annotations

import argparse
from pathlib import Path
from statistics import median

from PIL import Image

from client import COLORS, ROOT

# Each row is at a slightly different depth. The camera is centered between
# columns 8 and 9. Record the leftmost face center and sampling radii in pixels.
# The last two values are a point on opaque paint in the 16x16 source sprite.
ROWS = [
    ("top edge", 221, 182, 3, 0, 1, 9),
    ("edge", 211, 232, 3, 0, 1, 9),
    ("fixture", 227, 257, 2, 1, 1, 9),
    ("bulb", 219.5, 281, 1, 1, 1, 9),
    ("lit", 199, 301, 2, 2, 8, 8),
    ("off", 199, 333, 2, 2, 8, 8),
    ("slab", 198, 360, 2, 2, 8, 8),
    ("panel", 198, 391, 2, 2, 8, 8),
    ("rod", 185, 420, 0, 3, 0, 0),
    ("post", 174, 445, 2, 2, 1, 3),
]


def sprite(row, suffix):
    if row in ("lit", "off"):
        return f"full_block/illuminant{suffix}_block" + ("_on" if row == "lit" else "")
    if row in ("slab", "panel"):
        return f"{row}/illuminant_{row}{suffix}"
    if row == "post":
        return "post/post_lightface" + suffix if suffix else "post_lightface"
    name = "omni2" if row == "rod" else "omni"
    return f"omni/{name}{suffix}" if suffix else name


def sample(image, x, y, width, height):
    points = [image.getpixel((x + dx, y + dy))[:3] for dx in range(-width, width + 1)
              for dy in range(-height, height + 1)]
    return tuple(map(median, zip(*points)))


def bulb_color(color, expected, observed, gray):
    # Translucent shells mix neutral light with the base. Compare hue and
    # require substantial chroma. The four neutral paints must stay ordered.
    chroma = max(expected) - min(expected)
    spread = max(observed) - min(observed)
    if not chroma:
        if spread > 3:
            raise ValueError(f"colored cast on {color} bulb {observed}")
        gray.append((min(expected), median(observed)))
        return
    if not 0.3 * chroma <= spread <= 0.9 * chroma:
        raise ValueError(f"lost color on {color} bulb {observed}")
    for a, b in zip(expected, observed):
        if abs((a - min(expected)) / chroma - (b - min(observed)) / spread) > 0.06:
            raise ValueError(f"wrong hue on {color} bulb {observed}")


def verify(capture: Path):
    art = ROOT / "mod/assets/simplylight/textures/block"
    with Image.open(capture) as image:
        if image.size != (1280, 720) or image.mode not in ("RGB", "RGBA"):
            raise ValueError(f"unexpected gallery framebuffer {image.size!r} {image.mode}")
        if any(rgb[0] > 245 and rgb[1] < 10 and rgb[2] > 245 for rgb in image.getdata()):
            raise ValueError("unexpected missing-texture magenta in gallery")
        gray = []
        for row, left, y, width, height, u, v in ROWS:
            distinct = set()
            for i, color in enumerate(COLORS):
                name = sprite(row, "_" + color if i else "")
                with Image.open(art / (name + ".png")) as texture:
                    expected = texture.getpixel((u, v))[:3]
                x = round(left + (image.width - 1 - 2 * left) * i / 15)
                observed = sample(image, x, y, width, height)
                if row == "bulb":
                    bulb_color(color, expected, observed, gray)
                else:
                    if i == 0:
                        shade = median(observed) / median(expected)
                        if not 0.65 < shade < 0.95:
                            raise ValueError(f"unlit or misaligned {row} {shade=}")
                    if any(abs(a - shade * b) > 9 for a, b in zip(observed, expected)):
                        raise ValueError(f"{row} {name} {observed=} {expected=}")
                distinct.add(observed)
            if len(distinct) != 16:
                raise ValueError(f"duplicate colors for {row}")
        levels = [value for _, value in sorted(gray)]
        if len(levels) != 4 or any(b - a < 8 for a, b in zip(levels, levels[1:])):
            raise ValueError(f"unordered neutral bulbs {levels}")
    print("Verified 144 shaded faces within nine RGB levels and 16 translucent bulb colors.")


def verify_edges(capture: Path):
    """Check the sides visible in the overhead shot after removing the walls."""
    with Image.open(capture) as image:
        if image.size != (1280, 720) or image.mode not in ("RGB", "RGBA"):
            raise ValueError("expected the 1280x720 overhead view")
        # Looking straight down facing south reverses both world axes. The
        # two planes are one block apart and have different pixels per block.
        for mask in range(16):
            z = -7 + 5 * (mask // 4)
            for top, scale in enumerate((23.08, 24.25)):
                x = -14 + (mask % 4) * 8 + top * 4
                cx = 639.5 - x * scale
                cy = 359.5 - (z - 1) * scale
                visible = 0
                for bit, (dx, dy) in enumerate([(0, 1), (0, -1), (1, 0), (-1, 0)]):
                    # Sample the central length of each one-pixel strip. Allow
                    # two framebuffer pixels for rounding and antialiasing.
                    count = 0
                    for along in range(-5, 6):
                        for delta in range(-2, 3):
                            radius = scale * 15 / 32 + delta
                            px = round(cx + dx * radius + dy * along)
                            py = round(cy + dy * radius + dx * along)
                            r, g, b = image.getpixel((px, py))[:3]
                            orange = r > 130 and g > 72 and b < 90 and r > g + 20
                            lime = g > 100 and g > r + 20 and g > b + 44
                            if (orange if top else lime):
                                count += 1
                                break
                    if count >= 8:
                        visible |= 1 << bit
                if visible != (mask or 15):
                    raise ValueError(f"unexpected edge shape {top=} {mask=} {visible=}")
    print("Verified all 32 rendered edge shapes after removing the supports.")


def verify_catalog(first: Path):
    """Check every native inventory slot at four successive scroll positions."""
    pages = []
    for name in ("creative", "creative-middle", "creative-lower", "creative-end"):
        with Image.open(first.with_name(name + ".png")) as image:
            if image.size != (1280, 720) or image.mode not in ("RGB", "RGBA"):
                raise ValueError("expected a 1280x720 creative inventory")
            slots = []
            for i in range(45):
                x, y = 478 + 36 * (i % 9), 276 + 36 * (i // 9)
                pixels = [image.getpixel((x + dx, y + dy))[:3]
                          for dx in range(-15, 16) for dy in range(-15, 16)]
                if any(r > 245 and g < 10 and b > 245 for r, g, b in pixels):
                    raise ValueError(f"missing inventory texture on {name} in slot {i}")
                slots.append(bytes(c for rgb in pixels for c in rgb) if len(set(pixels)) > 2 else None)
            pages.append(slots)
    # The bottom of the list overlaps the preceding view by exactly two rows.
    if pages[2][-18:] != pages[3][:18] or pages[3][-2:] != [None, None]:
        raise ValueError("unexpected inventory scroll overlap or trailing items")
    items = pages[0] + pages[1] + pages[2] + pages[3][18:-2]
    if None in items or len(set(items)) != 160:
        raise ValueError("duplicate or empty inventory render")
    print("Verified 160 distinct item renders in the native creative tab.")


def verify_network(powered: Path):
    """Confirm the client renders the server's change of power after reconnecting."""
    frames = []
    for file in (powered, powered.with_name("reconnected.png")):
        with Image.open(file) as image:
            if image.size != (1280, 720) or image.mode not in ("RGB", "RGBA"):
                raise ValueError("expected a 1280x720 multiplayer capture")
            cube, rod, head = [sample(image, x, y, 3, 3) for x, y in ((370, 475), (640, 465), (902, 180))]
            if not (cube[2] > cube[1] > cube[0] and min(rod[:2]) > 120 > rod[2]
                    and head[0] > head[1] > 80 > head[2]):
                raise ValueError(f"missing cyan cube, yellow rod or orange post in {file}")
            frames.append((cube, rod, head))
    lit, dark = frames
    if lit[0][2] < 100 or any(a < 2 * b for a, b in zip(lit[0], dark[0])):
        raise ValueError("lamp did not darken on the remote client")
    if any(abs(a - b) > 12 for i in (1, 2) for a, b in zip(lit[i], dark[i])):
        raise ValueError("rod or post changed during reconnect")
    print("Verified the remote lamp switched off while the post and rod stayed lit.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gallery", type=Path)
    parser.add_argument("--edges", type=Path, help="optional overhead edges.png")
    parser.add_argument("--catalog", type=Path, help="optional creative.png beside the other three scroll views")
    parser.add_argument("--multiplayer", type=Path, help="optional multiplayer powered.png beside reconnected.png")
    args = parser.parse_args()
    verify(args.gallery)
    if args.edges:
        verify_edges(args.edges)
    if args.catalog:
        verify_catalog(args.catalog)
    if args.multiplayer:
        verify_network(args.multiplayer)
