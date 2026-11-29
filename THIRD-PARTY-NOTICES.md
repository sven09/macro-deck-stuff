# Third-party notices

## Shipped in the Lucide icon pack

The `.macroDeckIconPack` contains these third-party works:

| Component | License | Copyright |
| --- | --- | --- |
| [Lucide](https://lucide.dev) icons (`lucide-static`) | ISC | Copyright (c) 2026 Lucide Icons and Contributors |
| Lucide icons derived from [Feather](https://feathericons.com) | MIT | Copyright (c) 2013-present Cole Bemis |

The full license texts and the list of Feather-derived icons are in
[lucide-iconpack/LICENSE-Lucide.txt](lucide-iconpack/LICENSE-Lucide.txt). The build writes the same text to
`dist/LICENSE-Lucide.txt` and into the pack's `pack.json` (`license`, `licenseText`).

Anyone who redistributes the pack must keep these notices with it.

## Shipped in the Tabler icon pack

| Component | License | Copyright |
| --- | --- | --- |
| [Tabler Icons](https://tabler.io/icons) outline icons (`@tabler/icons`) | MIT | Copyright (c) 2020-2026 Paweł Kuna |

The full text is in [tabler-iconpack/LICENSE-Tabler.txt](tabler-iconpack/LICENSE-Tabler.txt). The build also
writes it to `dist/` and into the pack's `pack.json`. The `brand-…` icons show logos that are trademarks of
their owners; their use does not imply endorsement.

## Shipped in the Simple Icons pack

The Simple Icons `.macroDeckIconPack` contains these third-party works:

| Component | License | Copyright |
| --- | --- | --- |
| [Simple Icons](https://simpleicons.org) brand icons (`simple-icons`) | CC0-1.0 | Simple Icons Collaborators |
| Simple Icons entries with their own Apache-2.0 license (listed in the license file) | Apache-2.0 | Their respective owners |

Icons with any other license are left out by the build. The full texts are in
[simple-icons-iconpack/LICENSE-SimpleIcons.txt](simple-icons-iconpack/LICENSE-SimpleIcons.txt), which the build
also writes to `dist/` and into the pack's `pack.json`.

Brand names and logos are trademarks of their respective owners. Their use does not imply endorsement.

## Used only to build the pack

These tools are used to build the pack, but the pack does not contain any of their code:

| Component | Version | License |
| --- | --- | --- |
| [resvg-py](https://github.com/baseplate-admin/resvg-py) (bundles [resvg](https://github.com/linebender/resvg)) | 0.5.0 | MIT (resvg: Apache-2.0 OR MIT) |
| [Pillow](https://python-pillow.org) | 13.0.0 | MIT-CMU |

uv installs them into its own cache when you run `uv run build.py`, together with their license files.
The Lucide and Simple Icons sources come from the npm registry and are cached in each pack's `.cache/`.

## Macro Deck

[Macro Deck](https://github.com/Macro-Deck-App/Macro-Deck) is a separate project under its own license.
This project contains no Macro Deck code. It only writes files in Macro Deck's icon pack format.
