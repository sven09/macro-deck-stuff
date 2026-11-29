#!/usr/bin/env python3
# Read, preview and restyle Macro Deck 3 profiles (decks), folders and buttons.
# Python 3.9+, standard library only.
#
#   status                                      data folder, running state, profiles, icon packs
#   show    [-p PROFILE] [-f FOLDER] [-v]       grid view of every folder
#   icons   QUERY... [--pack NAME] [--limit N]  search icon names (NAME: a pack or a set such as Tabler)
#   export  -p PROFILE [-f FOLDER] [-o FILE]    write an editable spec
#   preview [SPEC] [-p PROFILE] [-o FILE] [--open]  render an HTML preview
#   apply   SPEC [--dry-run] [--force]          write the spec back (backup first)
#   restore BACKUP_DIR [--force]                copy a backup back
import base64
import copy
import json
import math
import os
import re
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

# ---------------------------------------------------------------- JS semantics
# The profiles are written by Macro Deck and read by its JS client, so values are
# formatted the way JavaScript's String() and JSON.stringify() do.


class _Undefined:
    def __repr__(self):
        return "undefined"


UNDEF = _Undefined()


def g(o, k):
    """o[k] in JS: missing key (or non-object) -> UNDEF."""
    return o.get(k, UNDEF) if isinstance(o, dict) else UNDEF


def nn(v, default):
    """v ?? default"""
    return default if v is None or v is UNDEF else v


def truthy(v):
    if v is None or v is UNDEF or v is False:
        return False
    if v is True:
        return True
    if isinstance(v, (int, float)):
        return v != 0 and v == v
    if isinstance(v, str):
        return len(v) > 0
    return True  # objects and arrays, even empty ones


def js_num(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, int):
        return str(x)
    if x != x:
        return "NaN"
    if x in (math.inf, -math.inf):
        return "Infinity" if x > 0 else "-Infinity"
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    s = repr(abs(x))
    mant, _, exp = s.partition("e")
    exp = int(exp) if exp else 0
    intpart = mant.split(".")[0]
    digits = mant.replace(".", "")
    n = len(intpart) + exp
    while digits.startswith("0"):
        digits = digits[1:]
        n -= 1
    digits = digits.rstrip("0") or "0"
    k = len(digits)
    if k <= n <= 21:
        out = digits + "0" * (n - k)
    elif 0 < n <= 21:
        out = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        es = ("+" if e > 0 else "-") + str(abs(e))
        out = digits + "e" + es if k == 1 else digits[0] + "." + digits[1:] + "e" + es
    return sign + out


def js_str(v):
    """String(v) / template literal ${v}"""
    if v is UNDEF:
        return "undefined"
    if v is None:
        return "null"
    if isinstance(v, (bool, int, float)):
        return js_num(v)
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return ",".join("" if x is None or x is UNDEF else js_str(x) for x in v)
    return "[object Object]"


def _js_quote(s):
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif o < 0x20 or 0xD800 <= o <= 0xDFFF:
            out.append("\\u%04x" % o)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def js_json(v, indent=None, _level=0):
    """JSON.stringify(v[, null, indent]); UNDEF at the top -> 'undefined' (as in a template)."""
    if v is UNDEF:
        return "undefined"
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return js_num(v) if math.isfinite(v) else "null"
    if isinstance(v, str):
        return _js_quote(v)
    nl = "\n" + " " * (indent * (_level + 1)) if indent else ""
    end = "\n" + " " * (indent * _level) if indent else ""
    if isinstance(v, (list, tuple)):
        if not v:
            return "[]"
        items = ["null" if x is UNDEF else js_json(x, indent, _level + 1) for x in v]
        return "[" + nl + ("," + nl).join(items) + end + "]"
    if isinstance(v, dict):
        sep = ": " if indent else ":"
        items = [_js_quote(str(k)) + sep + js_json(x, indent, _level + 1) for k, x in v.items() if x is not UNDEF]
        if not items:
            return "{}"
        return "{" + nl + ("," + nl).join(items) + end + "}"
    return "null"


def js_eq(a, b):
    """a === b"""
    if isinstance(a, (dict, list)) or isinstance(b, (dict, list)):
        return a is b
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    return a == b


def js_number(v):
    """Number(v) for a CLI string"""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    s = str(v).strip()
    if s == "":
        return 0
    try:
        return float(s)
    except ValueError:
        return math.nan


def js_parse_int16(s):
    m = re.match(r"\s*([+-]?)([0-9a-fA-F]+)", s)
    if not m:
        return math.nan
    return int(m.group(1) + m.group(2), 16)


