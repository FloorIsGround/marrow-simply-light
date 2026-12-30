#!/usr/bin/env python3
"""Build and run strict Marrow client scenarios in disposable fleet slots."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PLACEMENT = ROOT / "tests" / "placement.json.txt"
COLORS = ("white orange magenta light_blue yellow lime pink gray light_gray cyan "
          "purple blue brown green red black").split()
FAMILIES = ["illuminant{}_block", "illuminant{}_block_on", "illuminant_slab{}", "illuminant_panel{}",
            "wall_lamp{}", "lightbulb{}", "rodlamp{}", "lamp_post{}", "edge_light{}", "edge_light_top{}"]
# Microsoft authentication is unavailable to the fleet's offline test clients.
FAIL = (r"re:TRAP_|QUARANTINED|FATAL|/ERROR\]: (?!Failed to fetch (?:user properties|Realms feature flags))"
        r"|Missing (?:texture|model)|Unable to load model|Unknown (?:block|item)|CMD_EXEC_FAIL"
        r"|Failed to parse (?!into SignedJWT)|Couldn.t (?:load|parse)|Can.t load tag|SL_FAIL")


class Scenario:
    def __init__(self, name: str):
        self.spec = json.loads(PLACEMENT.read_text())
        self.spec.update(id="simply_light_" + name, steps=[], timeout_ms=240000)
        self.spec["assertions"] = self.spec["assertions"][-2:]
        self.steps = self.spec["steps"]

    def cmd(self, text: str):
        self.steps.append(dict(type="cmd", text="/" + text))

    def wait(self, ticks: int = 10):
        self.steps.append(dict(type="wait", ticks=ticks))

    def act(self, kind: str, **params):
        self.steps.append(dict(type="act", body=dict(type=kind, **params)))

    def expect(self, pos, block, **props):
        check = dict(type="block_state", pos=pos, block=block)
        if props:
            check["props"] = props
        self.steps.append(check)

    def shot(self, name: str):
        self.wait(15)
        self.steps.append(dict(type="screenshot", save=name + ".png", non_blank=True))

    def place(self, pos, face, slot):
        self.act("place", pos=pos, face=face, hotbar_slot=slot)
        self.wait(9)

    def save(self, path: Path):
        path.write_text(json.dumps(self.spec, indent=2) + "\n")


def gallery(s: Scenario):
    """Set up and query all 192 cells, including each post's three positions."""
    s.cmd("fill -18 -61 -21 18 -61 3 minecraft:polished_deepslate")
    s.cmd("fill -17 -60 2 17 -46 2 minecraft:gray_concrete")
    s.cmd("tp @p 0.5 -60 -16 0 -13")
    s.cmd("time set 18000")
    rows = [(7, dict(position=p, lit=p == "top")) for p in ["bottom", "middle", "top"]]
    rows += [(6, dict(axis="y")), (3, dict(facing="north")), (2, dict(facing="north")),
             (0, dict(lit=False)), (1, dict(lit=True)), (5, dict(facing="north")),
             (4, dict(facing="north")), (8, dict(north=True, east=False, west=False, south=False)),
             (9, dict(north=True, east=False, west=False, south=False))]
    expected = []
    for i, color in enumerate(COLORS):
        x = 15 - 2 * i
        for j, (kind, props) in enumerate(rows):
            block = "simplylight:" + FAMILIES[kind].format("" if i == 0 else "_" + color)
            state = ",".join(f"{k}={str(v).lower()}" for k, v in props.items())
            s.cmd(f"setblock {x} {j - 60} 1 {block}[{state}]")
            expected.append(([x, j - 60, 1], block, props))
        s.wait(2)
    s.wait(30)
    s.act("key", code=290, action="tap")
    s.shot("gallery")
    for position, block, props in expected:
        s.expect(position, block, **props)


