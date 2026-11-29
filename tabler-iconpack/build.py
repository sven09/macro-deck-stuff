# /// script
# requires-python = ">=3.12"
# dependencies = ["resvg-py>=0.2", "pillow>=11"]
# ///
"""Build a Macro Deck 3 icon pack (.macroDeckIconPack) from every Tabler outline icon.

Format: ZIP with pack.json + icons/<iconId>/master.webp (see Macro Deck IconPackExportService).
Run: uv run build.py
"""

import base64
import hashlib
import io
import json
import os
import re
import tarfile
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = "@tabler/icons"
# Pinned for reproducible builds. Update: TABLER_VERSION=latest uv run build.py
TABLER_VERSION = os.environ.get("TABLER_VERSION", "3.53.0")
# Fixed pack id: keeps updates of the pack in place instead of installing a second copy.
PACK_ID = "f66e2ef3-2be2-4a45-b7cc-a0d3db60d8af"
SIZE = int(os.environ.get("SIZE", "1024"))
COLOR = os.environ.get("COLOR", "#ffffff")  # white on transparent = tintable in Macro Deck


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
    target = HERE / ".cache" / f"{package.lstrip('@').replace('/', '-')}-{version}"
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

    name, svg = job
    source = svg.encode()
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    # Strokes and the few filled details (dots) both use currentColor.
    svg = svg.replace('"currentColor"', f'"{COLOR}"')
    svg = re.sub(r'width="24"\s+height="24"', f'width="{SIZE}" height="{SIZE}"', svg, count=1)
    png = resvg_py.svg_to_bytes(svg_string=svg, width=SIZE, height=SIZE)
    out = io.BytesIO()
    Image.open(io.BytesIO(bytes(png))).save(out, "WEBP", lossless=True, method=4)
    return name, source, out.getvalue()


def main() -> None:
    pkg, tabler_version = fetch_npm(PACKAGE, TABLER_VERSION)
    pack_version = os.environ.get("PACK_VERSION", tabler_version)
    out_path = HERE / os.environ.get("OUT", f"dist/Tabler-{pack_version}.macroDeckIconPack")
    license_text = (pkg / "LICENSE").read_text(encoding="utf-8")
    # tabler-nodes-outline.json lists every outline icon; the filled variants are left out.
    names = sorted(json.loads((pkg / "tabler-nodes-outline.json").read_text(encoding="utf-8")))
    jobs = [(n, (pkg / "icons" / "outline" / f"{n}.svg").read_text(encoding="utf-8")) for n in names]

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
                "originalFileName": f"{name}.svg",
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

    digests.sort(key=lambda d: d["path"])
    manifest = {
        "id": PACK_ID,
        "name": "Tabler",
        "description": (
            f"All {len(names)} Tabler outline icons (v{tabler_version}), white on transparent so buttons can tint "
            "them. https://tabler.io/icons. License: MIT (Paweł Kuna); full text in pack.json \"licenseText\"."
        ),
        "author": "Paweł Kuna and Tabler contributors (MIT license)",
        # Not read by Macro Deck (unknown fields are skipped); carries the license notice inside the pack.
        "license": "MIT",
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
    (out_path.parent / "LICENSE-Tabler.txt").write_text(license_text, encoding="utf-8")
    (HERE / "LICENSE-Tabler.txt").write_text(license_text, encoding="utf-8")
    print(f"Wrote {out_path.relative_to(HERE)}: {len(icons)} icons")


if __name__ == "__main__":
    main()
