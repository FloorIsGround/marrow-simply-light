#!/usr/bin/env bash
# Keep generated dispatch tables, caches and native binaries out of the source.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
: "${MARROW_SDK:?set MARROW_SDK to the Marrow 0.3.25 sdk directory}"
: "${MARROW_LIB:?set MARROW_LIB to the matching Marrow runtime library}"
[[ "$(marrow --version)" == 'marrow 0.3.2'[56] ]] || { echo 'Use marrow 0.3.25 or 0.3.26' >&2; exit 1; }
[[ "$(blood --version)" == 'blood 0.0.26 '* ]] || { echo 'Use Blood 0.0.26' >&2; exit 1; }
python3 "$root/tools/verify.py"
python3 "$root/tools/dispatch.py" --check
python3 "$root/tests/client.py" all --validate-only
"$root/tools/blood.sh"
mkdir -p "$root/build"
out=$(mktemp -d "$root/build/check.XXXXXX")
cd "$out"
db="$out/db"
# A checkout discovered as a pack must not include the developer-only probe.
marrow check "$root" --json > checkout.json
marrow check "$root/mod" --blood --sandbox --strict-wiring --check-textures --check-animations --db "$db"
marrow check "$root/tests/probe" --blood --sandbox --strict-wiring --db "$out/probe-db"
marrow test "$root/mod" --db "$db"
marrow pack "$root/mod" --no-shrink -o "$out/dist" --db "$db"
python3 "$root/tools/verify.py" --packages "$out/dist"
marrow inspect "$out/dist/"*.marrow --members --json > pack.json
marrow fuse "$root/mod" -o "$out/simply-light.clot" --compile --sandbox --check-sides --exclude-tests --db "$db"
marrow inspect "$out/simply-light.clot" --content --json > fused.json
marrow fuzz --clot "$out/simply-light.clot" --dll "$MARROW_LIB" --seed 20261229 \
    --runs 640 --steps 160 --fault-rate 0.125 --oracle strict --out-repro "$out/repros" --json > fuzz.json
python3 - <<'PY'
import json
import pathlib
checkout = json.loads(pathlib.Path("checkout.json").read_text())
if not checkout["ok"] or checkout["packages"] != 1 or checkout["edges"] != 2:
    raise SystemExit("expected only the gameplay mod at the checkout root")
unused = [pathlib.Path(p).name for p in checkout["asset_refs"]["unreferenced"]]
if len(unused) != 34 or [p for p in unused if not p.endswith("_ctm.png")] != ["glow.png"]:
    raise SystemExit(f"unexpected unreferenced textures {unused}")
pack = json.loads(pathlib.Path("pack.json").read_text())
fused = json.loads(pathlib.Path("fused.json").read_text())
if not (pack["ok"] and [m["id"] for m in pack["members"]] == ["simply-light"] and
        fused["ok"] and fused["digest_ok"] and fused["mod_count"] == 1 and
        fused["mc"] == "26.4.1" and fused["mrcp2"] == 234 and fused["mmdl"] == 498):
    raise SystemExit("pack or fused content failed validation")
d = json.loads(pathlib.Path("fuzz.json").read_text())
if not (d["ok"] and d["blocks_fuzzed"] == 160 and d["total_steps"] == 102400 and
        d["traps"] == 0 and not d["violations"]):
    raise SystemExit(d)
print("Strict conservation passed for all 160 blocks over 102,400 actions.")
PY
printf 'Verified build in %s\n' "$out"