def water(s: Scenario):
    """Place the eight partial families into separate tanks of source water."""
    s.cmd("fill -10 -61 -5 14 -61 4 minecraft:smooth_stone")
    s.cmd("fill -9 -60 -1 9 -60 1 glass")
    s.cmd("tp @p 0.5 -60 -3 0 12")
    families = ["illuminant_slab", "illuminant_panel", "wall_lamp", "lightbulb",
                "edge_light", "edge_light_top", "rodlamp", "lamp_post"]
    for i, family in enumerate(families):
        x = 7 - i * 2
        item = "simplylight:" + family + "_cyan"
        s.cmd(f"item replace entity @p hotbar.{i} with {item}")
        s.cmd(f"setblock {x} -60 0 water")
    s.wait()
    for i, family in enumerate(families):
        x = 7 - i * 2
        item = "simplylight:" + family + "_cyan"
        s.cmd(f"tp @p {x + 0.5} -59 -0.5 0 70")
        s.wait(6)
        s.place([x, -61, 0], "up", i)
        s.expect([x, -60, 0], item, waterlogged=i < 6)
    s.expect([-7, -59, 0], "simplylight:lamp_post_cyan", position="middle", waterlogged=False)
    s.expect([-7, -58, 0], "simplylight:lamp_post_cyan", position="top", waterlogged=False, lit=True)
    # A sustained stream into a neighboring cell must not turn into a source.
    s.cmd("fill 10 -60 -1 13 -60 1 glass")
    s.cmd("setblock 11 -60 0 air")
    s.cmd("setblock 12 -60 0 water")
    s.cmd("tp @p 11.5 -59 -0.5 0 70")
    s.wait(22)
    s.expect([11, -60, 0], "minecraft:water", level=1)
    s.place([11, -61, 0], "up", 0)
    s.expect([11, -60, 0], "simplylight:illuminant_slab_cyan", facing="up", waterlogged=False)
    s.cmd("tp @p 0.5 -59 -5 0 20")
    s.act("select_hotbar", slot=8)
    s.shot("water")


def survival(s: Scenario):
    s.cmd("fill -5 -61 -5 5 -61 5 stone")
    s.cmd("tp @p 0.5 -60 -2.5 0 26")
    s.cmd("setblock 0 -58 0 stone")
    s.cmd("gamemode survival @p")
    s.cmd("item replace entity @p hotbar.0 with simplylight:lamp_post_pink")
    s.wait(15)
    s.place([0, -61, 0], "up", 0)
    s.expect([0, -60, 0], "minecraft:air")
    s.expect([0, -59, 0], "minecraft:air")
    s.expect([0, -58, 0], "minecraft:stone")
    s.cmd("execute if items entity @p hotbar.0 simplylight:lamp_post_pink[count=1] run setblock 0 -58 0 air")
    s.wait()
    s.expect([0, -58, 0], "minecraft:air")
    s.place([0, -61, 0], "up", 0)
    s.expect([0, -60, 0], "simplylight:lamp_post_pink", position="bottom")
    s.expect([0, -59, 0], "simplylight:lamp_post_pink", position="middle")
    s.expect([0, -58, 0], "simplylight:lamp_post_pink", position="top", lit=True)
    s.cmd("execute unless items entity @p hotbar.0 * run setblock 1 -61 0 green_concrete")
    s.wait()
    s.expect([1, -61, 0], "minecraft:green_concrete")
    s.act("dig", pos=[0, -59, 0], face="north", timeout_ticks=120)
    s.wait(45)
    for y in [-60, -59, -58]:
        s.expect([0, y, 0], "minecraft:air")
    s.cmd("tp @p 0.5 -60 0.5")
    s.wait(24)
    s.cmd("execute if items entity @p hotbar.0 simplylight:lamp_post_pink[count=1] run setblock 2 -61 0 green_concrete")
    s.wait()
    s.expect([2, -61, 0], "minecraft:green_concrete")
    s.cmd("item replace entity @p hotbar.8 with simplylight:wall_lamp_light_blue")
    # Native inventory and mouse at the center of hotbar slot 0 in the 1280x720 fleet client.
    s.act("key", code=69, action="tap")
    s.wait(15)
    s.act("mouse_move", x=496, y=494, space="fb")
    s.shot("tooltip")
    s.act("key", code=340, action="down")
    s.shot("tooltip-shift")
    s.act("mouse_move", x=784, y=494, space="fb")
    s.shot("fixture-help")
    s.act("key", code=340, action="up")
    s.act("key", code=256, action="tap")


