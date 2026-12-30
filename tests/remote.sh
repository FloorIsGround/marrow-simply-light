#!/usr/bin/env bash
# Dedicated server and one independent client in the same disposable Linux job.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
marrow-fleet run --hosts "${HOSTS:?set HOSTS to a Linux multiplayer fleet host}" --marrow-runtime 0.3.25 --schedule queue --max-concurrency 1 \
    --kind multiplayer --mod "$root/mod" --client "SLTester=$root/tests/remote.json.txt" \
    --mp-width 1280 --mp-height 720 --level-type default --level-seed 42 --timeout 480 \
    --server-cmd 'forceload add 8 8' --server-cmd 'fill 0 219 0 15 219 15 polished_deepslate' \
    --server-cmd 'setworldspawn 8 220 5' --server-cmd 'setblock 10 219 8 redstone_block' \
    --server-cmd 'time set 18000' --post-cmd-wait 3 \
    --stop-timeout 90 --cmd-delay 0.5 --expect-log 'Simply Light 0.1.1 ready' \
    --forbid-log 're:TRAP_|QUARANTINED|FATAL|/ERROR\]: (?!Failed to fetch (?:user properties|Realms feature flags))|Missing (?:texture|model)|Unable to load model|Unknown (?:block|item)|CMD_EXEC_FAIL|Failed to parse (?!into SignedJWT)' \
    --server-expect-log 'Simply Light 0.1.1 ready' --server-expect-log '[Server] SL_MP_UNPOWERED' \
    --server-forbid-log 're:ERROR|TRAP_|QUARANTINED|FATAL|Unknown (?:block|item)|Unknown or incomplete command|CMD_EXEC_FAIL|Failed to parse' \
    --out-dir "${OUTPUT:-$root/build/multiplayer}"
