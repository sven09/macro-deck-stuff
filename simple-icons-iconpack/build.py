# /// script
# requires-python = ">=3.12"
# dependencies = ["resvg-py>=0.2", "pillow>=11"]
# ///
"""Build a Macro Deck 3 icon pack (.macroDeckIconPack) from Simple Icons (brand logos).

Format: ZIP with pack.json + icons/<iconId>/master.webp (see Macro Deck IconPackExportService).
Run: uv run build.py

Only icons that may be redistributed without extra conditions are included:
- no own license entry (Simple Icons itself is CC0-1.0), CC0-1.0, Unlicense
- Apache-2.0 (license text + list of changes ship with the pack)
Left out: MIT/BSD/CC-BY (need copyright lines we don't have), share-alike, NC/ND, GPL/AGPL/MPL, custom.
"""

import base64
import hashlib
import io
import json
import os
import re
import tarfile
import unicodedata
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = "simple-icons"
# Pinned for reproducible builds. Update: SIMPLE_ICONS_VERSION=latest uv run build.py
SIMPLE_ICONS_VERSION = os.environ.get("SIMPLE_ICONS_VERSION", "16.38.1")
# Fixed pack id: keeps updates of the pack in place instead of installing a second copy.
PACK_ID = "3952cc35-2cbc-44e8-886e-c0aef3114ca8"
SIZE = int(os.environ.get("SIZE", "1024"))
COLOR = os.environ.get("COLOR", "#ffffff")  # white on transparent = tintable in Macro Deck
PAD = float(os.environ.get("PAD", "3"))  # padding in 24-unit space, close to Lucide's visual weight

ALLOWED = {None, "CC0-1.0", "Unlicense", "Apache-2.0"}

# Simple Icons' own slug rule (sdk titleToSlug), used when an entry has no explicit slug.
TITLE_TO_SLUG = {"+": "plus", ".": "dot", "&": "and", "đ": "d", "ħ": "h", "ı": "i", "ĸ": "k",
                 "ŀ": "l", "ł": "l", "ß": "ss", "ŧ": "t", "ø": "o"}


def title_to_slug(title: str) -> str:
    s = re.sub(r"[+.&đħıĸŀłßŧø]", lambda m: TITLE_TO_SLUG[m.group()], title.lower())
    return re.sub(r"[^a-z\d]", "", unicodedata.normalize("NFD", s))


def license_of(entry: dict) -> str | None:
    lic = entry.get("license")
    return (lic.get("type") or "custom") if lic else None


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def icon_id(name: str) -> str:
    """Name-based UUIDv5-style id, same scheme as the Lucide pack,
    so an icon keeps its id across pack versions and buttons keep pointing at it."""
    b = bytearray(hashlib.sha256(f"{PACK_ID.replace('-', '')}/{name}".encode()).digest()[:16])
    b[6] = (b[6] & 0x0F) | 0x50  # version 5
    b[8] = (b[8] & 0x3F) | 0x80  # RFC 4122 variant
    h = b.hex()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def fetch_npm(package: str, version: str) -> tuple[Path, str]:
    """Download an npm package tarball, check its sha512 and unpack it into .cache/."""
    with urllib.request.urlopen(f"https://registry.npmjs.org/{package}/{version}", timeout=60) as r:
        meta = json.load(r)
    version = meta["version"]
    target = HERE / ".cache" / f"{package}-{version}"
    if (target / "package" / "package.json").exists():
        return target / "package", version
    with urllib.request.urlopen(meta["dist"]["tarball"], timeout=300) as r:
        data = r.read()
    algo, expected = meta["dist"]["integrity"].split("-", 1)
    if base64.b64encode(hashlib.new(algo, data).digest()).decode() != expected:
        raise SystemExit(f"{package}@{version}: tarball fails its {algo} integrity check")
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        tar.extractall(target, filter="data")
    return target / "package", version


def render(job: tuple[str, str]) -> tuple[str, bytes, bytes]:
    import resvg_py
    from PIL import Image

    name, raw = job
    m = re.search(r'<path d="([^"]+)"', raw)
    if not m:
        raise SystemExit(f"no path in the SVG of {name}")
    v = 24 + 2 * PAD
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" '
           f'viewBox="{-PAD:g} {-PAD:g} {v:g} {v:g}"><path fill="{COLOR}" d="{m.group(1)}"/></svg>')
    png = resvg_py.svg_to_bytes(svg_string=svg, width=SIZE, height=SIZE)
    out = io.BytesIO()
    Image.open(io.BytesIO(bytes(png))).save(out, "WEBP", lossless=True, method=4)
    return name, raw.encode(), out.getvalue()


