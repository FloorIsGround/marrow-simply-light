#!/usr/bin/env python3
"""Exercise switches, pistons, water, drops and chunk persistence on an isolated fleet server."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ERRORS = ("re:ERROR|FATAL|QUARANTINED|TRAP_|CMD_EXEC_FAIL|Unknown block type|Unknown item|"
          "Unknown or incomplete command|Failed to parse|Can.t load tag|Couldn.t parse|SL_FAIL")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosts", required=True, help="comma-separated fleet hosts")
    parser.add_argument("--probe", action="store_true", help="fuse a disposable second mod to check states, loot and recipes")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "server")
    args = parser.parse_args()
    run = ["marrow-fleet", "run", "--hosts", args.hosts, "--schedule", "queue",
           "--max-concurrency", "1", "--mod", str(ROOT / "mod"), "--marrow-runtime", "0.3.25",
           "--kind", "server", "--out-dir", str(args.output), "--timeout", "420",
           "--stop-timeout", "100", "--cmd-delay", "0.6", "--post-cmd-wait", "2",
           "--level-type", "default", "--level-seed", "42",
           "--expect-log", "Simply Light 0.1.0 ready", "--forbid-log", ERRORS,
           "--restart", "--restart-expect-log", "Simply Light 0.1.0 ready",
           "--restart-forbid-log", ERRORS]
    stage = ""

    def command(text: str) -> None:
        run.extend(["--restart-cmd" if stage else "--server-cmd", text])

    def test(label: str, condition: str) -> None:
        command(f"execute {condition} run say SL_OK_{label}_PASS")
        run.extend([f"--{stage}expect-log", f"[Server] SL_OK_{label}_PASS"])

    def lamps(label: str, power: bool) -> None:
        a, b = ("true", "false") if power else ("false", "true")
        test(label, f"if block 1 220 1 simplylight:illuminant_block[lit={a}] "
             f"if block 3 220 1 simplylight:illuminant_red_block_on[lit={b}]")

    command("forceload add 0 0")
    command("fill 0 217 0 12 217 12 minecraft:stone")
    command("setblock 1 220 1 simplylight:illuminant_block")
    command("setblock 3 220 1 simplylight:illuminant_red_block_on")
    lamps("UNPOWERED", False)
    command("setblock 2 220 1 redstone_block")
    lamps("DIRECT", True)
    command("setblock 2 220 1 air")
    lamps("REMOVED", False)
    command("setblock 2 219 1 stone")
    command("setblock 2 220 1 redstone_torch")
    lamps("TORCH", True)
    command("setblock 2 220 1 stone")
    command("setblock 2 221 1 lever[face=floor,powered=true]")
    # A command-set lever skips the use action that notifies its supporting block.
    # Force both lamps to resample using a separate, unpowered neighbor change.
    command("setblock 1 221 1 glass")
    command("setblock 3 221 1 glass")
    lamps("STRONG", True)
    command("setblock 2 221 1 air")
    command("setblock 1 221 1 air")
    command("setblock 3 221 1 air")
    lamps("STRONG_OFF", False)
    command("setblock 2 221 1 redstone_block")
    command("setblock 2 220 1 andesite")
    lamps("WEAK_THROUGH_STONE", False)
    command("setblock 2 221 1 air")
    command("setblock 2 218 1 stone")
    command("setblock 2 219 1 redstone_torch")
    lamps("INDIRECT_TORCH", True)
    command("setblock 2 219 1 redstone_block")
    command("setblock 2 220 1 redstone_wire[east=side,west=side]")
    lamps("WIRE", True)
    command("tick freeze")
    command("setblock 2 219 1 stone")
    command("tick step 2")
    lamps("STEPPED", False)
    command("tick unfreeze")
    command("setblock 2 219 1 redstone_block")
    lamps("RESUMED", True)
    command("setblock 7 220 1 simplylight:lamp_post[waterlogged=true]")
    test("SINGLE_PART", "if block 7 220 1 simplylight:lamp_post[waterlogged=true] "
         "if block 7 221 1 air if block 7 222 1 air")
    command("setblock 7 221 1 simplylight:lamp_post[position=middle]")
    command("setblock 7 222 1 simplylight:lamp_post[position=top,lit=true]")
    command("setblock 7 221 1 air destroy")
    test("TEARDOWN", "if block 7 220 1 air if block 7 222 1 air")
    test("DROP", 'if items entity @e[type=item,limit=1,x=7,y=217,z=1,distance=..6] contents simplylight:lamp_post[count=1]')
    command("setblock 10 222 4 piston[facing=east]")
    command("setblock 11 221 4 simplylight:lamp_post_blue")
    command("setblock 11 222 4 simplylight:lamp_post_blue[position=middle]")
    command("setblock 11 223 4 simplylight:lamp_post_blue[position=top,lit=true]")
    command("setblock 9 222 4 redstone_block")
    test("PISTON", "if block 10 222 4 piston[extended=true] if block 11 222 4 piston_head "
         "if block 11 221 4 air if block 11 223 4 air if block 12 222 4 air")
    # Replacing a section must respect the replacement and the next column.
    for y in (218, 221):
        for n, part in enumerate(("bottom", "middle", "top")):
            command(f"setblock 13 {y + n} 12 simplylight:lamp_post_lime[position={part}]")
    command("setblock 13 219 12 stone")
    test("REPLACED", "if block 13 218 12 air if block 13 219 12 stone if block 13 220 12 air")
    test("STACKED", "if block 13 221 12 simplylight:lamp_post_lime[position=bottom] "
         "if block 13 222 12 simplylight:lamp_post_lime[position=middle] "
         "if block 13 223 12 simplylight:lamp_post_lime[position=top,lit=true]")
    command("setblock 5 218 5 simplylight:edge_light_top_purple[north=true,east=true,west=false,south=false,waterlogged=false]")
    test("EDGE_INITIAL", "if block 5 218 5 simplylight:edge_light_top_purple[north=true,east=true,west=false,south=false]")
    command("fill 10 218 10 12 218 12 glass")
    command("setblock 11 218 11 simplylight:illuminant_slab_gray[facing=east,waterlogged=true]")
    command("setblock 8 218 8 simplylight:lamp_post_pink")
    command("setblock 8 219 8 simplylight:lamp_post_pink[position=middle]")
    command("setblock 8 220 8 simplylight:lamp_post_pink[position=top]")
    command("setblock 2 218 8 simplylight:rodlamp")
    test("ROD_DEFAULT", "if block 2 218 8 simplylight:rodlamp[axis=x,waterlogged=false]")
    test("HEAD", "if block 8 220 8 simplylight:lamp_post_pink[position=top,lit=true]")
    test("EDGE_SAVED", "if block 5 218 5 simplylight:edge_light_top_purple[north=true,east=true,west=false,south=false]")
    if args.probe:
        command("slverify")
        run.extend(["--expect-log", "SL_VERIFIED"])
    command("save-all flush")
    stage = "restart-"
    command("forceload query 0 0")
    lamps("RELOADED", True)
    test("EDGE_RELOADED", "if block 5 218 5 simplylight:edge_light_top_purple[north=true,east=true,west=false,south=false]")
    test("SLAB_RELOADED", "if block 11 218 11 simplylight:illuminant_slab_gray[facing=east,waterlogged=true]")
    test("POST_RELOADED", "if block 8 220 8 simplylight:lamp_post_pink[position=top,lit=true]")
    command("setblock 8 220 8 air destroy")
    test("BREAK_RELOADED", "if block 8 218 8 air if block 8 219 8 air")
    command("setblock 2 219 1 stone")
    lamps("RELOADED_OFF", False)
    if not args.probe:
        raise SystemExit(subprocess.call(run))
    # Repeated --mod flags create separate fleet jobs. Stage one combined source.
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "sl-suite"
        shutil.copytree(ROOT / "mod", bundle / "simply-light")
        shutil.copytree(ROOT / "tests" / "probe", bundle / "sl-probe")
        run[run.index("--mod") + 1] = str(bundle)
        raise SystemExit(subprocess.call(run))


if __name__ == "__main__":
    main()
