#!/usr/bin/env bash
# Run the compiler against the mod in a disposable workspace, without editing the SDK.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
: "${MARROW_SDK:?set MARROW_SDK to the Marrow 0.3.25 sdk directory}"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
{
    echo 'Workspace { members: ['
    for dep in core/{abi_vtable,bcfg,math,pack,prim,wire} engine/theme game/{ai,combat,content,resource} sdk; do
        mkdir -p "$temp/packages/$(dirname "$dep")"
        cp -R "$MARROW_SDK/packages/$dep" "$temp/packages/$dep"
        printf '    "packages/%s",\n' "$dep"
    done
    echo '    "mod"'
    echo '] }'
} > "$temp/workspace.blood"
mkdir "$temp/mod"
cp -R "$root"/mod/{*.blood,src} "$temp/mod/"
cp "$root/tests/bench.blood" "$temp/mod/src/"
sed -i 's@"marrow.blood"@"mod/marrow.blood"@' "$temp/mod/package.blood"
cd "$temp"
db="${BLOOD_DB:-$temp/db}"
blood check simplylight --db "$db"
blood lint simplylight --db "$db"
blood test simplylight --db "$db" "$@"
if [[ "${BENCH:-0}" == 1 ]]; then
    blood bench mod/src/bench.blood --db "$db" --samples 9 --warmup-ms 100 --min-ms 80
fi
