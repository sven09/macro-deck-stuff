# Assets

This folder holds two kinds of images:

- **Background images** (`01-…` to `10-…`) are 100% AI-generated. No stock photos and no artwork made by
  people were used.
- **Screenshots** (`hero.png`, `sample.png`) are not AI-generated. They are screenshots of real Macro Deck decks,
  and the main README uses them.

## Screenshots

| File | Shows | Used in |
| --- | --- | --- |
| `hero.png` | The "Macro Deck Stuff" deck (5×3): MACRO / DECK / STUFF, one letter per card | Top of the main README |
| `sample.png` | A 7×3 folder named "Repo": brand logos and Lucide icons | "Sample" section of the main README |

**Updating them later.** Retake a screenshot whenever the deck, the icon packs or the Macro Deck look changes:

1. Open the deck or folder in the Macro Deck web client or on the device.
2. Take the screenshot with Cmd+Shift+4, then Space, and click the deck. Crop it to the grid with a small dark
   margin and no browser frame or menu bar.
3. Save it under the same file name in this folder, so the README links keep working.
4. Keep the screenshots free of personal data: only public websites, no company buttons, no URLs, no account
   names. Remove the metadata before you commit (macOS stores "Screenshot" and the size in it):
   `uv run --with pillow python -c "from PIL import Image; f='<file>.png'; Image.open(f).save(f)"`.
5. If a deck changes its name or content, update the table above, the image's alt text and its caption in the main
   README.

To rebuild the decks themselves, use the `/macrodeck` skill. The colours, icons and layout are described in the
main README under "Sample".

## Background images

Ten dark backgrounds, 2560 × 1440 PNG. They are dark enough for white icons and labels.

Macro Deck folders can't show a background image (a folder only stores a colour). Use the images as wallpaper
on the device that shows the deck, or anywhere else.

| File | Style |
| --- | --- |
| `01-aurora.png` | Soft blurred glow in teal, violet, blue and rose |
| `02-topographic.png` | Teal contour lines like a terrain map |
| `03-dot-grid.png` | Blue dot grid that fades toward the edges |
| `04-low-poly.png` | Violet triangle facets |
| `05-sunset-rings.png` | Dark red rings rising from the bottom |
| `06-isometric.png` | Slate 3D cube pattern |
| `07-circuit.png` | Green circuit-board traces |
| `08-bokeh.png` | Blurred amber, pink and blue light dots |
| `09-waves.png` | Layered deep-blue waves |
| `10-graphite-stripes.png` | Grainy graphite stripes with an amber line at the bottom |