def directions(s: Scenario):
    """Real item placement on every face, followed by removing the supports."""
    s.cmd("fill -16 -61 -10 16 -61 6 stone")
    s.cmd("tp @p 0.5 -60 -2 0 10")
    names = ["illuminant_slab", "illuminant_panel", "wall_lamp", "lightbulb", "rodlamp"]
    dirs = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
            "east": (1, 0, 0), "west": (-1, 0, 0)}
    for i, name in enumerate(names):
        x = -12 + 6 * i
        block = "simplylight:" + name + "_magenta"
        s.cmd(f"tp @p {x + 0.5} -60 -2 0 0")
        s.cmd(f"setblock {x} -58 1 stone")
        s.cmd(f"item replace entity @p hotbar.{i} with {block}")
        s.wait()
        s.place([x, -58, 1], "down", i)
        s.cmd(f"setblock {x} -58 0 stone")
        s.cmd(f"tp @p {x + 0.5} -57 0.5 0 60")
        s.wait(7)
        s.place([x, -58, 1], "up", i)
        s.cmd(f"setblock {x} -58 0 air")
        for face, yaw in [("north", 0), ("south", 180), ("east", 90), ("west", -90)]:
            dx, _, dz = dirs[face]
            s.cmd(f"tp @p {x + 0.5 + 2.7 * dx} -60 {1.5 + 2.7 * dz} {yaw} -20")
            s.wait(7)
            s.place([x, -58, 1], face, i)
        s.cmd(f"setblock {x} -58 1 air")
        s.wait()
        for face, (dx, dy, dz) in dirs.items():
            props = dict(axis="x" if dx else "y" if dy else "z") if name == "rodlamp" else dict(facing=face)
            s.expect([x + dx, -58 + dy, 1 + dz], block, **props)
    s.cmd("tp @p 0.5 -60 -11 0 -4")
    s.act("select_hotbar", slot=8)
    s.shot("faces")


def redstone(s: Scenario):
    """Toggle a real floor lever over a conducting block in both directions."""
    s.cmd("fill -5 -61 -6 5 -61 6 smooth_stone")
    s.cmd("tp @p 0.5 -60 -2.5 0 10")
    s.cmd("setblock 0 -60 0 stone")
    s.cmd("setblock 0 -59 0 lever[face=floor,facing=north,powered=false]")
    s.cmd("item replace entity @p hotbar.0 with simplylight:illuminant_orange_block")
    s.cmd("item replace entity @p hotbar.1 with simplylight:illuminant_lime_block_on")
    s.wait()
    s.place([-1, -61, 0], "up", 0)
    s.place([1, -61, 0], "up", 1)
    s.act("select_hotbar", slot=8)
    s.wait()
    for i, powered in enumerate([False, True, False]):
        s.expect([0, -59, 0], "minecraft:lever", powered=powered)
        s.expect([-1, -60, 0], "simplylight:illuminant_orange_block", lit=powered)
        s.expect([1, -60, 0], "simplylight:illuminant_lime_block_on", lit=not powered)
        if powered:
            s.shot("powered")
        if i < 2:
            # Face UVs count down from the top. Aim through the lever base.
            s.act("interact", pos=[0, -59, 0], face="north", hit_uv=[0.5, 0.8])
            s.wait(16)


