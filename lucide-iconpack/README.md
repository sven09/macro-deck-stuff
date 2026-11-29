# Lucide Icon Pack for Macro Deck 3

Builds a `.macroDeckIconPack` with every [Lucide](https://lucide.dev) icon (ISC license).

- Icons: white on transparent, 1024×1024 lossless WebP, so a button can tint them with its icon colour.
- Icon IDs come from the icon name and stay the same across versions, so a new pack version can replace
  icons in place and buttons keep their icons. This hasn't been tested with a real update yet.

## Build

```bash
uv run build.py          # -> dist/Lucide-<lucide-version>.macroDeckIconPack
```

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.12+ and the two dependencies (`resvg-py`,
`pillow`) on the first run; they are declared at the top of `build.py`. The build downloads `lucide-static`
from the npm registry, checks its checksum and caches it in `.cache/`.

Options (environment variables): `LUCIDE_VERSION` (default `1.83.0`, or `latest`), `COLOR` (default `#ffffff`), `SIZE` (default `1024`),
`PACK_VERSION` (default: the Lucide version), `OUT`.

Update Lucide: `LUCIDE_VERSION=latest uv run build.py`, then set the new version as the default in `build.py`.

## Import

Macro Deck → **Icon packs** → drag the `.macroDeckIconPack` file in (or add it through the file picker).

## License

The icons are from [Lucide](https://lucide.dev) and are not covered by any license of this project.

- **Lucide:** ISC License, Copyright (c) 2026 Lucide Icons and Contributors.
- **Icons derived from Feather** (for example `x`, `check`, `search`, `music`): MIT License,
  Copyright (c) 2013-present Cole Bemis.

Both licenses allow use, changes and redistribution, also commercially. Every copy must keep the copyright
notice and the license text. This project keeps them in three places:

- [LICENSE-Lucide.txt](LICENSE-Lucide.txt) holds the full text, including the list of Feather-derived icons.
- `dist/LICENSE-Lucide.txt` is written by the build next to the pack. Ship it together with the pack.
- `pack.json` inside the pack carries `license` (`ISC AND MIT`) and the full text in `licenseText`, and its
  `description` names both licenses.

The build copies the text from `lucide-static`, so it stays current when you update Lucide.
