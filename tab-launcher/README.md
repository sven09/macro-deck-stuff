# Tab launcher

`opentab.js` lets a Macro Deck button jump to a browser tab that is already open instead of opening a new one.

You name the browser on each button (`edge`, `chrome` or `safari`), so you can keep different
browsers for different tasks. The launcher looks only in that browser for a tab whose URL starts with the button's
URL. `https://x.io/vault/#` matches `https://x.io/vault/#/record/1`, but `https://x.io` never matches
`https://x.io.other.com`.

The first match is selected, its window raised and the browser activated. Without a match, or when the browser
is not running, the URL opens in that browser.

The script is JavaScript for Automation (JXA), run by macOS's own `/usr/bin/osascript`. Macro Deck starts
programs without your shell `PATH`, so this needs no Node or other runtime.

## Button setup

Action **Launch application** (Anwendung starten):

| Field     | Value                                                           |
| --------- | --------------------------------------------------------------- |
| Path      | `/usr/bin/osascript`                                            |
| Arguments | `-l JavaScript "/path/to/tab-launcher/opentab.js" edge "https://…"` |
| Mode      | Start                                                           |

With the `/macrodeck` skill, set it per button through `params`:

```json
{ "id": "<widget-id>", "params": { "path": "/usr/bin/osascript",
  "arguments": "-l JavaScript \"/path/to/tab-launcher/opentab.js\" edge \"https://example.com/\"", "mode": "start" } }
```

## Permissions

On the first press macOS asks whether Macro Deck may control the browser (Automation). Allow it. If you denied
it, turn it on in System Settings → Privacy & Security → Automation → Macro Deck. Without it the launcher opens a
new tab.

Firefox is not supported: it has no scripting API for tabs, and macOS 27 blocks reading its profile folder even
with Full Disk Access.

## Test

From a terminal (the terminal app needs the same Automation permission):

```bash
osascript -l JavaScript tab-launcher/opentab.js chrome "https://github.com/"
```

It prints `focused <browser>` or `opened in <browser>`. Each run's steps go to `~/Library/Logs/opentab.log`.