def js_parse_float(s):
    m = re.match(r"\s*([+-]?(?:Infinity|\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?))", s)
    if not m:
        return math.nan
    t = m.group(1)
    return float(t.replace("Infinity", "inf"))


def js_lower(s):
    return js_str(s).lower()


# ---------------------------------------------------------------- paths


def data_dir():
    if os.environ.get("MACRODECK_DIR"):
        return os.environ["MACRODECK_DIR"]
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", "MacroDeck")
    if sys.platform == "win32":
        return os.path.join(os.environ.get("APPDATA", home), "MacroDeck")
    return os.path.join(home, ".local", "share", "MacroDeck")


DATA = data_dir()
PROFILES = os.path.join(DATA, "data", "profiles")
PACKS = os.path.join(DATA, "data", "icons", "packs")
BACKUPS = re.sub(r"^~", lambda _: os.path.expanduser("~"), os.environ.get("MACRODECK_BACKUPS", "~/.macrodeck-backups"))

# ---------------------------------------------------------------- helpers


def die(msg):
    print("error: " + msg, file=sys.stderr)
    sys.exit(1)


def read_json(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def write_text(p, text):
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def is_running():
    if sys.platform == "win32":
        r = subprocess.run(["tasklist"], capture_output=True, text=True)
        return "Macro Deck" in (r.stdout or "")
    pattern = "Macro Deck Host" if sys.platform == "darwin" else "[Mm]acro.?[Dd]eck"
    return subprocess.run(["pgrep", "-f", pattern], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def profile_files():
    if not os.path.exists(PROFILES):
        die("no profiles folder at " + PROFILES)
    return [os.path.join(PROFILES, f) for f in sorted(x for x in os.listdir(PROFILES) if x.endswith(".json"))]


def load_profiles():
    return [(p, read_json(p)) for p in profile_files()]


def find_profile(name_or_id):
    profiles = load_profiles()
    if not truthy(name_or_id):
        if len(profiles) == 1:
            return profiles[0]
        die("several profiles, pass -p: " + ", ".join(js_str(g(d, "name")) for _, d in profiles))
    for hit in profiles:
        d = hit[1]
        if js_eq(g(d, "id"), name_or_id) or js_lower(d["name"]) == js_lower(name_or_id):
            return hit
    die("profile not found: " + js_str(name_or_id))


def folders_of(profile, folder=None):
    fs_ = sorted(profile["folders"], key=lambda f: nn(g(f, "order"), 0))
    if folder:
        fs_ = [f for f in fs_ if js_eq(g(f, "id"), folder) or js_lower(f["name"]) == folder.lower()]
        if not fs_:
            die("folder not found: " + folder)
    return fs_


def wdata(w):
    try:
        d = json.loads(g(w, "data") if truthy(g(w, "data")) else "{}")
        return d if isinstance(d, dict) else {}
    except (ValueError, TypeError):
        return {}


def pad(s, n):
    return js_str(nn(s, "")).ljust(n)


def pad_start(s, n):
    return js_str(s).rjust(n)


# ---------------------------------------------------------------- icons


# Icon sets built by this repo (<set>-iconpack/build.py, PACK_ID there). Their icon ids come from the pack id
# plus the icon name, so an icon can be traced back to its set even after Macro Deck merged several sets into
# one pack: dragging a pack file into an existing pack gives each icon a new id and keeps the set's id in
# sourceIconId. Add a new set here when you add its build.
ICON_SETS = {
    "Lucide": "0199c3a1-5e2b-7c4d-8f1a-3b6e9d2c7a54",
    "Simple Icons": "3952cc35-2cbc-44e8-886e-c0aef3114ca8",
    "Tabler": "f66e2ef3-2be2-4a45-b7cc-a0d3db60d8af",
}


def set_icon_id(pack_id, name):
    """Same name-based UUIDv5-style id as icon_id() in the builds."""
    import hashlib

    b = bytearray(hashlib.sha256(f"{pack_id.replace('-', '')}/{name}".encode()).digest()[:16])
    b[6] = (b[6] & 0x0F) | 0x50
    b[8] = (b[8] & 0x3F) | 0x80
    h = b.hex()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


class Icons:
    def __init__(self):
        self.by_id = {}
        self.packs = []
        self.set_of = {}  # icon id -> set name ("Lucide", "Tabler", ...) for icons from this repo's builds
        if not os.path.exists(PACKS):
            return
        for pid in sorted(os.listdir(PACKS)):
            mf = os.path.join(PACKS, pid, "pack.json")
            if not os.path.exists(mf):
                continue
            pack = read_json(mf)
            self.packs.append(pack)
            for ic in nn(g(pack, "icons"), []):
                self.by_id[ic["id"]] = (pack, ic)
                origin = {ic["id"], g(ic, "sourceIconId")}
                for set_name, set_pack in ICON_SETS.items():
                    if set_icon_id(set_pack, js_str(g(ic, "name"))) in origin:
                        self.set_of[ic["id"]] = set_name
                        break

    def has(self, ref):
        return isinstance(ref, str) and ref in self.by_id

    def set_name(self, prefix):
        return next((s for s in ICON_SETS if s.lower() == prefix.lower()), None)

    # Preferred pack first, then "Lucide", then the biggest pack, so one deck doesn't mix packs.
    def pack_order(self, prefer):
        def rank(p):
            name = js_lower(p["name"])
            if truthy(prefer) and name == js_lower(prefer):
                return 0
            return 1 if name == "lucide" else 2

        return sorted(self.packs, key=lambda p: (rank(p), -len(nn(g(p, "icons"), []))))

    # "name", "Pack/name" or "Set/name" (Lucide, Simple Icons, Tabler, also inside a merged pack) -> icon id
    def resolve(self, name, prefer=None):
        wanted_set = None
        if "/" in name:
            p, *rest = name.split("/")
            name = "/".join(rest)
            packs = [x for x in self.packs if js_lower(x["name"]) == p.lower()]
            if not packs:
                wanted_set = self.set_name(p)
                if not wanted_set:
                    return None
                packs = self.packs
        else:
            packs = self.pack_order(prefer)
        matches = [i["id"] for p in packs for i in nn(g(p, "icons"), []) if js_lower(i["name"]) == name.lower()]
        if wanted_set:
            return next((m for m in matches if self.set_of.get(m) == wanted_set), None)
        if not matches:
            return None
        # A bare name that several sets share: the preferred set, else Lucide, else the first match.
        for s in (self.set_name(prefer) if truthy(prefer) else None, "Lucide"):
            hit = next((m for m in matches if s and self.set_of.get(m) == s), None)
            if hit:
                return hit
        return matches[0]

    def name(self, ref):
        hit = self.by_id.get(ref) if isinstance(ref, str) else None
        if not hit:
            return None
        pack, ic = hit
        if ref in self.set_of:
            return self.set_of[ref] + "/" + js_str(ic["name"])
        return ic["name"] if js_lower(pack["name"]) == "lucide" else js_str(pack["name"]) + "/" + js_str(ic["name"])

    def image(self, ref):
        hit = self.by_id.get(ref) if isinstance(ref, str) else None
        if not hit:
            return None
        d = os.path.join(PACKS, hit[0]["id"], "icons", ref)
        if not os.path.exists(d):
            return None
        files = os.listdir(d)
        for want in ("128", "256", "master"):
            f = next((x for x in files if x.startswith(want) and re.search(r"\.(webp|png)$", x)), None)
            if f:
                return os.path.join(d, f)
        return None


def icon_ref(d):
    icon = g(d, "icon")
    if truthy(icon) and isinstance(icon, dict) and truthy(g(icon, "reference")):
        return icon["reference"]
    if truthy(g(d, "iconId")):
        return d["iconId"]
    states = g(d, "states")
    if truthy(g(d, "stateMode")) and isinstance(states, list) and states:
        return nn(g(g(g(states[0], "appearance"), "icon"), "reference"), None)
    return None


# ---------------------------------------------------------------- colour


def parse_color(c):
    if not isinstance(c, str):
        return None
    c = c.strip()
    if c.startswith("#"):
        h = c[1:]
        if len(h) in (3, 4):
            h = "".join(x + x for x in h[:3])
        if len(h) >= 6:
            return [js_parse_int16(h[i : i + 2]) for i in (0, 2, 4)]
    if c.startswith("rgb"):
        return [js_parse_float(n) for n in c[c.find("(") + 1 : c.find(")")].split(",")[:3]]
    return None


def luminance(rgb):
    r, g_, b = (list(rgb) + [math.nan] * 3)[:3]

    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * ch(r) + 0.7152 * ch(g_) + 0.0722 * ch(b)


def contrast(a, b):
    ra = parse_color(a)
    rb = parse_color(b)
    if not ra or not rb:
        return None
    hi, lo = sorted([luminance(ra), luminance(rb)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def to_fixed1(x):
    return str(Decimal(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------- show


def actions_of(d):
    try:
        flows = json.loads(g(d, "flows") if truthy(g(d, "flows")) else "[]")
    except (ValueError, TypeError):
        return []
    out = []

    def walk(nodes):
        for n in nn(nodes, []):
            if g(n, "type") == "action":
                vals = [p.get("value") for p in nn(g(n, "parameters"), [])]
                vals = [v for v in vals if v is not None and v != ""]
                out.append(js_str(g(n, "actionId")) + "(" + "; ".join(js_str(v) for v in vals)[:80] + ")")
            walk(g(n, "children"))

    for t in flows:
        walk(g(t, "children"))
    return out


def cmd_status(a):
    print("data folder :", DATA)
    print("running     :", "yes" if is_running() else "no")
    for _, d in load_profiles():
        fds = folders_of(d)
        print(f"profile     : {js_str(g(d, 'name'))}  ({js_str(g(d, 'id'))})  {js_str(g(d, 'defaultColumns'))}x{js_str(g(d, 'defaultRows'))}  {len(fds)} folder(s)")
        for f in fds:
            default = "  (default)" if truthy(g(f, "isDefault")) else ""
            print(f"  folder    : {pad(g(f, 'name'), 20)} {pad_start(len(f['widgets']), 3)} widgets  bg={js_str(g(f, 'backgroundColor'))}{default}")
    icons = Icons()
    for p in icons.packs:
        print(f"icon pack   : {pad(g(p, 'name'), 16)} {pad_start(len(nn(g(p, 'icons'), [])), 5)} icons")
    if not any(js_lower(p["name"]) == "lucide" for p in icons.packs) and not any(len(nn(g(p, "icons"), [])) > 1000 for p in icons.packs):
        print("hint        : Lucide pack not installed (build lucide-iconpack, drag it into Icon packs)")


def cmd_show(a):
    icons = Icons()
    targets = [find_profile(a["profile"])] if truthy(a.get("profile")) else load_profiles()
    for _, prof in targets:
        cols = nn(g(prof, "defaultColumns"), 5)
        rows = nn(g(prof, "defaultRows"), 3)
        for f in folders_of(prof, a.get("folder")):
            print(f"\n## {js_str(g(prof, 'name'))} / {js_str(g(f, 'name'))}   bg={js_str(g(f, 'backgroundColor'))}  ({len(f['widgets'])} widgets)")
            grid = {f"{js_str(g(w, 'positionX'))},{js_str(g(w, 'positionY'))}": w for w in f["widgets"]}
            for y in range(rows):
                for x in range(cols):
                    w = grid.get(f"{x},{y}")
                    if not w:
                        print(f"  [{x},{y}] ·")
                        continue
                    d = wdata(w)
                    ref = icon_ref(d)
                    iname = nn(icons.name(ref), "?" + js_str(ref)[:8]) if truthy(ref) else "-"
                    cr = contrast(g(d, "labelColor") if truthy(g(d, "labelColor")) else "#ffffff", g(d, "backgroundColor"))
                    warn = f"  !contrast {to_fixed1(cr)}" if cr is not None and cr < 3 else ""
                    label = js_str(nn(g(d, "label"), "")).replace("\n", " / ")[:22]
                    print(
                        f"  [{x},{y}] {pad(label, 22)} bg={pad(g(d, 'backgroundColor'), 9)} icon={pad(iname, 18)} "
                        f"pos={js_str(nn(g(d, 'labelPosition'), '-'))} size={js_str(nn(g(d, 'fontSize'), '-'))}{warn}"
                    )
                    if truthy(a.get("verbose")):
                        print(
                            f"         id={js_str(g(w, 'id'))} type={js_str(g(w, 'type'))} "
                            f"{js_str(g(w, 'width'))}x{js_str(g(w, 'height'))} actions={', '.join(actions_of(d))}"
                        )


def cmd_icons(a):
    icons = Icons()
    q = [s.lower() for s in a["_"]]
    if not q:
        die("icons needs a search word")
    limit = js_number(nn(a.get("limit"), 40))
    hits = 0
    want = a["pack"].lower() if truthy(a.get("pack")) else None  # a pack name or a set name
    for p in icons.packs:
        for ic in nn(g(p, "icons"), []):
            set_name = icons.set_of.get(ic["id"], "")
            if want and want not in (js_lower(p["name"]), set_name.lower()):
                continue
            if all(s in js_lower(ic["name"]) for s in q):
                print(f"{pad(g(p, 'name'), 14)} {pad(set_name or '-', 12)} {pad(g(ic, 'name'), 34)} {js_str(g(ic, 'id'))}")
                hits += 1
                if hits >= limit:
                    return


# ---------------------------------------------------------------- spec

STYLE_KEYS = ["label", "backgroundColor", "labelColor", "iconColor", "fontSize", "labelPosition", "textAlign",
              "labelShadow", "labelOutlineWidth", "labelBoxBorderWidth", "border", "iconDisplay"]


def to_spec(prof, folder=None):
    icons = Icons()

    def pick(o, keys):
        return {k: nn(g(o, k), None) for k in keys}

    spec = {
        "profileId": g(prof, "id"),
        "profile": pick(prof, ["name", "defaultRows", "defaultColumns", "defaultBackgroundColor", "defaultWidgetShadows"]),
        "folders": [],
    }
    for f in folders_of(prof, folder):
        fsp = {**pick(f, ["id", "name", "backgroundColor", "widgetSpacing", "widgetBorderRadius"]), "widgets": []}
        widgets = sorted(f["widgets"], key=lambda w: (w["positionY"], w["positionX"]))
        for w in widgets:
            d = wdata(w)
            ws = {"id": g(w, "id"), "x": g(w, "positionX"), "y": g(w, "positionY")}
            if not js_eq(g(w, "width"), 1) or not js_eq(g(w, "height"), 1):
                ws["w"] = g(w, "width")
                ws["h"] = g(w, "height")
            for k in STYLE_KEYS:
                if k in d:
                    ws[k] = d[k]
            ref = icon_ref(d)
            if truthy(ref):
                ws["icon"] = nn(icons.name(ref), ref)
            if truthy(g(d, "stateMode")):
                ws["states"] = g(d, "states")
            ws["_actions"] = actions_of(d)
            fsp["widgets"].append(ws)
        spec["folders"].append(fsp)
    return spec


def cmd_export(a):
    _, prof = find_profile(a.get("profile"))
    txt = js_json(to_spec(prof, a.get("folder")), 2)
    if truthy(a.get("out")):
        write_text(a["out"], txt + "\n")
        print("wrote " + a["out"])
    else:
        print(txt)


# ---------------------------------------------------------------- preview


def data_uri(p):
    if not p:
        return None
    mime = "image/webp" if p.endswith(".webp") else "image/png"
    with open(p, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode("ascii")


def esc(s):
    return js_str(nn(s, "")).replace("&", "&amp;").replace("<", "&lt;")


def tmpdir():
    # Node's os.tmpdir() on POSIX: TMPDIR, TMP, TEMP or /tmp, without a trailing slash.
    if sys.platform == "win32":
        import tempfile

        return tempfile.gettempdir()
    t = os.environ.get("TMPDIR") or os.environ.get("TMP") or os.environ.get("TEMP") or "/tmp"
    return t[:-1] if len(t) > 1 and t.endswith("/") else t


def cmd_preview(a):
    icons = Icons()
    if a["_"]:
        spec = read_json(a["_"][0])
        _, prof = find_profile(nn(g(spec, "profileId"), None))
    else:
        _, prof = find_profile(a.get("profile"))
        spec = to_spec(prof)
    sp = g(spec, "profile")
    cols = nn(g(sp, "defaultColumns"), nn(g(prof, "defaultColumns"), 5))
    rows = nn(g(sp, "defaultRows"), nn(g(prof, "defaultRows"), 3))
    shadows = nn(g(sp, "defaultWidgetShadows"), True)
    cell = 120
    gap = 12
    html = [
        "<!doctype html><meta charset=utf-8><title>Macro Deck preview</title><style>",
        "body{margin:0;padding:32px;background:#1a1a1a;font-family:-apple-system,Segoe UI,sans-serif;color:#ddd}",
        "h2{font-weight:500;font-size:15px;margin:28px 0 10px}",
        f".deck{{display:grid;grid-template-columns:repeat({js_str(cols)},{cell}px);grid-auto-rows:{cell}px;gap:{gap}px;padding:{gap}px;border-radius:28px;width:max-content;background-size:cover;background-position:center}}",
        ".b{position:relative;overflow:hidden;display:flex;flex-direction:column;align-items:center;padding:10px;box-sizing:border-box}",
        ".b.sh{box-shadow:0 4px 14px rgba(0,0,0,.45)}",
        ".i{position:absolute;inset:0;-webkit-mask-repeat:no-repeat;-webkit-mask-position:center;mask-repeat:no-repeat;mask-position:center}",
        ".l{position:relative;z-index:1;width:100%;line-height:1.15;word-break:break-word;white-space:pre-line}",
        ".e{border:1px dashed rgba(255,255,255,.12)}",
        "</style>",
    ]
    for f in spec["folders"]:
        radius = nn(g(f, "widgetBorderRadius"), 22)
        bg = nn(g(f, "backgroundColor"), nn(g(sp, "defaultBackgroundColor"), "#000"))
        html.append(f"<h2>{esc(g(sp, 'name'))} / {esc(g(f, 'name'))}</h2>")
        # Macro Deck sets the folder value as CSS `background`, so gradients render the same way here.
        html.append(f'<div class=deck style="background:{esc(bg)}">')
        occupied = {f"{js_str(g(w, 'x'))},{js_str(g(w, 'y'))}": w for w in f["widgets"] if not truthy(g(w, "delete"))}
        for y in range(rows):
            for x in range(cols):
                w = occupied.get(f"{x},{y}")
                if not w:
                    html.append(f'<div class="b e" style="border-radius:{js_str(radius)}px"></div>')
                    continue
                span = f"grid-column:span {js_str(nn(g(w, 'w'), 1))};grid-row:span {js_str(nn(g(w, 'h'), 1))};"
                lp = g(w, "labelPosition")
                just = {"top": "flex-start", "bottom": "flex-end"}.get(lp if isinstance(lp, str) else None, "center")
                inner = ""
                icon = g(w, "icon")
                ref = (icon if icons.has(icon) else icons.resolve(icon, nn(g(spec, "iconPack"), None))) if truthy(icon) else None
                uri = data_uri(icons.image(ref)) if ref else None
                if uri:
                    disp = nn(g(w, "iconDisplay"), {})
                    zoom = nn(g(disp, "zoom"), 100)
                    color = nn(g(w, "iconColor"), None)
                    # Like the deck client: an icon colour tints the icon, without one the icon keeps its colours.
                    paint = (
                        f"background:{js_str(color)};-webkit-mask-image:url({uri});mask-image:url({uri});"
                        f"-webkit-mask-size:{js_str(zoom)}%;mask-size:{js_str(zoom)}%;"
                        if truthy(color)
                        else f"background:url({uri}) center/{js_str(zoom)}% no-repeat;"
                    )
                    inner += (
                        f'<div class=i style="{paint}opacity:{js_num(nn(g(disp, "opacity"), 100) / 100)};'
                        f'transform:translate({js_str(nn(g(disp, "offsetX"), 0))}%,{js_str(nn(g(disp, "offsetY"), 0))}%)"></div>'
                    )
                shadow = "text-shadow:0 1px 3px rgba(0,0,0,.8);" if truthy(nn(g(w, "labelShadow"), True)) else ""
                inner += (
                    f'<div class=l style="color:{js_str(nn(g(w, "labelColor"), "#fff"))};font-size:{js_str(nn(g(w, "fontSize"), 14))}px;'
                    f'text-align:{js_str(nn(g(w, "textAlign"), "center"))};{shadow}">{esc(g(w, "label"))}</div>'
                )
                sh = " sh" if truthy(shadows) else ""
                html.append(
                    f'<div class="b{sh}" style="{span}background:{js_str(nn(g(w, "backgroundColor"), "#2a2a2a"))};'
                    f'border-radius:{js_str(radius)}px;justify-content:{just}">{inner}</div>'
                )
        html.append("</div>")
    out = nn(a.get("out"), os.path.join(tmpdir(), "macrodeck-preview.html"))
    write_text(out, "\n".join(html))
    print("wrote " + out)
    if truthy(a.get("open")) and sys.platform == "darwin":
        subprocess.run(["open", out], capture_output=True)


# ---------------------------------------------------------------- apply


def walk_flows(d, fn):
    flows = json.loads(g(d, "flows") if truthy(g(d, "flows")) else "[]")

    def walk(nodes):
        for n in nn(nodes, []):
            fn(n)
            walk(g(n, "children"))

    for t in flows:
        walk(g(t, "children"))
    d["flows"] = js_json(flows)


def set_icon(d, icon_id, display, color):
    targets = [d]
    if truthy(g(d, "stateMode")) and isinstance(g(d, "states"), list):
        targets = []
        for s in d["states"]:
            if nn(g(s, "appearance"), None) is None:
                s["appearance"] = {}
            targets.append(s["appearance"])
        for k in ("icon", "iconId", "iconDisplay", "iconColor"):
            d.pop(k, None)
    for t in targets:
        t.pop("iconId", None)
        if icon_id == "":
            t.pop("icon", None)
        elif truthy(icon_id):
            t["icon"] = {"type": "icon-pack", "reference": icon_id}
        if display is not UNDEF:
            t["iconDisplay"] = display
        if color is not UNDEF:
            t["iconColor"] = color


def new_uuid():
    return str(uuid.uuid4())


def iso_now():
    n = datetime.now(timezone.utc)
    return n.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (n.microsecond // 1000)


def apply_spec(spec, prof, icons, log):
    for k, v in nn(g(spec, "profile"), {}).items():
        if k in ("name", "defaultBackgroundColor", "defaultWidgetShadows", "defaultRows", "defaultColumns") and not js_eq(g(prof, k), v):
            log.append(f"profile.{k}: {js_json(g(prof, k))} -> {js_json(v)}")
            prof[k] = v
    cols = nn(g(prof, "defaultColumns"), 5)
    rows = nn(g(prof, "defaultRows"), 3)
    all_widgets = {}
    for f in prof["folders"]:
        for w in f["widgets"]:
            all_widgets[g(w, "id")] = w

    for fsp in nn(g(spec, "folders"), []):
        folder = next((f for f in prof["folders"] if js_eq(g(f, "id"), g(fsp, "id"))), None)
        if folder is None:
            if truthy(g(fsp, "id")):
                die("unknown folder id " + js_str(fsp["id"]))
            folder = {
                "id": new_uuid(), "name": fsp["name"] if truthy(g(fsp, "name")) else "Folder", "parentId": nn(g(fsp, "parentId"), None),
                "order": max([0] + [nn(g(f, "order"), 0) for f in prof["folders"]]) + 1,
                "backgroundColor": None, "widgetSpacing": None, "widgetBorderRadius": None,
                "isDefault": False, "createdAt": iso_now(), "widgets": [],
            }
            prof["folders"].append(folder)
            log.append("new folder " + js_str(folder["name"]))
        for k in ("name", "backgroundColor", "widgetSpacing", "widgetBorderRadius"):
            if k in fsp and not js_eq(g(folder, k), fsp[k]):
                log.append(f"{js_str(folder['name'])}.{k}: {js_json(g(folder, k))} -> {js_json(fsp[k])}")
                folder[k] = fsp[k]

        for ws in nn(g(fsp, "widgets"), []):
            if truthy(g(ws, "delete")):
                before = len(folder["widgets"])
                folder["widgets"] = [w for w in folder["widgets"] if not js_eq(g(w, "id"), g(ws, "id"))]
                if len(folder["widgets"]) < before:
                    log.append(f"{js_str(folder['name'])}: deleted {js_str(g(ws, 'id'))}")
                continue
            w = next((x for x in folder["widgets"] if js_eq(g(x, "id"), g(ws, "id"))), None)
            if w is None and truthy(g(ws, "cloneFrom")):
                src = all_widgets.get(ws["cloneFrom"]) if isinstance(ws["cloneFrom"], str) else None
                if src is None:
                    die("cloneFrom not found: " + js_str(ws["cloneFrom"]))
                w = copy.deepcopy(src)
                w["id"] = new_uuid()
                d0 = wdata(w)

                def new_ids(n):
                    if "id" in n:
                        n["id"] = new_uuid()

                walk_flows(d0, new_ids)
                w["data"] = js_json(d0)
                folder["widgets"].append(w)
                log.append(f"{js_str(folder['name'])}: cloned {ws['cloneFrom'][:8]} -> {w['id'][:8]}")
            elif w is None:
                die(f"widget {js_str(g(ws, 'id'))} not in folder {js_str(folder['name'])} (moving between folders: delete + cloneFrom)")
            if "x" in ws:
                w["positionX"] = ws["x"]
            if "y" in ws:
                w["positionY"] = ws["y"]
            if "w" in ws:
                w["width"] = ws["w"]
            if "h" in ws:
                w["height"] = ws["h"]

            d = wdata(w)
            before = js_json(d)
            for k in STYLE_KEYS:
                if k not in ws:
                    continue
                if ws[k] is None:
                    d.pop(k, None)
                else:
                    d[k] = ws[k]
            if "icon" in ws or "iconDisplay" in ws or "iconColor" in ws:
                icon_id = None
                if "icon" in ws:
                    if not truthy(ws["icon"]):
                        icon_id = ""
                    elif icons.has(ws["icon"]):
                        icon_id = ws["icon"]
                    else:
                        icon_id = icons.resolve(ws["icon"], nn(g(spec, "iconPack"), None))
                        if icon_id is None:
                            die(f"icon not found: {js_str(ws['icon'])} (try: mdeck.py icons {js_str(ws['icon'])})")
                set_icon(d, icon_id, g(ws, "iconDisplay"), g(ws, "iconColor"))
            if isinstance(g(ws, "states"), list):
                d["states"] = ws["states"]
            params = g(ws, "params")
            if truthy(params):
                found = set()
                names = {}

                def set_params(n):
                    for p in nn(g(n, "parameters"), []):
                        names[js_json(g(p, "name"))] = g(p, "name")
                        if isinstance(params, dict) and isinstance(g(p, "name"), str) and p["name"] in params:
                            p["value"] = params[p["name"]]
                            found.add(p["name"])

                walk_flows(d, set_params)
                missing = [k for k in (params if isinstance(params, dict) else {}) if k not in found]
                if missing:
                    have = ", ".join("" if v is None or v is UNDEF else js_str(v) for v in names.values())
                    die(f"{js_str(g(d, 'label'))}: no parameter {', '.join(missing)} (this button has: {have})")
            if js_json(d) != before:
                log.append(f"{js_str(folder['name'])} [{js_str(g(w, 'positionX'))},{js_str(g(w, 'positionY'))}] {js_str(nn(g(d, 'label'), '')).replace(chr(10), ' ')}")
            w["data"] = js_json(d)

        # validate the grid
        seen = {}
        for w in folder["widgets"]:
            width = g(w, "width")
            height = g(w, "height")
            dx = 0
            while isinstance(width, (int, float)) and dx < width:
                dy = 0
                while isinstance(height, (int, float)) and dy < height:
                    cx = w["positionX"] + dx
                    cy = w["positionY"] + dy
                    if cx < 0 or cy < 0 or cx >= cols or cy >= rows:
                        die(f"{js_str(folder['name'])}: widget {w['id'][:8]} outside the {js_str(cols)}x{js_str(rows)} grid")
                    key = f"{js_str(cx)},{js_str(cy)}"
                    if key in seen:
                        die(f"{js_str(folder['name'])}: cell [{key}] used twice ({seen[key][:8]}, {w['id'][:8]})")
                    seen[key] = w["id"]
                    dy += 1
                dx += 1


def backup(paths):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(BACKUPS, stamp)
    os.makedirs(dest, exist_ok=True)
    for p in paths:
        shutil.copyfile(p, os.path.join(dest, os.path.basename(p)))
    return dest


def cmd_apply(a):
    if not a["_"]:
        die("apply needs a spec file")
    spec = read_json(a["_"][0])
    file, prof = find_profile(nn(g(spec, "profileId"), None))
    if is_running() and not truthy(a.get("dry-run")) and not truthy(a.get("force")):
        die("Macro Deck is running. Quit it first (it keeps profiles in memory and overwrites the file), or pass --force.")
    log = []
    apply_spec(spec, prof, Icons(), log)
    print("\n".join(log) or "no changes")
    if truthy(a.get("dry-run")) or not log:
        return
    dest = backup([file])
    tmp = file + ".tmp"
    write_text(tmp, js_json(prof, 2))
    read_json(tmp)  # must parse before it replaces the profile
    os.replace(tmp, file)
    print("backup: " + dest)
    print("wrote : " + file)


def cmd_restore(a):
    if not a["_"]:
        die("restore needs a backup folder")
    d = a["_"][0]
    if is_running() and not truthy(a.get("force")):
        die("quit Macro Deck first")
    for f in [x for x in os.listdir(d) if x.endswith(".json")]:
        shutil.copyfile(os.path.join(d, f), os.path.join(PROFILES, f))
        print("restored " + f)


# ---------------------------------------------------------------- main


def parse_args(argv):
    short = {"p": "profile", "f": "folder", "o": "out", "v": "verbose"}
    flags = {"verbose", "open", "dry-run", "force"}
    a = {"_": []}
    i = 0
    while i < len(argv):
        t = argv[i]
        if not t.startswith("-"):
            a["_"].append(t)
            i += 1
            continue
        key = t[2:] if t.startswith("--") else short.get(t[1:], t[1:])
        if key in flags:
            a[key] = True
        else:
            i += 1
            a[key] = argv[i] if i < len(argv) else None
        i += 1
    return a


COMMANDS = {"status": cmd_status, "show": cmd_show, "icons": cmd_icons, "export": cmd_export,
            "preview": cmd_preview, "apply": cmd_apply, "restore": cmd_restore}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else None
    if cmd not in COMMANDS:
        with open(__file__, encoding="utf-8") as fh:
            lines = fh.read().split("\n")[1:11]
        print("\n".join(re.sub(r"^# ?", "", ln) for ln in lines))
        sys.exit(1 if cmd else 0)
    COMMANDS[cmd](parse_args(sys.argv[2:]))


if __name__ == "__main__":
    main()
