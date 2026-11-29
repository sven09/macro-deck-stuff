# Macro Deck Stuff

Add-ons for [Macro Deck 3](https://github.com/Macro-Deck-App/Macro-Deck):

- [Tabler](tabler-iconpack/) icon pack
- [Lucide](lucide-iconpack/) icon pack
- [Simple Icons](simple-icons-iconpack/) icon pack
- [`/macrodeck`](.claude/skills/macrodeck/SKILL.md) Claude Code skill that restyles your decks

<p align="center">
  <img src="asset/hero.png" alt="A Macro Deck deck of 5 by 3 colourful cards that spell MACRO, DECK and STUFF, one letter per card, in a rainbow from violet to magenta, with a grid icon after DECK" width="900" />
</p>

<p align="center"><sub>The "Macro Deck Stuff" deck: one letter per card, made with the <code>/macrodeck</code> skill.</sub></p>

> **Use at your own risk.** The `/macrodeck` skill changes your Macro Deck files. It makes a backup before
> every write, but keep your own backup too. This project comes without any warranty, see [LICENSE](LICENSE).

> **Platform:** This project was built and tested on macOS. Paths such as
> `~/Library/Application Support/MacroDeck` and the shell commands assume a Mac. On Windows (or Linux), ask
> [Claude Code](https://claude.com/claude-code) to adjust them, for example: _"Adapt this project and the
> `/macrodeck` skill to Windows."_ The [data folder table](#macro-deck-data-folder) lists the paths for each
> system.

## Getting started

You need macOS, [Macro Deck 3](https://github.com/Macro-Deck-App/Macro-Deck),
[Claude Code](https://claude.com/claude-code) for the skill, and [uv](https://docs.astral.sh/uv/) to build the
icon packs.

1. Clone the repo:
   ```bash
   git clone https://github.com/sven09/macro-deck-stuff.git
   cd macro-deck-stuff
   ```
2. Download the icon packs from the [latest release](https://github.com/sven09/macro-deck-stuff/releases/latest)
   and drag them into **Icon packs** in Macro Deck. To build them yourself instead, see
   [Quick start: icon packs](#quick-start-icon-packs); the three builds take about a minute together.
3. Start Claude Code in the repo folder and type `/macrodeck`, or describe what your deck should look like.

## Contents

| Folder                                                 | What it is                                                                                                                                                                                                                                                                                                                  |
| ------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [.claude/skills/macrodeck/](.claude/skills/macrodeck/) | Claude Code skill `/macrodeck`: restyles decks, folders and buttons (colours, Lucide, Tabler and brand icons, labels, layout), adds folders and buttons, with preview, backup and dry run. Helper script: `scripts/mdeck.py` (Python 3.9+, standard library only).                                                                  |
| [lucide-iconpack/](lucide-iconpack/)                   | Icon pack with every [Lucide](https://lucide.dev) icon (2,140 icons, v1.83.0). The icons are white on a transparent background, so buttons can tint them. License: ISC + MIT (Feather).                                                                                                                                     |
| [tabler-iconpack/](tabler-iconpack/) | Icon pack with every [Tabler](https://tabler.io/icons) outline icon (5,509 icons, v3.53.0), in the same line style as Lucide, including about 380 brand logos as line icons. White on transparent. License: MIT. |
| [simple-icons-iconpack/](simple-icons-iconpack/)       | Icon pack with brand logos from [Simple Icons](https://simpleicons.org) (3,309 icons, v16.38.1), white on transparent. Only icons that may be redistributed freely. License: CC0-1.0 + Apache-2.0. Logos are trademarks of their owners.                                                                                    |
| [custom-iconpack/](custom-iconpack/) | Builds an icon pack from your own project logos: each logo alone for website buttons, and between large code brackets (`‹ logo ›`) for buttons that open the project in your editor. Keeps the logo colours. |
| [tab-launcher/](tab-launcher/) | `opentab.js`: a button jumps to the tab that is already open in the browser you name on it (Edge, Chrome or Safari) instead of opening a new one; opens the URL there if no tab matches. Runs with macOS's `osascript`, no runtime needed. |
| [asset/](asset/)                                       | Ten dark background images (2560 × 1440 PNG), e.g. as wallpaper on the device that shows the deck, plus the README screenshots `hero.png` and `sample.png`. **The background images are 100% AI-generated**; the screenshots are real. How to retake the screenshots later: [asset/README.md](asset/README.md#screenshots). |

## Sample

<p align="center">
  <img src="asset/sample.png" alt="A Macro Deck folder with 21 buttons in three rows: brand logos such as GitHub, Docker and Spotify on dark buttons, then Lucide icons on buttons that run through the rainbow from violet to magenta" width="900" />
</p>

A 7×3 folder that uses the Lucide and Simple Icons packs:

- **Top row:** brand logos from the [Simple Icons pack](simple-icons-iconpack/) in their brand colours on dark
  buttons.
- **Lower rows:** icons from the [Lucide pack](lucide-iconpack/). The icons are white and the button colours run
  through the rainbow.
- **Actions:** every button opens a website. The `/macrodeck` skill built the folder from a short spec, with a
  preview and a dry run before it wrote anything.

## The `/macrodeck` skill

A [Claude Code](https://claude.com/claude-code) skill that builds and restyles Macro Deck decks for you. You
describe what you want, and the skill changes the deck files directly. It never touches Macro Deck's code.

**What it can do**

- Restyle a deck, folder or button: colours, icons, icon colour, labels, font size, layout.
- Add folders and buttons, for example by copying an existing button with a new URL.
- Move buttons, and delete them (it always asks first).
- Find icons by name in the installed packs: Lucide and Tabler for objects, Simple Icons and Tabler's `brand-…`
  icons for logos. Names that several sets share are written as `Lucide/rocket` or `Tabler/rocket`.
- Build text cards, for example one letter per card as in the "Macro Deck Stuff" deck above.
- Follow design rules: one colour per group, enough contrast, short labels, the same icon size everywhere.

**How to use it**

Open Claude Code in this repo and type `/macrodeck`, or just describe what you want, for example:

- _"Make my Work folder beautiful."_
- _"Give every button in the Home folder a fitting icon."_
- _"Add a button that opens https://example.com next to GitHub."_
- _"Create a new folder 'Repo' with colourful buttons for a screenshot."_

**What happens, step by step**

1. **Look:** the skill reads the deck and lists problems such as weak contrast, missing icons or long labels.
2. **Design:** it writes the changes into a small spec file (JSON) in a temporary folder.
3. **Preview:** it renders the result as an image, shows it to you and changes it until you say OK.
4. **Dry run:** it lists every change and checks icons, grid bounds and overlapping buttons.
5. **Apply:** after your OK it quits Macro Deck, backs up the deck to `~/.macrodeck-backups/<time>/`, writes
   the change and starts Macro Deck again.

**Safety**

- It never writes while Macro Deck runs, because Macro Deck would overwrite the change on its next save.
- It makes a backup before every write. To undo, quit Macro Deck and run
  `python3 .claude/skills/macrodeck/scripts/mdeck.py restore ~/.macrodeck-backups/<time>`.
- It leaves button actions alone, except for parameters such as a URL or a path.

**Using the helper script directly**

The skill relies on [`mdeck.py`](.claude/skills/macrodeck/scripts/mdeck.py), which needs Python 3.9+ and nothing
else. You can run it yourself from the repo root:

```bash
python3 .claude/skills/macrodeck/scripts/mdeck.py status            # data folder, decks, icon packs
python3 .claude/skills/macrodeck/scripts/mdeck.py show -v            # every folder as a grid
python3 .claude/skills/macrodeck/scripts/mdeck.py icons rocket       # search icons (shows the set: Lucide, Tabler, …)
python3 .claude/skills/macrodeck/scripts/mdeck.py export -p <deck> -o spec.json
python3 .claude/skills/macrodeck/scripts/mdeck.py preview spec.json -o preview.html
python3 .claude/skills/macrodeck/scripts/mdeck.py apply spec.json --dry-run
```

The spec format and the design rules are described in
[.claude/skills/macrodeck/SKILL.md](.claude/skills/macrodeck/SKILL.md).

**Limits**

- It can't create navigation buttons between folders yet. Make one in Macro Deck once, and then the skill can copy it.
- Folders can't show a background image, because Macro Deck stores only a colour per folder.
- The helper script can't create a new deck (profile) yet. Claude writes a new deck as its own JSON file in the
  profiles folder while Macro Deck is quit, as it did for "Macro Deck Stuff".

## Quick start: icon packs

```bash
cd lucide-iconpack && uv run build.py           # -> dist/Lucide-<version>.macroDeckIconPack
cd ../simple-icons-iconpack && uv run build.py # -> dist/SimpleIcons-<version>.macroDeckIconPack
cd ../tabler-iconpack && uv run build.py         # -> dist/Tabler-<version>.macroDeckIconPack
```

The builds need [uv](https://docs.astral.sh/uv/). It installs Python 3.12+ and the dependencies on the
first run. The packs come to about 14 MB (Lucide), 24 MB (Simple Icons) and 36 MB (Tabler).

Then open **Icon packs** in Macro Deck and drag the files in, into one pack or into a pack each. Lucide and
Tabler share many icon names; the `/macrodeck` skill tells them apart as `Lucide/rocket` and `Tabler/rocket`.
Details are in [lucide-iconpack/README.md](lucide-iconpack/README.md),
[simple-icons-iconpack/README.md](simple-icons-iconpack/README.md) and
[tabler-iconpack/README.md](tabler-iconpack/README.md).

## Macro Deck data folder

| System  | Folder                                    |
| ------- | ----------------------------------------- |
| macOS   | `~/Library/Application Support/MacroDeck` |
| Windows | `%APPDATA%\MacroDeck`                     |
| Linux   | `~/.local/share/MacroDeck`                |

Inside it:

- `data/profiles/` holds the decks, one JSON file per profile.
- `data/icons/packs/` holds the icon packs.
- `backups/` holds the backups.
- `logs/` holds the logs.

## Icon pack format (Macro Deck 3)

A `.macroDeckIconPack` file is a ZIP archive that contains:

- `pack.json` with the pack's metadata and its icon list (`icons[].id`, `name`, `masterContentHash`, …).
- `icons/<icon-id>/master.webp` with one master image per icon. Macro Deck creates the smaller sizes itself.

The limits are 29,996 files and a `pack.json` of at most about 32 MiB.

## Requirements for creating icon sets

Use [lucide-iconpack/build.py](lucide-iconpack/build.py) as the template for a new set. A new set must meet
these requirements.

**Images**

- Square, 1024 × 1024, lossless WebP (`master.webp`). Don't ship smaller sizes, because Macro Deck renders
  128, 256 and 512 itself.
- White (`#ffffff`) on a transparent background. Buttons tint the icon with their icon colour, so a coloured
  icon can't be tinted.
- One motif per icon, centred, with the same padding and stroke width across the set. Line icons with a
  2 px stroke at 24 px (Lucide style) stay readable on a small device.
- No text inside the icon. The button label carries the text.

**Names and IDs**

- `name` is unique in the set, in lowercase kebab-case, and names the object (`server`, `key-round`). The
  `/macrodeck` skill and the icon search in Macro Deck look icons up by this name.
- The pack `id` is a fixed GUID that never changes between versions. Add it to `ICON_SETS` in
  [mdeck.py](.claude/skills/macrodeck/scripts/mdeck.py), so the `/macrodeck` skill can find the set's icons as
  `Set/name`, even after Macro Deck merged several sets into one pack.
- Each icon `id` comes from the pack id plus the icon name (UUIDv5 style, see `icon_id()` in the build). Never
  use random IDs, because then an update can't find the old icon.
- When you drag a pack into an existing pack, Macro Deck gives every icon a new `id` and stores the set's ID
  in `sourceIconId`, together with `declaredSourceContentHash`. Keep both stable so that a re-import
  matches the icons.

**pack.json**

- Pack fields: `id`, `name`, `description`, `author`, `version` (semver, or the upstream version),
  `isDefault: false`, `isReadOnly: false`, `sourceType: "User"`, `sourceId: null`, `createdAt`, `updatedAt`,
  `icons`, `files`, `ai`.
- Icon fields: `id`, `name`, `width`, `height`, `isAnimated`, `frameCount`, `sourceContentHash`,
  `masterContentHash`, `checksum`, `originalFileName`, `originalFormat`, `state: "Ready"`,
  `availableSizes: []`, `createdAt` and `updatedAt`. The fields `declaredSourceContentHash`, `sourceIconId`,
  `processingError` and `importBatchId` are `null`.
- Hashes are written as `sha256:<hex>`. `masterContentHash` is the hash of `master.webp`.
- `files[]` lists every file in the ZIP except `pack.json`, with `path`, `sha256` and `size`, sorted by path.
- `ai` says whether AI was involved: `{ interaction, generatedContent, generatedAssets }`. Set
  `generatedAssets: true` when the icons are AI-generated.

**License**

- Use only icons whose license allows redistribution, and record it: `license` (SPDX, e.g. `ISC AND MIT`),
  the full text in `licenseText`, a short note in `description`, and a `LICENSE-<set>.txt` next to the pack.
  List the set in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

**Size and file**

- At most 29,996 files and a `pack.json` of about 32 MiB at most. 2,140 Lucide icons come to about
  14 MB, 5,509 Tabler icons to about 36 MB.
- Store the images uncompressed in the ZIP (`ZIP_STORED`), because WebP is already compressed.
- Call the file `<Set>-<version>.macroDeckIconPack` and write it to `dist/`.

**Check before you publish**

- Import the pack into a test install and assign some icons to buttons. Check that tinting works, then
  import the next version and check that the buttons still show their icons.

## Licenses

- **No warranty.** Everything in this repo is provided "as is", without warranty of any kind, as the MIT
  License and the icon licenses state. You use the icon packs and the skill at your own risk.
- The code and docs of this project are under the MIT License, see [LICENSE](LICENSE).
- The Lucide icons are under the ISC License (Lucide Icons and Contributors). The icons derived from Feather
  are under the MIT License (Cole Bemis). The full text is in
  [lucide-iconpack/LICENSE-Lucide.txt](lucide-iconpack/LICENSE-Lucide.txt), and the built pack carries it as well.
- The Tabler icons are under the MIT License (Paweł Kuna). The full text is in
  [tabler-iconpack/LICENSE-Tabler.txt](tabler-iconpack/LICENSE-Tabler.txt).
- The Simple Icons logos are under CC0-1.0, some under Apache-2.0; icons with other licenses are left out. The
  full text is in [simple-icons-iconpack/LICENSE-SimpleIcons.txt](simple-icons-iconpack/LICENSE-SimpleIcons.txt).
  Brand names and logos stay trademarks of their owners.
- The build tools resvg-py (MIT, with resvg under Apache-2.0 or MIT) and Pillow (MIT-CMU) are used only to build
  the packs and are not part of them.
- Macro Deck itself is a separate project with its own license, see its
  [repository](https://github.com/Macro-Deck-App/Macro-Deck).
- All third-party components are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
