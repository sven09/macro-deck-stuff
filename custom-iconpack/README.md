# Custom Icon Pack for your own projects

Builds a `.macroDeckIconPack` from your own project logos. Every logo becomes two icons:

| Icon | Shows | Use it on |
| --- | --- | --- |
| `<name>` | The logo alone | Buttons that open the project's website |
| `<name>-code` | The smaller logo between two large blue code brackets (`‹ logo ›`) | Buttons that open the project in your editor |

The icons keep the logo's colours. **Leave the button's icon colour empty** (`"iconColor": null` with the
`/macrodeck` skill). With an icon colour set, Macro Deck tints the whole logo in that one colour.

## Build

1. Copy `icons.example.json` to `~/.macrodeck-icons/icons.json`. Your config and the built pack live there,
   outside this repo, so your personal logos and paths never end up in git.
2. Add one entry per project:

   | Field | Meaning |
   | --- | --- |
   | `name` | Icon name, e.g. `my-app`. The code variant gets `-code` appended. |
   | `logo` | Path to an SVG, PNG or JPEG. `~` works; relative paths start at the config file's folder. |
   | `replace` | Optional, SVG only: text to swap before rendering, e.g. `{ "\"black\"": "\"#ffffff\"" }` turns a black logo white for dark buttons. |

   Optional top-level fields: `name` (pack name, default `My Projects`), `packId`, `version`, `author`,
   `description`.
3. Run:

   ```bash
   uv run build.py             # ~/.macrodeck-icons/icons.json -> ~/.macrodeck-icons/dist/MyProjects-<date>.macroDeckIconPack
   uv run build.py other.json  # another config; the pack goes to dist/ next to it
   ```

Needs [uv](https://docs.astral.sh/uv/); it installs Python 3.12+, `resvg-py` and `pillow` on the first run.

The build trims empty space around each logo, so wide wordmarks and square app icons end up the same size.
Without `packId`, the pack id comes from the pack name, so a rebuild keeps the icon ids and buttons keep their
icons.

## Import

Macro Deck → **Icon packs** → create a new pack named like the `name` in your config (default "My Projects")
→ drag the `.macroDeckIconPack` file in. With the `/macrodeck` skill, icons are then `My Projects/my-app-code`.

## Logos

`logos/macro-deck-stuff.svg` is the logo of this repo (four deck keys: M, D, S and a grid). Your own project
logos stay where they are; the config only points at them. Only add logos you may use.