def posts(s: Scenario):
    """Check replaceable headroom, wet teardown and both sides of the world-height limit."""
    s.cmd("fill -5 -61 -5 5 -61 5 stone")
    s.cmd("tp @p 0.5 -60 -2.5 0 20")
    s.cmd("item replace entity @p hotbar.0 with simplylight:lamp_post_green")
    s.cmd("fill -1 -60 -1 1 -58 1 glass")
    s.cmd("fill 0 -60 0 0 -58 0 water")
    s.cmd("tp @p 0.5 -57 -0.25 0 80")
    s.wait(14)
    s.place([0, -61, 0], "up", 0)
    for n, part in enumerate(("bottom", "middle", "top")):
        s.expect([0, -60 + n, 0], "simplylight:lamp_post_green", position=part, lit=n == 2, waterlogged=False)
    for n, part in enumerate(("bottom", "middle", "top")):
        s.cmd(f"setblock 0 {n - 60} 0 simplylight:lamp_post_green[position={part},waterlogged=true,lit={'true' if n == 2 else 'false'}]")
    s.cmd("setblock 0 -60 -1 air")
    s.cmd("tp @p 0.5 -60 -2.5 0 20")
    s.act("select_hotbar", slot=8)
    s.wait(12)
    for n in range(3):
        s.expect([0, -60 + n, 0], "simplylight:lamp_post_green", waterlogged=True)
    s.act("dig", pos=[0, -60, 0], face="north", timeout_ticks=120)
    s.wait(15)
    s.expect([0, -60, 0], "minecraft:water", level=0)
    s.expect([0, -59, 0], "minecraft:air")
    s.expect([0, -58, 0], "minecraft:air")
    s.cmd("fill -5 316 -5 5 316 5 stone")
    s.cmd("setblock 0 317 0 stone")
    s.cmd("tp @p 0.5 317 -2.5 0 15")
    s.wait(18)
    s.place([0, 317, 0], "up", 0)
    s.expect([0, 318, 0], "minecraft:air")
    s.expect([0, 319, 0], "minecraft:air")
    s.cmd("setblock 0 317 0 air")
    s.wait()
    s.place([0, 316, 0], "up", 0)
    for n, part in enumerate(("bottom", "middle", "top")):
        s.expect([0, 317 + n, 0], "simplylight:lamp_post_green", position=part, lit=n == 2, waterlogged=False)
    s.cmd("tp @p 0.5 317 -4 0 1")
    s.act("select_hotbar", slot=8)
    s.shot("ceiling")


