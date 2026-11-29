---
name: macrodeck
description: |
  Update and beautify Macro Deck 3 decks (profiles), folders and buttons:
  restyle colours, set Lucide, Tabler and brand icons, fix labels and contrast,
  rearrange the grid, add folders and decks, build text or letter cards, clone
  buttons with new URLs, delete buttons. Works on
  the profile JSON files with a backup, shows an HTML/PNG preview first and
  writes only after an OK. Use for "make my deck beautiful", "restyle the
  folder", "give the buttons icons", "update the deck", "add a button for X",
  "move the buttons", or /macrodeck.
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - AskUserQuestion
---

# Macro Deck: update and beautify decks and folders

Helper: `.claude/skills/macrodeck/scripts/mdeck.py` (Python 3.9+, standard library only; macOS ships it as `python3`).
Below, `MD` means `python3 .claude/skills/macrodeck/scripts/mdeck.py` run from the repo root.
Put specs, previews and PNGs in the scratchpad, never in the Macro Deck data folder.

## Facts about the data

- Profiles (decks): `~/Library/Application Support/MacroDeck/data/profiles/<id>.json` (Windows `%APPDATA%\MacroDeck`, Linux `~/.local/share/MacroDeck`). Override with `MACRODECK_DIR`.
- A profile holds `defaultRows`, `defaultColumns`, `defaultBackgroundColor`, `defaultWidgetShadows` and `folders[]`.
- A folder holds `name`, `parentId`, `order`, `backgroundColor`, `widgetSpacing`, `widgetBorderRadius`, `isDefault` and `widgets[]`.
- A widget holds `positionX/Y`, `width/height` and `data`, a **JSON string**. For `ActionButton` it contains `label`, `backgroundColor`, `labelColor`, `fontSize`, `labelPosition` (`top|center|bottom`), `textAlign`, `labelShadow`, `labelOutlineWidth`, `border` (`{"style":"off"}`), `icon` (`{"type":"icon-pack","reference":"<iconId>"}`), `iconColor`, `iconDisplay` (`{fit: contain|cover, zoom %, offsetX, offsetY, opacity}`) and `flows` (another JSON string with the actions; never edit by hand, use `params`).
- With `stateMode: true`, icon fields live in `states[].appearance`. The script handles that.
- Icon packs live in `data/icons/packs/<packId>/pack.json`. Icons are white, so `iconColor` tints them.
- **Macro Deck keeps profiles in memory and overwrites the file on its next save.** Write only while it is quit. `apply` refuses while it runs.

## Workflow

1. **Look.** `MD status`, then `MD show -p <profile> -v`. Report the grid in a few lines and name the problems (contrast warnings, missing icons, random colours, long labels, gaps).
2. **Export.** `MD export -p <profile> [-f <folder>] -o <scratchpad>/spec.json`.
3. **Design.** Edit a copy (`after.json`) following the design rules below. Find icons with `MD icons <word>` (all words must match; Lucide/Tabler names such as `server`, `rocket`, `key-round`; the second column shows the set). Write `Set/name` (`Tabler/rocket`) when a name exists in several sets. Leave out widgets you don't change. Drop `_actions` (read-only info) or leave it, it's ignored.
4. **Preview.** `MD preview <scratchpad>/after.json -o <scratchpad>/after.html`, render it and look at it yourself:
   ```bash
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
     --window-size=1100,600 --screenshot=<scratchpad>/after.png "file://<scratchpad>/after.html"
   ```
   Read the PNG, fix what looks off, then show it to the user (also render `before` from `spec.json` for a side-by-side). Iterate until the user says OK.
5. **Dry run.** `MD apply <scratchpad>/after.json --dry-run` lists every change and validates icons, grid bounds and overlaps.
6. **Quit Macro Deck.** Ask first (it stops the deck on every device). Then `osascript -e 'quit app "Macro Deck"'` and wait until `MD status` says `running: no`.
7. **Apply.** `MD apply <scratchpad>/after.json`. It backs up to `~/.macrodeck-backups/<timestamp>/` and writes atomically.
8. **Restart.** `open -a "Macro Deck"`, then `MD show` to confirm. Tell the user the backup path. Undo: quit, `MD restore ~/.macrodeck-backups/<timestamp>`, restart.

## Spec format (what `apply` understands)

