# Simple Icons Pack for Macro Deck 3

Builds a `.macroDeckIconPack` with brand logos from [Simple Icons](https://simpleicons.org) (CC0-1.0).

- Icons: white on transparent, 1024×1024 lossless WebP, so a button can tint them with its icon colour.
- Brand logos are solid shapes, not 2 px line icons like Lucide. The build pads them (`PAD`) so they sit at
  about the same visual size as Lucide icons on a button.
- For logos in line style, use the `brand-…` icons of the [Tabler pack](../tabler-iconpack/) instead.
- Icon names are the Simple Icons slugs (`github`, `googlechrome`, `apacheairflow`), with `_` turned into `-`.
- Icon IDs come from the icon name and stay the same across versions, so a new pack version can replace
  icons in place and buttons keep their icons. This hasn't been tested with a real update yet.

## Build

```bash
uv run build.py          # -> dist/SimpleIcons-<simple-icons-version>.macroDeckIconPack
```

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.12+ and the two dependencies (`resvg-py`,
`pillow`) on the first run; they are declared at the top of `build.py`. The build downloads `simple-icons`
from the npm registry, checks its checksum and caches it in `.cache/`.

Options (environment variables): `SIMPLE_ICONS_VERSION` (default `16.38.1`, or `latest`), `COLOR` (default `#ffffff`), `SIZE` (default `1024`), `PAD` (default `3`,
in 24-unit icon space), `PACK_VERSION` (default: the Simple Icons version), `OUT`.

Update Simple Icons: `SIMPLE_ICONS_VERSION=latest uv run build.py`, then set the new version as the default
in `build.py`. Check the build output: it lists how
many icons were left out per license.

## Import

Macro Deck → **Icon packs** → drag the `.macroDeckIconPack` file in (or add it through the file picker).

## Which icons are in the pack

Simple Icons is CC0-1.0, but some icons carry their own license. The build reads the license of each icon
from the package's `data/simple-icons.json` and keeps only icons that may be redistributed without extra
conditions:

| Kept | Left out |
| --- | --- |
| No own license entry (CC0-1.0 through Simple Icons), `CC0-1.0`, `Unlicense` | `MIT`, `BSD-3-Clause`, `CC-BY-*`: need copyright or author lines that the data doesn't carry |
| `Apache-2.0`: the license text and the list of changed icons ship with the pack | `CC-BY-SA-*`, `*-NC-*`, `*-ND-*`, `GPL-*`, `AGPL-*`, `MPL-2.0`, `custom` |

With Simple Icons 16.38.1 that is 3,309 of 3,472 icons. Among the brands left out is Keycloak (custom license).
LinkedIn and the Microsoft apps (VS Code, Teams, Excel, Outlook) aren't in Simple Icons at all.

## License and trademarks

- **Simple Icons:** CC0-1.0 (public domain dedication), Simple Icons Collaborators.
- **Apache-2.0 icons:** Apache License 2.0. Every icon was changed by the build (recoloured, padded, converted
  to WebP). `LICENSE-SimpleIcons.txt` lists these icons with their source.
- **Trademarks:** the license covers the SVG files only. Brand names and logos stay trademarks of their
  owners, and their use doesn't imply endorsement. Follow each brand's guidelines; the Simple Icons data
  links them where known (`guidelines`). Simple Icons' `DISCLAIMER.md` is part of the license file.

The notices are kept in three places:

- [LICENSE-SimpleIcons.txt](LICENSE-SimpleIcons.txt) holds the full text: the Apache icon list, the CC0 text,
  the Apache-2.0 text and the Simple Icons disclaimer. The build writes it.
- `dist/LICENSE-SimpleIcons.txt` is written next to the pack. Ship it together with the pack.
- `pack.json` inside the pack carries `license` (`CC0-1.0 AND Apache-2.0`) and the full text in `licenseText`.

[LICENSE-Apache-2.0.txt](LICENSE-Apache-2.0.txt) is the license text the build reads.
