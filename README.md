# Simply Light for Marrow

An unofficial Blood port of [Flanks255’s Simply Light](https://www.curseforge.com/minecraft/mc-mods/simply-light) for Minecraft **26.4.1** and **Marrow 0.3.26**. The mod adds 160 lights, with ten designs in each of the sixteen dye colors. It uses the original MIT-licensed block textures and adapted models.

<!-- release-gallery -->
![Redstone lights all sixteen colors of illuminant blocks at the end of the hall.](docs/media/spectrum.png)

[Download 0.1.0](https://github.com/FloorIsGround/marrow-simply-light/releases/tag/v0.1.0) · Install on both client and server · [Release checks](release/README.md)

<details>
<summary>More gameplay screenshots</summary>

![The same wall without redstone power. The posts, floor lights and rods stay on.](docs/media/unpowered.png)

The same wall without redstone power. The posts, floor lights and rods stay on.

![Orange and light blue lamp posts line the aisle beneath magenta rods.](docs/media/posts.png)

Orange and light blue lamp posts line the aisle beneath magenta rods.

</details>

<!-- /release-gallery -->

## Heightmaps in 0.1.1

The 96 colliding blocks across all 16 colors now count toward motion heightmaps. This includes both solid lamp families, slabs, panels, rods and posts. Fixtures, bulbs and both edge lights still allow movement through them. The tag adds to Minecraft’s defaults. In an existing world, an old heightmap can persist until a block update causes the column to be recalculated.

## Playing

The **Simply Light** creative tab contains the complete set. Hover over a light and hold Shift for placement or power instructions. The colors belong to the materials. Light levels use Minecraft’s own light engine.

| Light | Behavior | Block light |
| --- | --- | --- |
| Illuminant block | Lights when powered | 0 or 15 |
| Inverted block | Lights without power | 15 or 0 |
| Slab | Half a block, mounts on any face | 15 |
| Panel | Quarter of a block, mounts on any face | 15 |
| Fixture | Wall, floor and ceiling models | 15 |
| Bulb | Small, non-colliding light | 14 |
| Rod | Follows the clicked axis | 15 |
| Column | Three blocks high, drops one item when broken | 15 at the top |
| Lower edge | One-pixel strip along the floor | 14 |
| Upper edge | One-pixel strip along the ceiling | 14 |

- Slabs, panels, fixtures, bulbs and rods keep their orientation when you remove the block you placed them against.
- Edge lights follow sturdy horizontal faces at placement. Use temporary walls to make a line or a corner, then remove them. With no walls the light forms a complete perimeter.
- Columns need two replaceable spaces above the base. Removing any section clears the other two. The 15 dyed columns retain their original main-hand combat modifiers.
- All eight partial designs accept water buckets. Slabs, panels, fixtures, bulbs and edges also keep source water when placed in it. Rods and columns displace water on initial placement.

## Crafting

The [234 recipes](mod/data/simplylight/recipe) work at a normal crafting table. To dye a batch, put eight lights from one family around a dye. The inputs can be different colors. Use white dye to return to the plain version.

| Output | Arrangement |
| --- | --- |
| 4 illuminant blocks | Stone in the four corners, glowstone on the four sides and redstone dust in the center |
| 4 inverted blocks | Use a redstone torch in place of the dust |
| 6 slabs | A row of three glowstone blocks over a row of three stone blocks |
| 6 panels | Three matching slabs in a row |
| 6 fixtures | A column of three stone blocks beside a column of one stone over two glowstone blocks |
| 8 bulbs | One glowstone block centered over three stone blocks |
| 8 rods | A column of three stone blocks with glowstone dust in the other six slots |
| 2 columns | Center an inverted block over a wall block over a row of three stone blocks |
| 6 lower edges | Three glowstone blocks in the middle row and stone in all four corners |
| 1 upper edge | One plain white lower edge |

Stone, wall blocks and dusts use the standard ingredient tags. Any color of inverted block works for a column.

Craft either full block alone to invert it. Two matching panels make one slab. The two white edges convert into each other before dyeing.

## Build or install

The mod source root is [mod](mod), and the same pack belongs on both the client and server. Only that directory is needed for play. [tests/probe](tests/probe) contains a separate developer test mod for disposable worlds.

Use Blood 0.0.26 and the matching Marrow 0.3.25 CLI, SDK and runtime library. Put their executables on your shell's PATH. Set `MARROW_SDK` to the runtime's `sdk` directory, `MARROW_LIB` to its native library, and `BLOOD_CC` to a compatible compiler. Run these commands from the checkout root.

```sh
mkdir -p build/dist
marrow check mod --blood --sandbox --strict-wiring --check-textures
marrow test mod
marrow pack mod --no-shrink -o build/dist
marrow fuse mod --compile --sandbox --exclude-tests -o build/simply-light.clot
```

Keep the generated `.marrow` file and its companion assets ZIP together when distributing the source pack. The compiled `.clot` targets the build platform. Install using Marrow's normal pack workflow. Keep both MIT notices with redistributions. No NeoForge archive, third-party renderer or separate tick library is required.

The mod registers static block data and reacts to placement, neighbor changes and committed removals. It stores everything in block states. There are no block entities, periodic scans, timers or offline jobs.

## Compatibility and tests

The target behavior is [Simply Light 1.5.3+1.21.1-b4](https://www.curseforge.com/minecraft/mc-mods/simply-light/files/6219029). The namespace remains `simplylight`. This is a fresh installation target. It does not migrate NeoForge saves. See [verification and known differences](docs/verification.md) for command properties, optional integrations, test coverage and reproduction.

## Credits

Original mod and artwork © 2018 Flanks255. Thanks to the [upstream contributors](https://github.com/Flanks255/simplylight/graphs/contributors). This port is independent and has no affiliation with the original project, Mojang or Microsoft.

[Port license](LICENSE) · [Upstream license](mod/LICENSE-UPSTREAM) · [Notices](mod/NOTICE) · [Resource provenance and hashes](docs/provenance.md)