```jsonc
{
  "profileId": "<profile-id>",            // required
  "iconPack": "Lucide",                    // optional: preferred pack or set for bare icon names
  "profile": { "defaultBackgroundColor": "#0b0f17", "defaultWidgetShadows": true },
  "folders": [
    {
      "id": "<folder-id>",                  // omit id + give name => new folder
      "backgroundColor": "#0b0f17", "widgetBorderRadius": 22,
      "widgets": [
        { "id": "<widget-id>", "x": 0, "y": 0, "label": "Deploy", "icon": "rocket",
          "backgroundColor": "#1e3a5f", "iconColor": "#ffffff", "labelPosition": "bottom",
          "fontSize": 13, "iconDisplay": {"fit":"contain","zoom":55,"offsetX":0,"offsetY":-8,"opacity":100} },
        { "cloneFrom": "<widget-id>", "x": 1, "y": 1, "label": "Deploy PROD",
          "params": { "arguments": "\"https://deploy.example.com/prod\"" } },  // flow parameters by name: `url` (open-website), `path`/`arguments` (launch-application); an unknown name fails and lists the button's parameters
        { "id": "<other-widget-id>", "delete": true }
      ]
    }
  ]
}
```

- A key set to `null` removes it; `"icon": ""` removes the icon. `icon` accepts a name, `Pack/name`, `Set/name` (`Lucide/rocket`, `Tabler/rocket`, `Simple Icons/github`) or an icon id. `Set/name` works even when several sets were imported into one pack, because the script traces each icon back to its set. A bare name that several sets share resolves to the spec's `iconPack` if that names a set, else to Lucide. `export` writes `Set/name`, so a round trip never swaps an icon.
- Moving a button to another folder: `cloneFrom` in the target folder plus `delete` in the source folder.
- Buttons that open a website use the tab launcher (`tab-launcher/opentab.js`): `params` `path` = `/usr/bin/osascript`, `arguments` = `-l JavaScript "<repo>/tab-launcher/opentab.js" <edge|chrome|safari> "<url>"`, `mode` = `start`. It looks only in the named browser for a tab whose URL starts with the button URL and focuses it, else opens the URL in that browser. Ask which browser a button uses (e.g. work and private links may use different browsers). New URL buttons: clone an existing launcher button and change only the URL inside `arguments`.
- Navigation buttons between folders: their action type is not known to the script yet. Let the user create one in the UI once, then clone it.

## Design rules ("beautiful")

Work from the deck's purpose, not from a theme. One deck should read as one system.

**Colour**
- Folder background: near-black (`#0b0f17`) or deep navy; the same in every folder of a profile. White folder backgrounds glare on a touch screen.
- The deck client sets the folder's `backgroundColor` as CSS `background`, so a gradient such as `linear-gradient(160deg,#0b0f17,#1e1b4b)` may work. This is not confirmed on a device yet: try it on one folder and check on the device before you use it everywhere.
- Buttons: one hue per **group** (environment, tool type, app), not per button. Pick from the palette below; at most 4 hues per folder plus one neutral.
- Folders can't show a background image: a folder only stores `backgroundColor`, and Macro Deck has no image setting for decks or folders.
- White label and icon need contrast ≥ 4.5 against the button. `show` flags anything below 3. Light pastels (`#92d2aa`) fail with white; use the 600–800 tones, or keep the pastel and set `labelColor` and `iconColor` to a near-black (`#000000`, `#0f1b23`) with `labelShadow: false`.
- Encode meaning, not decoration: staging = amber accent, production = red accent (e.g. a coloured `border` or the group hue), everyday tools = neutral slate.
- If the user already has a colour system, use it instead of the palette below: a legend in their docs (e.g. Mermaid `classDef fill:` values), or for buttons that open a repo in VS Code, the repo's own colour from `.vscode/settings.json` (`workbench.colorCustomizations` → `titleBar.activeBackground`, text from `titleBar.activeForeground`). Look in nested folders too (`<repo>/<sub>/.vscode/`) and say which repos have no colour set.

| Role | Fill | Use for |
| --- | --- | --- |
| Neutral | `#1f2937` slate | comms, general tools |
| Blue | `#1e3a8a` / `#1d4ed8` | dev tools, IDE, repos |
| Teal | `#115e59` / `#0f766e` | catalogues, data |
| Violet | `#4c1d95` / `#6d28d9` | infra, deploy |
| Amber | `#92400e` / `#b45309` | staging environments |
| Red | `#7f1d1d` / `#b91c1c` | production, destructive actions |
| Green | `#14532d` / `#15803d` | on/active states, start |
| Rose | `#831843` / `#be185d` | CRM, sales tools |

