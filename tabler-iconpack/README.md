# Tabler Icon Pack for Macro Deck 3

Builds a `.macroDeckIconPack` with every [Tabler](https://tabler.io/icons) outline icon (MIT license).

- 5,509 outline icons (Tabler 3.53.0), drawn like Lucide: 24 px grid, 2 px stroke, round caps. The filled
  variants are left out.
- Tabler has more icons than Lucide, including about 380 brand logos drawn as line icons (`brand-github`,
  `brand-spotify`). They match the style of the other icons better than the solid Simple Icons logos.
- Icons: white on transparent, 1024×1024 lossless WebP, so a button can tint them with its icon colour.
- Icon names are the Tabler names (`home`, `settings`, `brand-github`).
- Icon IDs come from the icon name and stay the same across versions, so a new pack version can replace
  icons in place and buttons keep their icons. This hasn't been tested with a real update yet.

## Build

```bash
uv run build.py          # -> dist/Tabler-<tabler-version>.macroDeckIconPack
```

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.12+ and the two dependencies (`resvg-py`,
`pillow`) on the first run; they are declared at the top of `build.py`. The build downloads `@tabler/icons`
from the npm registry, checks its checksum and caches it in `.cache/`.

Options (environment variables): `TABLER_VERSION` (default `3.53.0`, or `latest`), `COLOR` (default
`#ffffff`), `SIZE` (default `1024`), `PACK_VERSION` (default: the Tabler version), `OUT`.

Update Tabler: `TABLER_VERSION=latest uv run build.py`, then set the new version as the default in `build.py`.

## Import

Macro Deck → **Icon packs** → create a new pack named "Tabler" → drag the `.macroDeckIconPack` file in.

A pack of its own keeps things tidy, but you can also drag Tabler into the same pack as Lucide. Many names exist in
both (`settings`, `rocket`, `mail`); the `/macrodeck` skill tells them apart as `Lucide/rocket` and `Tabler/rocket`.

## License

The icons are from [Tabler](https://github.com/tabler/tabler-icons) and are not covered by any license of this
project.

- **Tabler Icons:** MIT License, Copyright (c) 2020-2026 Paweł Kuna.
- **Brand icons** (`brand-…`): the license covers the drawings. Brand names and logos stay trademarks of their
  owners, and their use doesn't imply endorsement.

The MIT license allows use, changes and redistribution, also commercially. Every copy must keep the copyright
notice and the license text. This project keeps them in three places:

- [LICENSE-Tabler.txt](LICENSE-Tabler.txt) holds the full text.
- `dist/LICENSE-Tabler.txt` is written by the build next to the pack. Ship it together with the pack.
- `pack.json` inside the pack carries `license` (`MIT`) and the full text in `licenseText`, and its
  `description` names the license.

The build copies the text from `@tabler/icons`, so it stays current when you update Tabler.
