# Verification

## Scope

The reference is [Simply Light 1.5.3+1.21.1-b4](https://www.curseforge.com/minecraft/mc-mods/simply-light/files/6219029) under Minecraft 1.21.1, NeoForge 21.1.266 and Java 21.0.13. The port targets Minecraft 26.4.1 with Marrow 0.3.25 and Blood 0.0.26. See [provenance](provenance.md) for the exact reference digest and resource inventory.

Four headless reference GameTest runs used a mock player and public game interfaces. Observations included block and item registries, possible states, drops, picking, shapes, rotations, mirrors, power, obstruction, interactions, water, placement, crafting and item attributes. Only behavior and the approved data were used to write the port. The reference client was not captured. No game binaries, test worlds, player files or session logs are required to build this repository.

## Local checks

Run `BENCH=1 ./tools/check.sh` in a Bash environment with the [build prerequisites](../README.md#build-or-install), GNU sed, Python 3.10 or newer and libxxhash. The script creates disposable compiler workspaces and a unique directory under `build`. Omit `BENCH=1` to skip timing.

- `tools/verify.py` checks hashes, the complete resource inventory, models, sprite references, item definitions, loot, crafting, tags and localization. It also compares the packaged ZIP members and license files to the working tree.
- `tools/dispatch.py --check` regenerates the event routing table in memory from all ten family tags and rejects missing or colliding IDs.
- Blood check and lint passed. The standalone Blood suite passed twelve tests, including the reference lookup comparison. Marrow test passed the eleven shipping-package tests. These include simulation fixtures for world boundaries, strong versus weak power, source water, post cleanup, native tooltips, geometry and all 160 block and item pairs.
- Marrow check verified the SDK, sandbox, strict wiring and asset references. Pack and native fusion passed with side checks and tests excluded from fusion. Content inspection verified the digest, game version, one mod, 234 recipes and 498 model and item records.
- The local strict fuzzer exercised 160 block IDs over 640 runs of 160 steps. Seed 20261229 and a 0.125 fault rate produced 102,400 actions with zero traps and zero conservation violations. This checks the fuzz harness's conservation rules. Placement and rendering require the separate game runs below.

A clean export of the tracked files produced byte-identical source, asset and Linux native artifacts on the same machine. The following SHA-256 values identify those test builds. Native output can differ on another platform.

| File | SHA-256 |
| --- | --- |
| `simply-light-0.1.0.marrow` | `fef563fce29d45d5c6cea9f6b3c200e2329f55de699d8fa310457a5bc27718da` |
| `simply-light-assets-668673d9.zip` | `248421b2e4f1050c1711a82614c32df9f02fe8dc072d1d4b93f1fbe4a09a32b5` |
| `simply-light.clot` | `95829c0ee0864fe0f171aaccef7e883e7ccafdd645608bd9ba6b02ab37f414af` |

## Work per event

State lives in Minecraft block states. There is no tick hook, scheduled work, polling, block entity, global list of placed lamps or offline catch-up. Only full cubes request redstone neighbor events. Only posts request a clearance check. Break and placement callbacks filter unrelated IDs before querying the world. This leaves no simulated work to schedule across freeze, step, unload or resume.

The [Blood benchmark](../tests/bench.blood) measures family lookup only. It walks all 160 IDs interleaved with 160 known misses. The simple reference scans a cached list of the same hashes. The test first checks identical answers on all 320 inputs. A local optimized Linux x86-64 run used nine samples with a 100 ms warm-up and 80 ms minimum sample.

| Lookup | Median ns/iteration | p95 ns/iteration |
| --- | ---: | ---: |
| Generated hash switch | 3.16 | 3.57 |
| Linear scan | 42.12 | 49.33 |

This measures dispatch on one machine. Results vary with the host and do not predict server tick rate or frame rate.

## Running the game checks

The optional integration scripts need a configured `marrow-fleet` with disposable game slots and runtime 0.3.25. Supply fleet aliases for the appropriate host types. Jobs run sequentially. Never use an existing play world for the test mod.

```sh
python3 tests/client.py all --validate-only
python3 tests/server.py --probe --hosts "$SERVER_HOST"
python3 tests/client.py all --hosts "$CLIENT_HOST"
HOSTS="$LINUX_HOST" ./tests/remote.sh
marrow-fleet run --kind fuzz --mod mod --hosts "$FUZZ_HOSTS" --marrow-runtime 0.3.25 \
    --schedule queue --max-concurrency 1 --fuzz-runs 320 --fuzz-steps 100 \
    --fuzz-fault-rate 0.125 --seed 20261229 --timeout 300 --out-dir build/fleet-fuzz
python3 tests/palette.py build/clients/gallery/*/*/*/gallery.png \
    --edges build/clients/edges/*/*/*/edges.png \
    --catalog build/clients/catalog/*/*/*/creative.png \
    --multiplayer build/multiplayer/*/*/*/clients/*/powered.png
```

Select the current capture paths if multiple runs exist. The palette check needs Pillow. The other Python checks use the standard library. To repeat one scenario, replace `all` with its name. Passing `--output` to the Python game scripts or `OUTPUT` to the multiplayer script changes the artifact directory.

### Fleet fuzzing

Three further native runs used the fleet's automatic oracle on two Linux hosts and one Windows host. All three reported 160 of 160 block IDs exercised, 32,000 steps apiece, zero traps and zero violations. They used the same seed and fault rate, so these are platform replays of the same workload.

### Dedicated server

The full suite passed on separate Windows and Linux servers, including all 27 conditions per host and one clean restart on each.

[server.py](../tests/server.py) starts a clean world, sets up a loaded chunk, checks 21 conditions, flushes the save, restarts the same world and checks six more. The server only prints each pass marker from inside a successful Minecraft condition. The run rejects missing markers, errors, traps, quarantines, unresolved content and test failures on both starts.

The tests cover direct and inverted power, a torch, redstone dust, strong power through stone, weak power isolation, tick freeze and step, resuming, post teardown, piston destruction, one-item drops, replacement of a middle section beneath a second column, independent command sections, default rod orientation and persistence of powered, wet, oriented and multipart states.

With `--probe`, the runner stages the separate [probe](../tests/probe) alongside the shipping mod. Its operator-only command queries the live game. A successful run checked the following.

- All 2,048 reference states across sixteen colors resolved to matching block, item and pick identities, emission, fluid, hardness, collision presence, survival in air, block entity and tool requirements. Each loot roll gave exactly one matching item.
- For 64 dry shape representatives, the union of the live outline boxes matched an independent occupancy test at every one of the 4,096 sixteenth-block cell centers. Colliding shapes passed the same check on their collision boxes. The other shapes had empty collision lists. Each representative had the stone break sound, allowed hand harvesting and showed faster mining with a diamond pickaxe. Sample rotations and reflections covered a rod, a vertical slab and an edge.
- Ten bucket cases covered fill and pickup for every partial family, including all three post sections. The measured block light at the powered full lamp, post head, edge and air above the post was 15, 15, 14 and 14 respectively.
- The live crafting matcher produced the expected item counts and remainders for all 234 grids. These cover 184 shaped and 50 shapeless recipes. The probe constructs the grids independently of the shipped JSON.

### In-game client

[client.py](../tests/client.py) uses strict input and log checks. The offline client cannot query Microsoft account properties or Realms feature flags. The scripts allow the expected authentication messages and check for game and content errors separately. Screenshots and driver reports stay in the local output directory.

The following Windows client runs passed 1,249 driver checks in total, including setup, input actions, screenshots and assertions. No checks were skipped. Each scenario ran in its own disposable world.

| Scenario | Passed | Main checks |
| --- | ---: | --- |
| [placement](../tests/placement.json.txt) | 52 | Place a mixed group of lights, remove a temporary wall and view it by day and night |
| gallery | 411 | Resolve all 160 IDs and inspect all 192 placed blocks including three parts per column |
| water | 78 | Place every partial design into source water and place a slab in a level-one flowing stream |
| survival | 49 | Cancel an obstructed post without consuming it, use one item, dig the middle and recover one item. Inspect tooltips and combat attributes |
| directions | 189 | Use thirty real placements to cover all six faces for slabs, panels, fixtures, bulbs and rods. Remove support and query the resulting orientations |
| redstone | 31 | Click a floor lever twice and require opposite state changes in two lamps through a conducting block |
| catalog | 42 | Scroll the native creative tab and transfer the final yellow fixture to the hotbar |
| crafting | 63 | Combine four lime and four red lamps with blue dye in a crafting table. Invert one and require seven normal and one inverted blue lamp in the inventory |
| edges | 285 | Place both strips against all sixteen wall combinations and recheck after removing the walls |
| posts | 49 | Verify replaceable headroom, wet teardown, rejection at Y 318 and success with the top at Y 319 |

[palette.py](../tests/palette.py) also passed on the 1280×720 captures. It found 160 distinct item renders across overlapping creative inventory views, checked each visible side of 32 edge shapes and rejected missing-texture magenta. In the gallery it compared 144 painted faces with opaque points on the licensed source sprites, allowing nine levels per RGB channel after estimating directional shade from the white variant. For the translucent bulbs it checked hue, chroma and neutral brightness order across the sixteen colors.

### Remote client

[remote.sh](../tests/remote.sh) ran a Linux dedicated server and an independent client. All 34 steps passed with two successful joins, two clean disconnects and zero client traps. The client placed an orange column, a yellow rod and a cyan lamp on a power source. The server checked the three separate post sections, rod axis and powered lamp. After the client disconnected, the server removed the power source and verified that the lamp went dark. The reconnected client still saw the post and rod lit and the cyan lamp dark. The screenshot test compares the three objects across both client sessions.

An earlier run sent inputs during a terrain generation stall and missed the first post. The current test prepares a single platform before launch and waits for server-side items and client position before sending clicks.

## Compatibility notes

- The original namespace and all 160 item and block names are retained. Minecraft identifiers for the white versions have no color suffix. Porting worlds or mod-specific configuration from NeoForge is outside this project.
- The full lamps use Marrow's native `lit` property for real light emission in place of the reference's `on`. The inverted lamp defaults to lit. A post also has a native `lit` flag in addition to `position` and `waterlogged`. This permits 96 extra raw property combinations. Ordinary placement sets only the top to lit. For command edits specify both `position=top,lit=true` on a head and `lit=false` elsewhere. A command creates one section. A player places the complete post.
- Marrow 0.3.25 has one map color per block. A full lamp keeps its unpowered map color as redstone changes. The world texture and emitted light do change.
- The host reports partial blocks as non-occluding, including colliding slabs, panels, rods and columns. The reference allows those four to occlude. Face culling or lighting against adjacent blocks may differ. Collision and targeting geometry are checked separately.
- The port uses native inventory layout and Shift tooltips. Text comes from the translations. Styling is an independent interpretation. The standard dark gray Shift prompt has low contrast against the dark tooltip background.
- The base models and textures work without an external renderer. Optional connected textures and third-party recipe viewer extensions are not enabled. The gallery check verifies rendered colors and missing textures on the port. It cannot establish pixel parity with the original client.
