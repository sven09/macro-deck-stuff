# /// script
# requires-python = ">=3.12"
# dependencies = ["resvg-py>=0.2", "pillow>=11"]
# ///
"""Build a Macro Deck 3 icon pack (.macroDeckIconPack) from your own project logos.

Every logo becomes two icons:
  <name>       the logo alone, for buttons that open the project's website
  <name>-code  the logo between large code brackets (< logo >), for buttons that open the project in an editor

The icons keep the logo's colours. Leave a button's icon colour empty, or Macro Deck tints the logo.

Run: uv run build.py [config.json]   (default: ~/.macrodeck-icons/icons.json)

Your config and the built pack stay outside this repo, next to the config, so personal logos are never committed.
"""

import base64
import hashlib
import io
import json
import os
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZE = 1024
DEFAULT_CONFIG = "~/.macrodeck-icons/icons.json"  # outside the repo: personal logos never get committed
BADGE = "#3B9EEA"  # colour of the code brackets (a light VS Code blue, readable on dark buttons)


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def icon_id(pack_id: str, name: str) -> str:
    """Name-based UUIDv5-style id, same scheme as the other packs in this repo."""
    b = bytearray(hashlib.sha256(f"{pack_id.replace('-', '')}/{name}".encode()).digest()[:16])
    b[6] = (b[6] & 0x0F) | 0x50
    b[8] = (b[8] & 0x3F) | 0x80
    h = b.hex()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def load_logo(path: Path, replace: dict):
    """The logo as an RGBA image, cut to its visible part. Colours in an SVG can be swapped first."""
    import resvg_py
    from PIL import Image

    if path.suffix.lower() == ".svg":
        svg = path.read_text(encoding="utf-8")
        for old, new in replace.items():
            svg = re.sub(re.escape(old), new, svg, flags=re.I)
        img = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=2048))))
    else:
        img = Image.open(path)
    img = img.convert("RGBA")
    return img.crop(img.getbbox())


def place(img, box: int, left: int, top: int) -> str:
    """An <image> that fits the logo into a square box, centred."""
    w, h = img.size
    scale = box / max(w, h)
    w, h = round(w * scale), round(h * scale)
    out = io.BytesIO()
    img.save(out, "PNG")
    href = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()
    x, y = left + (box - w) // 2, top + (box - h) // 2
    return f'<image href="{href}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"'


def compose(img, code: bool) -> str:
    if not code:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}">'
            f"{place(img, 880, 72, 72)}/></svg>"
        )
    # The logo between two large code brackets: < logo >
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}">'
        f'{place(img, 500, 262, 262)}/>'
        f'<g fill="none" stroke="{BADGE}" stroke-width="76" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M210 290 60 512l150 222"/><path d="M814 290l150 222-150 222"/></g></svg>'
    )


def render(svg: str) -> bytes:
    import resvg_py
    from PIL import Image

    png = resvg_py.svg_to_bytes(svg_string=svg, width=SIZE, height=SIZE)
    out = io.BytesIO()
    Image.open(io.BytesIO(bytes(png))).save(out, "WEBP", lossless=True, method=4)
    return out.getvalue()


def main() -> None:
    config_path = Path(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG)).resolve()
    if not config_path.exists():
        raise SystemExit(f"{config_path} not found. Copy icons.example.json there and fill in your logos.")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    pack_name = config.get("name", "My Projects")
    # Without a fixed id the pack name decides it, so rebuilds replace the icons in place.
    pack_id = config.get("packId") or str(uuid.uuid5(uuid.NAMESPACE_URL, f"macrodeck-custom-iconpack/{pack_name}"))
    version = config.get("version", datetime.now().strftime("%Y.%m.%d"))
    out_path = config_path.parent / os.environ.get("OUT", f"dist/{pack_name.replace(' ', '')}-{version}.macroDeckIconPack")

    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    icons, digests, masters = [], [], {}
    for entry in config["icons"]:
        path = Path(os.path.expanduser(entry["logo"]))
        if not path.is_absolute():
            path = (config_path.parent / path).resolve()
        if not path.exists():
            raise SystemExit(f"{entry['name']}: logo not found: {path}")
        img = load_logo(path, entry.get("replace", {}))
        source = path.read_bytes()
        for name, code in ((entry["name"], False), (f"{entry['name']}-code", True)):
            master = render(compose(img, code))
            iid = icon_id(pack_id, name)
            file_path = f"icons/{iid}/master.webp"
            masters[file_path] = master
            digests.append({"path": file_path, "sha256": sha256(master), "size": len(master)})
            src_hash = sha256(source)
            icons.append({
                "id": iid, "name": name, "width": SIZE, "height": SIZE,
                "isAnimated": False, "frameCount": None,
                "sourceContentHash": src_hash, "masterContentHash": sha256(master),
                "declaredSourceContentHash": None, "checksum": src_hash.removeprefix("sha256:"),
                "sourceIconId": None, "originalFileName": f"{name}.png", "originalFormat": "Png",
                "state": "Ready", "processingError": None, "availableSizes": [],
                "importBatchId": None, "createdAt": now, "updatedAt": now,
            })
            print(f"{name:28} {iid}")

    digests.sort(key=lambda d: d["path"])
    manifest = {
        "id": pack_id,
        "name": pack_name,
        "description": config.get("description", "Project logos: <name> for websites, <name>-code for editors."),
        "author": config.get("author", ""),
        "version": version,
        "isDefault": False, "isReadOnly": False, "sourceType": "User", "sourceId": None,
        "createdAt": now, "updatedAt": now,
        "icons": icons,
        "ai": {"interaction": False, "generatedContent": False, "generatedAssets": False},
        "files": digests,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w") as z:
        for file_path in sorted(masters):
            z.writestr(file_path, masters[file_path], compress_type=zipfile.ZIP_STORED)
        z.writestr("pack.json", json.dumps(manifest, ensure_ascii=False), compress_type=zipfile.ZIP_DEFLATED)
    print(f"Wrote {out_path}: {len(icons)} icons, pack id {pack_id}")


if __name__ == "__main__":
    main()