def edges(s: Scenario):
    """Place both strips for every wall combination and remove the temporary walls."""
    s.cmd("fill -16 -61 -10 16 -61 10 polished_deepslate")
    s.cmd("time set 18000")
    s.cmd("item replace entity @p hotbar.0 with simplylight:edge_light_lime")
    s.cmd("item replace entity @p hotbar.1 with simplylight:edge_light_top_orange")
    neighbors = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
    cases = []
    for mask in range(16):
        z = -7 + 5 * (mask // 4)
        for slot, block in enumerate(("edge_light_lime", "edge_light_top_orange")):
            x = -14 + (mask % 4) * 8 + slot * 4
            props = {}
            for side, (name, (dx, dz)) in enumerate(neighbors.items()):
                props[name] = bool(mask & (1 << side))
                if props[name]:
                    s.cmd(f"setblock {x + dx} -60 {z + dz} glass")
                elif name == "south" and mask:
                    s.cmd(f"setblock {x} -60 {z + 1} stone_slab")
            s.cmd(f"tp @p {x + 0.5} -59 {z - 0.5} 0 70")
            s.wait(12)
            s.place([x, -61, z], "up", slot)
            target = [x, -60, z], "simplylight:" + block, props
            cases.append(target)
            s.expect(target[0], target[1], **props)
    s.cmd("fill -16 -60 -9 16 -60 10 air replace glass")
    s.cmd("fill -16 -60 -9 16 -60 10 air replace stone_slab")
    s.wait(20)
    for pos, block, props in cases:
        s.expect(pos, block, **props)
    s.cmd("gamemode spectator @p")
    s.cmd("tp @p 0.5 -42 1 0 90")
    s.act("key", code=290, action="tap")
    s.shot("edges")


def crafting(s: Scenario):
    """Use the three-by-three grid, transfer both results and verify exact counts."""
    s.cmd("fill -5 -61 -5 5 -61 5 stone")
    s.cmd("tp @p 0.5 -60 -2.5 0 20")
    s.cmd("setblock 0 -60 0 crafting_table")
    s.cmd("gamemode survival @p")
    s.cmd("item replace entity @p hotbar.0 with simplylight:illuminant_lime_block 4")
    s.cmd("item replace entity @p hotbar.1 with simplylight:illuminant_red_block 4")
    s.cmd("item replace entity @p hotbar.2 with blue_dye")
    s.act("select_hotbar", slot=8)
    s.wait()
    s.act("interact", pos=[0, -60, 0], face="north")
    s.wait(18)

    def click(x, y, button="left"):
        s.act("click", x=x, y=y, button=button, space="fb")
        s.wait(3)

    for hotbar, cells in [(496, (0, 1, 2, 3)), (532, (5, 6, 7, 8))]:
        click(hotbar, 494)
        for i in cells:
            click(540 + 36 * (i % 3), 244 + 36 * (i // 3), "right")
    click(568, 494)
    click(576, 280)
    s.act("mouse_move", x=728, y=280, space="fb")
    s.shot("dye")
    click(728, 280)
    click(604, 494)
    # Put one of the eight blue blocks back in the grid to invert it.
    click(604, 494)
    click(540, 244, "right")
    click(604, 494)
    s.act("mouse_move", x=728, y=280, space="fb")
    s.shot("invert")
    click(728, 280)
    click(640, 494)
    s.act("key", code=256, action="tap")
    s.wait()
    s.cmd("execute unless items entity @p hotbar.0 * unless items entity @p hotbar.1 * "
          "unless items entity @p hotbar.2 * if items entity @p hotbar.3 simplylight:illuminant_blue_block[count=7] "
          "if items entity @p hotbar.4 simplylight:illuminant_blue_block_on[count=1] run setblock 0 -60 0 green_concrete")
    s.wait()
    s.expect([0, -60, 0], "minecraft:green_concrete")


def catalog(s: Scenario):
    """Inspect the native creative inventory's tab layout."""
    s.cmd("tp @p 0.5 -60 -2.5 0 10")
    s.wait(12)
    s.act("key", code=69, action="tap")
    s.wait(15)
    s.act("click", x=814, y=144, button="left", space="fb")
    s.wait(10)
    s.act("mouse_move", x=470, y=200, space="fb")
    s.shot("creative-tab")
    s.act("click", x=470, y=200, button="left", space="fb")
    s.wait(10)
    s.act("mouse_move", x=400, y=300, space="fb")
    s.shot("creative")
    for i, label in enumerate(("creative-middle", "creative-lower", "creative-end")):
        s.act("scroll", x=600, y=342, dy=-5 if i < 2 else -12, space="fb")
        s.wait(25)
        s.act("mouse_move", x=400, y=300, space="fb")
        s.shot(label)
    # 160 sorted entries fill 17 rows plus seven slots. Transfer the final
    # fixture through Minecraft's own hotbar shortcut, then check the item.
    s.act("mouse_move", x=694, y=422, space="fb")
    s.shot("creative-last")
    s.act("key", code=49, action="tap")
    s.wait(8)
    s.act("key", code=256, action="tap")
    s.wait()
    s.cmd("execute if items entity @p hotbar.0 simplylight:wall_lamp_yellow run setblock 0 -60 0 green_concrete")
    s.wait()
    s.expect([0, -60, 0], "minecraft:green_concrete")


def main():
    cases = {"placement": None, "gallery": gallery, "water": water, "survival": survival, "directions": directions,
             "redstone": redstone, "catalog": catalog, "crafting": crafting, "edges": edges, "posts": posts}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=[*cases, "all"])
    parser.add_argument("--hosts", help="comma-separated fleet hosts")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "clients")
    args = parser.parse_args()
    if not args.hosts and not args.validate_only:
        parser.error("specify --hosts for a fleet run")
    args.output.mkdir(parents=True, exist_ok=True)
    for name, build in cases.items():
        if args.case not in ("all", name):
            continue
        path = PLACEMENT
        if build:
            scenario = Scenario(name)
            build(scenario)
            path = args.output / f"{name}.json.txt"
            scenario.save(path)
        data = subprocess.check_output(["marrow", "e2e", "--scenario", str(path), "--strict-input", "--validate", "--json"])
        report = json.loads(data)
        if report["failed"] or report["skipped"]:
            raise SystemExit(report)
        print(f"Validated {name} with {report['passed']} steps", flush=True)
        if args.validate_only:
            continue
        run = ["marrow-fleet", "run", "--hosts", args.hosts, "--schedule", "queue", "--max-concurrency", "1",
               "--marrow-runtime", "0.3.25", "--mod", str(ROOT / "mod"), "--kind", "client", "--scenario", str(path),
               "--expect-log", "Simply Light 0.1.1 ready", "--forbid-log", FAIL,
               "--timeout", "480", "--out-dir", str(args.output / name)]
        for step in json.loads(path.read_text())["steps"]:
            if step["type"] == "screenshot":
                run.extend(["--expect-shot", step["save"]])
        status = subprocess.call(run)
        if status:
            raise SystemExit(status)


if __name__ == "__main__":
    main()