**Icons**
- Every button gets an icon from one line style (Lucide, with Tabler for what Lucide lacks), white, same `iconDisplay` across the folder: `zoom` 50–60, `offsetY` -8, label at the bottom. Icon only (no label) is fine for well-known actions (mail, play, mute) at `zoom` 60–70, centred.
- Choose the literal object: `rocket` deploy, `server` hosting, `package` catalogue, `store` shop, `key-round` auth, `contact` CRM, `mail`, `messages-square` chat, `bot` AI, `code` IDE, `terminal`, `git-branch`, `database`, `globe` website, `layout-dashboard`.
- Lucide has no brand logos. Don't fake one; use the object the tool stands for.
- The Tabler pack (`tabler-iconpack/`, 5,509 line icons) fills gaps in Lucide in the same style and has brand logos as line icons (`brand-github`, `brand-spotify`). Prefer them over Simple Icons when the folder uses line icons only. Tabler and Lucide share many names (`settings`, `rocket`): write `Tabler/rocket`. `MD icons <word>` shows the set of each hit, and `--pack Tabler` filters by set.
- Brand logos come from the Simple Icons pack (`simple-icons-iconpack/`, names are the Simple Icons slugs: `github`, `googlechrome`, `claude`, `spotify`). Use them only on buttons that open that app or website. Buttons that open a repo in an IDE keep `code`; the button colour tells the repos apart.
- The user's own projects can have a custom pack (`custom-iconpack/`, built from their logos): `<name>` on website buttons, `<name>-code` on buttons that open the project in the editor. These icons are in colour, so set `"iconColor": null`; an icon colour would tint the whole logo. Ask for the logo file if a project isn't in the pack yet, add it to `~/.macrodeck-icons/icons.json` (outside the repo: personal logos never go into it) and rebuild with `uv run custom-iconpack/build.py`.
- Some brands aren't in Simple Icons (LinkedIn, Microsoft apps such as VS Code, Teams, Excel, Outlook) or are left out of the pack for license reasons. Use the Lucide object for those (`briefcase-business`, `code`, `messages-square`, `sheet`, `mail`, `key-round`).
- Wide wordmark logos turn tiny and unreadable on a button. Preview them and keep the Lucide object if the logo isn't clear.

**Labels**
- Short: 1–2 words, ≤ 14 characters per line. Put the environment second (`Shop` + `STG` on two lines with `\n`, or let the colour say STG).
- `fontSize` 12–14, `labelPosition: bottom`, `labelShadow: true`, `labelOutlineWidth` 0 or 1. Consistent casing (`Shop STG`, not `shop stg`).

**Layout**
- Group by row or by block: e.g. row 0 = staging environments, row 1 = production, bottom row = daily tools. Same group, same place in every folder.
- Leave empty cells between groups instead of packing everything to the left. Keep the most used buttons where the thumb lands (bottom row, corners).
- Subfolders: back/home button always in the same cell (top-left).
- Use a 2×1 or 2×2 widget only for the one thing that matters most in a folder.

**Text and letter cards**
- A card without an icon can carry big text: `labelPosition: center`, `fontSize` up to 100 (the editor allows 1–100; 64 fills a 1×1 card with one letter), `labelShadow: true`. The deck scales the font with the card.
- For a word per row, pick a grid that fits the longest word (MACRO / DECK / STUFF → 5×3). Fill a shorter row with one icon card instead of leaving a hole.
- Letter cards need no action. Build them with a new deck (below) or clone any button and leave its action alone.

## New decks (profiles)

`MD` can't create a profile. Write one yourself while Macro Deck is quit: a new `<uuid>.json` in the profiles folder with `id` (same uuid), `name`, `order`, `layoutType: "Grid"`, `defaultRows`, `defaultColumns`, `defaultBackgroundColor`, `defaultEmptyCellStyle: "transparent"`, `defaultWidgetShadows` and `folders[]` (one folder with `isDefault: true`). Widgets: `id`, `type: "ActionButton"`, `positionX/Y`, `width/height`, `isPinned: false` and `data` as a JSON string; leave out `flows` for a button without action. Preview first with `MACRODECK_DIR=<test copy> MD preview -p <id>` (a test copy: `data/profiles/<id>.json` plus a symlink `data/icons` to the real icons), back up the profiles folder, copy the file in, restart, and check the log for `Initialized profile cache with N profile(s)`.

## Rules

- Never write while Macro Deck runs; never use `--force` without the user's OK.
- Always preview and dry-run first, and get an OK before `apply`.
- Don't touch `flows` except through `params`. Don't change ids of existing widgets or folders.
- Don't delete buttons, folders or profiles without asking.