def main() -> None:
    pkg, si_version = fetch_npm(PACKAGE, SIMPLE_ICONS_VERSION)
    pack_version = os.environ.get("PACK_VERSION", si_version)
    out_path = HERE / os.environ.get("OUT", f"dist/SimpleIcons-{pack_version}.macroDeckIconPack")
    data = json.loads((pkg / "data" / "simple-icons.json").read_text(encoding="utf-8"))
    entries = data if isinstance(data, list) else data["icons"]
    cc_license = (pkg / "LICENSE.md").read_text(encoding="utf-8")
    disclaimer = (pkg / "DISCLAIMER.md").read_text(encoding="utf-8")
    apache_text = (HERE / "LICENSE-Apache-2.0.txt").read_text(encoding="utf-8")

    picked, skipped = [], Counter()
    for e in entries:
        lic = license_of(e)
        if lic not in ALLOWED:
            skipped[lic] += 1
            continue
        slug = e.get("slug") or title_to_slug(e["title"])
        picked.append({**e, "slug": slug, "name": slug.replace("_", "-"), "lic": lic})
    by_name = {e["name"]: e for e in picked}
    jobs = [(e["name"], (pkg / "icons" / f"{e['slug']}.svg").read_text(encoding="utf-8")) for e in picked]

    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    icons, digests, masters = [], [], {}
    with ProcessPoolExecutor() as pool:
        for done, (name, source, master) in enumerate(pool.map(render, jobs, chunksize=16), 1):
            iid = icon_id(name)
            file_path = f"icons/{iid}/master.webp"
            masters[file_path] = master
            digests.append({"path": file_path, "sha256": sha256(master), "size": len(master)})
            src_hash = sha256(source)
            icons.append({
                "id": iid,
                "name": name,
                "width": SIZE,
                "height": SIZE,
                "isAnimated": False,
                "frameCount": None,
                "sourceContentHash": src_hash,
                "masterContentHash": sha256(master),
                "declaredSourceContentHash": None,
                "checksum": src_hash.removeprefix("sha256:"),
                "sourceIconId": None,
                "originalFileName": f"{by_name[name]['slug']}.svg",
                "originalFormat": "Svg",
                "state": "Ready",
                "processingError": None,
                "availableSizes": [],
                "importBatchId": None,
                "createdAt": now,
                "updatedAt": now,
            })
            if done % 500 == 0:
                print(f"{done}/{len(jobs)}", flush=True)

    icons.sort(key=lambda i: i["name"])
    digests.sort(key=lambda d: d["path"])
    apache = sorted((e for e in picked if e["lic"] == "Apache-2.0"), key=lambda e: e["name"])
    license_text = "\n".join([
        f"Simple Icons {si_version} (https://simpleicons.org), CC0-1.0 unless listed below.",
        "",
        "Brand names and logos are trademarks of their respective owners. Their use does not imply endorsement.",
        "",
        f"Changes made by this build to every icon: recoloured to {COLOR}, padded, "
        f"rendered to {SIZE}x{SIZE} lossless WebP.",
        "",
        "Icons under Apache-2.0 (changed as above; source of each icon in brackets):",
        *(f"- {e['name']}: {e['title']} [{e.get('source', '')}]" for e in apache),
        "",
        "=" * 78,
        cc_license,
        "=" * 78,
        apache_text,
        "=" * 78,
        disclaimer,
    ])

    manifest = {
        "id": PACK_ID,
        "name": "Simple Icons",
        "description": (
            f"{len(icons)} brand icons from Simple Icons (v{si_version}), white on transparent so buttons can "
            f"tint them. https://simpleicons.org. License: CC0-1.0, {len(apache)} icons Apache-2.0; icons with "
            "other licenses are left out. Brand logos are trademarks of their owners. "
            'Full text in pack.json "licenseText".'
        ),
        "author": "Simple Icons Collaborators (CC0-1.0)",
        # Not read by Macro Deck (unknown fields are skipped); carries the license notice inside the pack.
        "license": "CC0-1.0 AND Apache-2.0",
        "licenseText": license_text,
        "version": pack_version,
        "isDefault": False,
        "isReadOnly": False,
        "sourceType": "User",
        "sourceId": None,
        "createdAt": now,
        "updatedAt": now,
        "icons": icons,
        "ai": {"interaction": False, "generatedContent": False, "generatedAssets": False},
        "files": digests,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w") as z:
        for file_path in sorted(masters):  # WebP is already compressed: store it
            z.writestr(file_path, masters[file_path], compress_type=zipfile.ZIP_STORED)
        z.writestr("pack.json", json.dumps(manifest, ensure_ascii=False), compress_type=zipfile.ZIP_DEFLATED)
    (out_path.parent / "LICENSE-SimpleIcons.txt").write_text(license_text, encoding="utf-8")
    (HERE / "LICENSE-SimpleIcons.txt").write_text(license_text, encoding="utf-8")
    print(f"Wrote {out_path.relative_to(HERE)}: {len(icons)} icons "
          f"(skipped by license: {json.dumps(dict(skipped))})")


if __name__ == "__main__":
    main()
