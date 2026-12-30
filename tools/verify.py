#!/usr/bin/env python3
"""Verify the shipped resources without the original mod, a game install or a network."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import zipfile

from convert import ASSETS, DATA, MOD, ROOT, manifest, source_blobs
from dispatch import FAMILIES


def require(ok, message):
    if not ok:
        raise ValueError(message)


def contents():
    source = manifest("inputs.sha256")
    output = manifest("resources.sha256")
    require(len(source) == 1094 and len(output) == 1223, "unexpected resource counts")
    require(source.keys() == source_blobs().keys(), "inconsistent source manifests")
    actual = {p.relative_to(MOD).as_posix() for d in ("assets", "data")
              for p in (MOD / d).rglob("*") if p.is_file()} | {"LICENSE-UPSTREAM"}
    require(actual == output.keys(), f"resource set differs by {actual ^ output.keys()}")
    tables = {}
    sprites = set()
    for path, checksum in output.items():
        file = MOD / path
        require(not file.is_symlink(), path)
        body = file.read_bytes()
        require(hashlib.sha256(body).hexdigest() == checksum, path)
        if path.endswith(".json"):
            tables[path] = json.loads(body)
        else:
            require(source[path] == checksum, "changed upstream file " + path)
            if path != "LICENSE-UPSTREAM":
                require(path.startswith(ASSETS + "textures/block/") and path.endswith(".png"), path)
                require(body.startswith(b"\x89PNG\r\n\x1a\n"), path)
                sprites.add("simplylight:" + path[len(ASSETS + "textures/"):-4])
    require(len(sprites) == 150, "expected 150 approved PNGs")
    require((ROOT / "LICENSE").read_bytes() == (MOD / "LICENSE").read_bytes(), "license copies differ")
    return tables, sprites


def links(tables, sprites, blocks):
    models = {"simplylight:" + path[len(ASSETS + "models/"):-5]: obj
              for path, obj in tables.items() if path.startswith(ASSETS + "models/")}
    used = set()
    visited = set()
    for item in blocks:
        name = item.split(":")[1]
        instance = tables[ASSETS + "items/" + name + ".json"]["model"]
        require(instance == {"type": "minecraft:model", "model": "simplylight:item/" + name}, item)
        spec = tables[ASSETS + "blockstates/" + name + ".json"]
        states = spec.get("variants", {}).values() or [v["apply"] for v in spec["multipart"]]
        for model in [instance["model"], *(s["model"] for s in states)]:
            ancestors = set()
            textures = {}
            elements = []
            while model in models:
                require(model not in ancestors, "cyclic model " + model)
                visited.add(model)
                ancestors.add(model)
                obj = models[model]
                require("loader" not in obj and "render_type" not in obj, "loader-specific model " + model)
                textures = {**obj.get("textures", {}), **textures}
                elements = elements or obj.get("elements", [])
                model = obj.get("parent")
            require(model in (None, "minecraft:block/block", "minecraft:block/cube"), model)
            require(elements, item)
            for part in elements:
                for face in part["faces"].values():
                    key = face["texture"]
                    require(key.startswith("#") and key[1:] in textures, (item, key))
            for tex in textures.values():
                if isinstance(tex, dict):
                    require(tex.get("force_translucent") is True, tex)
                    tex = tex["sprite"]
                require(tex in sprites, tex)
                used.add(tex)
    require(len(models) == 338 and not models.keys() - visited, models.keys() - visited)
    optional = {s for s in sprites if "ctm" in s or s == "simplylight:block/glow"}
    require(len(optional) == 34 and used == sprites - optional, "unexpected unused textures")


def model_mapping(tables):
    """Check colors, geometry and rotations independently of the conversion manifest."""
    prefix = "simplylight:block/"
    sides = {"north": 0, "east": 90, "south": 180, "west": 270}

    def block(name):
        return tables[ASSETS + "blockstates/" + name + ".json"]

    def sprite(name, slot, expected):
        textures = tables[ASSETS + "models/block/" + name + ".json"]["textures"]
        require(textures[slot] == prefix + expected, (name, slot))
        if slot == "main":
            require(textures["glass"]["sprite"] == textures[slot], name)

    def variants(name, expected):
        actual = {k: (v["model"].removeprefix(prefix), v.get("x", 0), v.get("y", 0))
                  for k, v in block(name)["variants"].items()}
        require(actual == expected, (name, actual))

    colors = ("white orange magenta light_blue yellow lime pink gray light_gray cyan "
              "purple blue brown green red black").split()
    for color in colors:
        suffix = "" if color == "white" else "_" + color
        base = "illuminant" + suffix + "_block"
        for name in (base, base + "_on"):
            variants(name, {"lit=false": (base, 0, 0), "lit=true": (base + "_on", 0, 0)})
            sprite(name, "all", "full_block/" + name)
        paint = "omni/omni" + suffix if suffix else "omni"
        for family in ("illuminant_slab", "illuminant_panel", "lightbulb", "wall_lamp"):
            name = family + suffix
            mount = name
            if family == "wall_lamp":
                sprite(name, "0", paint)
                mount = "floor_lamp" + suffix
                sprite(mount, "0", paint)
                faces = {"facing=" + side: (name, 0, (y + 180) % 360) for side, y in sides.items()}
            else:
                if family == "lightbulb":
                    sprite(name, "main", paint)
                else:
                    sprite(name, "up", family.split("_")[1] + "/" + name)
                faces = {"facing=" + side: (name, 90, y) for side, y in sides.items()}
            variants(name, {**faces, "facing=up": (mount, 0, 0), "facing=down": (mount, 180, 0)})
        rod = "rodlamp" + suffix
        sprite(rod, "all", "omni/omni2" + suffix if suffix else "omni2")
        variants(rod, {"axis=x": (rod, 90, 90), "axis=y": (rod, 0, 0), "axis=z": (rod, 90, 0)})
        head = "post_top" + suffix
        sprite(head, "1", "post/post_lightface" + suffix if suffix else "post_lightface")
        variants("lamp_post" + suffix, {"position=bottom": ("post_base", 0, 0),
                "position=middle": ("post_mid", 0, 0), "position=top": (head, 0, 0)})
        edge = "edge_light" + suffix
        sprite(edge, "0", paint)
        for name, turn in ((edge, 0), ("edge_light_top" + suffix, 180)):
            parts = block(name)["multipart"]
            require(len(parts) == 4, name)
            for mask in range(16):
                flags = {s: str(bool(mask & (1 << i))).lower() for i, s in enumerate(sides)}
                selected = [p["apply"] for p in parts if any(test.items() <= flags.items()
                                                            for test in p["when"]["OR"])]
                angles = sorted((turn + y) % 360 for s, y in sides.items() if not mask or flags[s] == "true")
                require(all(p["model"] == prefix + edge and p.get("x", 0) == turn for p in selected), name)
                require(sorted(p.get("y", 0) for p in selected) == angles, (name, mask))


def gameplay(tables):
    tags = [tables[DATA + "tags/item/any_" + t + ".json"]["values"] for t in FAMILIES]
    ids = {item for group in tags for item in group}
    require(all(len(t) == 16 for t in tags) and len(ids) == 160, "family tags overlap or omit items")
    motion = tables["data/minecraft/tags/block/blocks_motion_no_leaves.json"]
    passable = {b for family in ("fixture", "bulb", "edge_light", "edge_light_top")
                for b in tables[DATA + "tags/item/any_" + family + ".json"]["values"]}
    require(motion == {"replace": False, "values": sorted(ids - passable)}
            and len(motion["values"]) == 96, "incorrect motion heightmap membership")
    require(set(tables["data/minecraft/tags/block/mineable/pickaxe.json"]["values"]) == ids, "pickaxe tag")
    require(tables["data/minecraft/tags/block/wall_post_override.json"]["values"] ==
            ["simplylight:lightbulb"], "wall override tag")
    lang = [k for k in tables if k.startswith(ASSETS + "lang/")]
    require(len(lang) == 7, "locale inventory")
    for path in lang:
        require(all("%s" not in v for v in tables[path].values()), path)
    english = tables[ASSETS + "lang/en_us.json"]
    for item in ids:
        name = item.split(":")[1]
        require(english["block.simplylight." + name], item)
        loot = tables[DATA + "loot_table/blocks/" + name + ".json"]
        require(loot["pools"] == [{"bonus_rolls": 0.0, "rolls": 1.0,
                 "entries": [{"type": "minecraft:item", "name": item}],
                 "condition": {"type": "minecraft:survives_explosion"}}], item)
    recipes = [obj for path, obj in tables.items() if path.startswith(DATA + "recipe/")]
    require(Counter(r["type"] for r in recipes) == {"minecraft:crafting_shaped": 184,
            "minecraft:crafting_shapeless": 50}, "recipe inventory")
    require({r["result"]["id"] for r in recipes} == ids, "uncraftable lights")
    for recipe in recipes:
        ingredients = recipe["key"].values() if "key" in recipe else recipe["ingredients"]
        for ing in ingredients:
            require(isinstance(ing, str) and (ing in ids or ing.startswith("minecraft:") or ing.startswith("#")), ing)
            if ing.startswith("#simplylight:"):
                require(DATA + "tags/item/" + ing.split(":")[1] + ".json" in tables, ing)
    return ids


def packages(output: Path):
    code, = output.glob("*.marrow")
    assets, = output.glob("*-assets-*.zip")
    with zipfile.ZipFile(code) as file:
        require(file.testzip() is None, code)
        members = {p.relative_to(MOD).as_posix() for p in MOD.rglob("*.blood")}
        members |= {"LICENSE", "LICENSE-UPSTREAM", "NOTICE"}
        require(sorted(file.namelist()) == sorted(members | {"content.mcnt"}), code)
        for path in members:
            require(file.read(path) == (MOD / path).read_bytes(), path)
        require(file.getinfo("content.mcnt").file_size > 0, code)
    with zipfile.ZipFile(assets) as file:
        require(file.testzip() is None, assets)
        require(sorted(file.namelist()) == sorted(manifest("resources.sha256").keys() - {"LICENSE-UPSTREAM"}), assets)
        for path in file.namelist():
            require(file.read(path) == (MOD / path).read_bytes(), "use marrow pack --no-shrink for " + path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, help="directory containing one --no-shrink pack and its assets")
    args = parser.parse_args()
    tables, sprites = contents()
    ids = gameplay(tables)
    links(tables, sprites, ids)
    model_mapping(tables)
    if args.packages:
        packages(args.packages)
    print("Verified 160 block/item pairs, 338 models, 150 PNGs, 234 recipes, 160 loot tables and seven locales.")


if __name__ == "__main__":
    main()
