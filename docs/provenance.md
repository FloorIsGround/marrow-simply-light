# Source and licensing

This is an independent Blood implementation of [Simply Light](https://github.com/Flanks255/simplylight) by Flanks255. It is unofficial. The original project and this port are MIT licensed.

## Reference version

The reference was the supplied [Simply Light 1.5.3+1.21.1-b4 NeoForge build](https://www.curseforge.com/minecraft/mc-mods/simply-light/files/6219029) for Minecraft 1.21.1. Its SHA-256 is `6d791f98671c1a5facc8f240c28944d0c7a2a6a635a5d0c5bf4d97a9f3b7a3a0`. The public source of the permitted resources is [tag v1.5.3 at 88939c1](https://github.com/Flanks255/simplylight/tree/88939c13dc077a2712e593a649c23a295936c844). The [upstream MIT license](https://github.com/Flanks255/simplylight/blob/88939c13dc077a2712e593a649c23a295936c844/LICENSE) is reproduced in full in [LICENSE-UPSTREAM](../mod/LICENSE-UPSTREAM).

The port uses the [public feature description](https://github.com/Flanks255/simplylight/blob/88939c13dc077a2712e593a649c23a295936c844/README.md), the cleared declarative resources and public game behavior observed with the supplied build. The Blood code and tests were written independently. No Java source, translated implementation or decompiled code was used. Neither the original archive nor vanilla art is distributed. Vanilla resources are referenced by identifier.

Thanks to Flanks255 and the [Simply Light contributors](https://github.com/Flanks255/simplylight/graphs/contributors), including 016Nojr, paladini-maker, momo-i, Aemande123 and vanja-san. See [NOTICE](../mod/NOTICE) and the [port license](../LICENSE).

## File inventory

The input allowlist contains 150 block textures, 943 declarative JSON files and the license. Each was matched to the upstream Git blob at the pinned commit. [inputs.git-blobs](inputs.git-blobs) gives the exact paths in the pinned tree. There are 168 files under `src/main/resources/`, 925 under `src/generated/resources/` and the root `LICENSE`. Git blob IDs include the type and length header. [inputs.sha256](inputs.sha256) gives SHA-256 digests of the raw bytes after stripping those two resource prefixes and naming the license `LICENSE-UPSTREAM`.

[resources.sha256](resources.sha256) covers every shipped asset and data file plus the upstream license, with paths relative to [mod](../mod). All PNGs are byte-identical. The 33 optional connected-texture sprites and the spare glow sprite remain in the inventory. The base models use 116 sprites. No GUI textures, logos or third-party rendering libraries are included.

## Data migration

- The converter creates 160 current item definitions retaining the original item models, display transforms and custom geometry. It qualifies vanilla parent references and changes full-block variants from `on` to Marrow's native `lit` property.
- Each NeoForge bulb composite becomes a native two-material model. Base and translucent shell use the same source sprite. The 32 old component models are inlined or inherited. No external loader is required.
- Shaped keys and shapeless ingredients become item identifiers or tag references. The 160 loot tables use the current singular explosion condition. The original output counts, tags and random sequence identifiers remain intact.
- Seven translation files are retained, with Norwegian moved to `nb_no`. Fixed Shift and redstone arguments are resolved in each locale. Removed text belongs to the upstream GUI or pack settings. Minecraft supplies English fallback for incomplete translations.

## Reproduction

Gameplay and ordinary builds require no upstream download. To audit the distributed data locally, run `python3 tools/verify.py`. The tool checks hashes, model ancestry, face texture slots, loot, recipe coverage and tags.

To reproduce the conversion, supply a directory laid out exactly like the allowlist, with the pinned license named `LICENSE-UPSTREAM`. Run `python3 tools/convert.py RESOURCE_DIRECTORY --check`. Omitting `--check` writes the outputs. The converter reads just those allowlisted paths and refuses changed inputs. `python3 tools/dispatch.py --check` separately validates the generated Blood identifier switch against the ten family tags using the system xxHash library.
