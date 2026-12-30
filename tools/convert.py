#!/usr/bin/env python3
"""Adapt the verified resource subset for Minecraft 26.4.1, without a mod loader."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod"
ASSETS = "assets/simplylight/"
BLOCKS = ASSETS + "models/block/"
STATES = ASSETS + "blockstates/"
DATA = "data/simplylight/"


def manifest(name: str) -> dict[str, str]:
    rows = (ROOT / "docs" / name).read_text().splitlines()
    return {path: digest for digest, path in (line.split("  ", 1) for line in rows)}


def source_blobs() -> dict[str, str]:
    """Map the exact upstream Git paths to their locations in the resource tree."""
    result = {}
    for path, digest in manifest("inputs.git-blobs").items():
        if path == "LICENSE":
            relative = "LICENSE-UPSTREAM"
        elif path.startswith(("src/main/resources/", "src/generated/resources/")):
            relative = path.split("/resources/", 1)[1]
        else:
            raise ValueError(path)
        if relative in result:
            raise ValueError(f"multiple sources for {relative}")
        result[relative] = digest
    return result


def sources(root: Path) -> dict[str, bytes]:
    """Load *only* reviewed, byte-identical files. Other paths never enter the build."""
    expected = manifest("inputs.sha256")
    blobs = source_blobs()
    if expected.keys() != blobs.keys() or len(expected) != 1094:
        raise ValueError("incomplete v1.5.3 input inventory")
    result = {}
    for path, digest in expected.items():
        if not (path == "LICENSE-UPSTREAM" or
                (path.startswith(ASSETS + "textures/block/") and path.endswith(".png")) or
                (path.startswith((ASSETS, DATA, "data/minecraft/tags/")) and path.endswith(".json"))):
            raise ValueError(path)
        filename = (root / path).resolve()
        filename.relative_to(root.resolve())
        raw = filename.read_bytes()
        header = f"blob {len(raw)}\0".encode("ascii")
        if (hashlib.sha256(raw).hexdigest() != digest or
                hashlib.sha1(header + raw, usedforsecurity=False).hexdigest() != blobs[path]):
            raise ValueError(f"unreviewed bytes for {path}")
        result[path] = raw
    return result


def encode(obj: dict) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def ingredient(obj: dict) -> str:
    if list(obj) == ["item"]:
        return obj["item"]
    if list(obj) == ["tag"]:
        return "#" + obj["tag"]
    raise ValueError(obj)


def convert(raw: dict[str, bytes]) -> dict[str, bytes]:
    out = {}
    tables = {path: json.loads(data.decode("utf-8-sig"))
              for path, data in raw.items() if path.endswith(".json")}
    for path, data in raw.items():
        if path not in tables:
            out[path] = data
            continue
        obj = tables[path]
        stem = Path(path).stem
        if path.startswith(DATA + "recipe/"):
            if "key" in obj:
                obj["key"] = {k: ingredient(v) for k, v in obj["key"].items()}
            else:
                obj["ingredients"] = [ingredient(v) for v in obj["ingredients"]]
        elif path.startswith(DATA + "loot_table/"):
            for pool in obj["pools"]:
                if pool.pop("conditions") != [{"condition": "minecraft:survives_explosion"}]:
                    raise ValueError(path)
                pool["condition"] = {"type": "minecraft:survives_explosion"}
        elif path.startswith(STATES):
            # Marrow gates real vanilla light emission on the built-in lit property.
            if "on=true" in obj.get("variants", {}):
                obj["variants"] = {k.replace("on=", "lit="): v for k, v in obj["variants"].items()}
            out[ASSETS + "items/" + stem + ".json"] = encode({
                "model": {"type": "minecraft:model", "model": f"simplylight:item/{stem}"}
            })
        elif path.startswith(BLOCKS):
            obj.pop("render_type", None)
            if obj.get("loader") == "neoforge:composite":
                # The original layers share the same colored atlas sprite. Give the
                # glass its own material so only the outer shell uses translucency.
                parts = obj["children"]
                base, glass = (parts[k]["parent"].split("/", 1)[1] for k in obj["item_render_order"])
                material = tables[BLOCKS + base + ".json"]["textures"]
                overlay = tables[BLOCKS + glass + ".json"]["textures"]
                if material["main"] != overlay["main"]:
                    raise ValueError(path)
                obj = {"parent": "minecraft:block/block", "ambientocclusion": False,
                       "textures": {**material, "glass": {"sprite": overlay["main"], "force_translucent": True}}}
                if stem == "lightbulb":
                    shell = json.loads(json.dumps(tables[BLOCKS + glass + ".json"]["elements"]))
                    for element in shell:
                        for face in element["faces"].values():
                            face["texture"] = "#glass"
                    obj["elements"] = tables[BLOCKS + base + ".json"]["elements"] + shell
                else:
                    obj["parent"] = "simplylight:block/lightbulb"
            elif stem.startswith(("lightbulb_base", "lightbulb_glow")):
                continue  # Inlined by the composite model conversion.
            if obj.get("parent", "").startswith("block/"):
                obj["parent"] = "minecraft:" + obj["parent"]
        elif path.startswith(ASSETS + "lang/"):
            obj = {k: v for k, v in obj.items() if not k.startswith(("simplylight.gui.", "simplylight.pack."))}
            # Native tooltip components accept a translation key but no arguments.
            # Resolve the two static arguments within each locale before packing.
            english = tables[ASSETS + "lang/en_us.json"]
            for key, text in obj.items():
                if "%s" in text:
                    arg = "simplylight.key.shift" if key == "simplylight.shift" else "simplylight.redstone"
                    obj[key] = text.replace("%s", obj.get(arg, english[arg]))
            if stem == "en_no":
                path = ASSETS + "lang/nb_no.json"
        out[path] = encode(obj)
    # Only collision-bearing families participate in the 26.4.1 motion maps.
    families = ("lamp_off", "lamp_on", "panel", "slab", "rod", "post")
    solids = sorted(block for f in families for block in tables[DATA + "tags/item/any_" + f + ".json"]["values"])
    out["data/minecraft/tags/block/blocks_motion_no_leaves.json"] = encode({"replace": False, "values": solids})
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory of cleared assets, data and LICENSE-UPSTREAM")
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    out = convert(sources(args.source))
    for path, data in out.items():
        filename = MOD / path
        if args.check:
            if filename.read_bytes() != data:
                raise ValueError(f"stale output {path}")
        else:
            filename.parent.mkdir(exist_ok=True, parents=True)
            filename.write_bytes(data)
    inventory = "".join(f"{hashlib.sha256(data).hexdigest()}  {path}\n"
                        for path, data in sorted(out.items()))
    target = ROOT / "docs" / "resources.sha256"
    if args.check:
        if target.read_text() != inventory:
            raise ValueError("stale output manifest")
    else:
        target.write_text(inventory)
    print(f"{len(out)} verified outputs")


if __name__ == "__main__":
    main()
