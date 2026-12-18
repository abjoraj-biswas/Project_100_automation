"""Regenerate the auto-listed parts of engine/API.md from the code, so the reference is never stale.

    python3 -m engine.gen_api            # make.py runs this before every CREATE phase

Rewrites only the blocks between <!-- AUTO:<name> --> and <!-- /AUTO:<name> --> in engine/API.md; everything else
in that file is hand-written and kept. Blocks: kit, hosts, helpers, stage, objects, addons.
Set object names come from opening each assets/blender/sets/*.blend read-only in Blender (cached in
engine/.api_cache.json until the .blend changes; nothing is ever saved to a .blend).
"""
import ast, glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "engine", "API.md")
CACHE = os.path.join(ROOT, "engine", ".api_cache.json")
BLENDER_BIN = os.environ.get("BLENDER_BIN", "/Applications/Blender.app/Contents/MacOS/Blender")
SKIP_OBJ = ("Cam", "Key", "Fill", "SunLight", "World", "Rim")   # lights/camera: not useful to hide


def _src(path):
    return open(path).read()


def first_line(doc, n=110):
    if not doc:
        return ""
    s = " ".join(doc.strip().split("\n\n")[0].split())
    s = re.split(r"(?<=[.!?])\s(?=[A-Z(])", s)[0]
    return s if len(s) <= n else s[:n - 1] + "…"


def sig(fn):
    a = ast.unparse(fn.args)
    return f"{fn.name}({a})"


def defs(path):
    tree = ast.parse(_src(path))
    return [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]


# ---------------------------------------------------------------- blocks
def block_capabilities():
    from engine import capabilities
    return capabilities.doc()


def block_kit():
    path = os.path.join(ROOT, "engine", "kit.py"); lines = _src(path).splitlines()
    heads = [(i + 1, re.sub(r"[#\-]+", " ", l).strip()) for i, l in enumerate(lines) if re.match(r"# -{5,}", l)]
    skip = {"canvas", "font", "text", "lerp_col", "reg_poly", "star_pts", "shape_pts", "line_y", "hill_y", "sky_col_at",
            "glow", "ctext"}   # glow/ctext are described above
    groups = {}
    for fn in defs(path):
        if fn.name in skip:
            continue
        h = max([h for h in heads if h[0] < fn.lineno] or [(0, "core")])[1]
        m = re.search(r":\s*([^)]*)\)", h)                      # "(added for kids-cartoon video2: washing hands)"
        h = m.group(1) if m else re.sub(r"\(.*\)", "", h).replace("more props", "").strip() or "props"
        d = first_line(ast.get_docstring(fn), 70)
        groups.setdefault(h, []).append(f"`{sig(fn)}`" + (f" {d}" if d else ""))
    return "\n".join(f"- **{h}**: " + "; ".join(v) for h, v in groups.items())


def block_palette():
    tree = ast.parse(_src(os.path.join(ROOT, "engine", "kit.py"))); names = []
    for n in tree.body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                for e in (t.elts if isinstance(t, ast.Tuple) else [t]):
                    if isinstance(e, ast.Name) and e.id.isupper() and not e.id.startswith("_") and e.id not in ("W", "H", "SS", "FPS", "OUT_W", "OUT_H", "FONT", "CAPTION_TOP", "ADDONS_2D"):
                        names.append(e.id)
    return "Palette (RGB tuples, from engine.kit): " + ", ".join(names)


def block_hosts():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "engine", "characters", "*.py"))):
        name = os.path.basename(path)[:-3]
        if name.startswith("_"):
            continue
        tree = ast.parse(_src(path))
        fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name), None)
        if not fn:
            continue
        doc = ast.get_docstring(tree) or ""
        body = []
        for l in doc.splitlines()[1:]:
            if l.lower().startswith("look:"):
                break
            body.append(l.strip())
        doc = " ".join(x for x in body if x)
        doc = re.sub(r"^\w+\(p, x, y, s, t, ", "", doc)
        out.append(f"- `{sig(fn)}`\n  {doc}")
    return "\n".join(out)


def block_helpers():
    path = os.path.join(ROOT, "engine", "scene_helpers.py")
    skip = {"pose_arms"}
    return "\n".join(f"- `{sig(fn)}`: {first_line(ast.get_docstring(fn), 120)}" for fn in defs(path)
                     if fn.name not in skip and not fn.name.startswith("bg_"))


def _assign(tree, name):
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets):
            return n.value


def addons(kind):
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "engine", "addons", kind, "*.py"))):
        name = os.path.basename(path)[:-3]
        if name.startswith("_"):
            continue
        try:
            tree = ast.parse(_src(path))
        except SyntaxError as e:
            out.append((name, "prop", f"(SYNTAX ERROR: {e})")); continue
        k = _assign(tree, "KIND"); k = k.value if isinstance(k, ast.Constant) else "prop"
        fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name), None)
        doc = first_line(ast.get_docstring(fn) if fn else ast.get_docstring(tree), 140)
        mdoc = ast.get_docstring(tree) or ""
        if kind == "3d" and "Spec:" in mdoc:          # 3D: what it is + its whole Spec: part (options, moves)
            head = re.split(r"\s2D twin", " ".join(mdoc.split("Spec:")[0].split()))[0]
            doc = head + " Spec: " + " ".join(mdoc.split("Spec:", 1)[1].split())
        out.append((name, k, doc, sig(fn) if fn else None))
    return out


def block_stage():
    path = os.path.join(ROOT, "engine", "blender_render.py"); tree = ast.parse(_src(path))
    actions = ast.literal_eval(_assign(tree, "ACTIONS"))
    spots = eval(compile(ast.Expression(_assign(tree, "SPOTS")), "spots", "eval"), {"dict": dict})
    shots = ["wide"] + list(eval(compile(ast.Expression(_assign(tree, "SHOTS")), "shots", "eval")))
    moves = ast.literal_eval(_assign(tree, "MOVES"))
    a3 = addons("3d")
    props = []
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name.startswith("prop_"):
            d = first_line(ast.get_docstring(fn), 70)
            props.append(f"`{fn.name[5:]}`" + (f" ({d})" if d else ""))
    props += [f"`{n}` (add-on: {d})" for n, k, d, *_ in a3 if k == "prop"]
    notes = dict(re.findall(r'name == "(\w+)":\s*#\s*([^\n]+)', _src(path)))
    acts = [f"{a} ({notes[a].strip()})" if a in notes else a for a in actions]
    acts += [f"{n} (add-on: {d})" for n, k, d, *_ in a3 if k == "action"]
    out = ["Sets and spots (any host works in any set):"]
    out += [f"- {s}: {', '.join(v)}" for s, v in spots.items()]
    out.append("\nActions: " + ", ".join(acts))
    out.append("\nProps: " + "; ".join(props))
    out.append(f"\nCamera shots: {', '.join(shots)}. Moves: {', '.join(moves)} (optional \"amount\", \"height\").")
    return "\n".join(out)


def set_objects():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    changed = False
    for blend in sorted(glob.glob(os.path.join(ROOT, "assets", "blender", "sets", "*.blend"))):
        name = os.path.basename(blend)[:-6]; mt = os.path.getmtime(blend)
        if cache.get(name, {}).get("mtime") == mt:
            continue
        if not os.path.exists(BLENDER_BIN):
            continue
        r = subprocess.run([BLENDER_BIN, "-b", "--factory-startup", blend, "--python-expr",
                            "import bpy; print('OBJS=' + ';'.join(o.name for o in bpy.data.objects))"],
                           capture_output=True, text=True, timeout=120)
        line = next((l for l in r.stdout.splitlines() if l.startswith("OBJS=")), None)
        if line:
            cache[name] = {"mtime": mt, "objects": line[5:].split(";")}; changed = True
    if changed:
        json.dump(cache, open(CACHE, "w"), indent=0)
    return cache


def block_objects():
    out = ['Set objects you can hide with "hide": [prefix] (a prefix hides every object starting with it; '
           'Name* = a group of parts):']
    for name, v in sorted(set_objects().items()):
        base = set()
        for o in v["objects"]:
            b = re.sub(r"\.\d+$", "", o)
            b = re.sub(r"(_?\d+_?|_[LR]|(?<=[a-z])[LR])$", "", b)
            pre, _, rest = b.partition("_")
            if rest and not rest.startswith(SKIP_OBJ):
                base.add((pre, rest))
        groups = {}
        for pre, rest in base:
            word = re.match(r"[A-Z][a-z]*", rest)
            groups.setdefault((pre, word.group(0) if word else rest), []).append(rest)
        items = []
        for (pre, word), parts in sorted(groups.items()):
            items.append(f"{pre}_{word}*" if len(parts) > 1 or parts[0] != word and len(parts) > 1 else f"{pre}_{parts[0]}")
        out.append(f"- {name}: " + ", ".join(sorted(set(items))))
    return "\n".join(out)


def block_addons():
    out = []
    for kind in ("2d", "3d"):
        for name, k, doc, *rest in addons(kind):
            s = rest[0] if rest and rest[0] else name
            out.append(f"- {kind} `{s if kind == '2d' else name}` ({k}): {doc}")
    return "\n".join(out) or "- (none yet)"


def block_catalog():
    from engine import catalog
    return catalog.doc()


BLOCKS = {"catalog": block_catalog, "palette": block_palette, "kit": block_kit, "hosts": block_hosts, "helpers": block_helpers, "stage": block_stage,
          "objects": block_objects, "addons": block_addons, "capabilities": block_capabilities}


def main():
    doc = open(API).read()
    for name, fn in BLOCKS.items():
        try:
            body = fn()
        except Exception as e:
            print(f"[gen_api] block {name} failed: {type(e).__name__}: {e}", file=sys.stderr); continue
        pat = re.compile(rf"(<!-- AUTO:{name} -->\n)(?:.*?\n)?(<!-- /AUTO:{name} -->)", re.S)
        if not pat.search(doc):
            print(f"[gen_api] no AUTO:{name} block in API.md", file=sys.stderr); continue
        doc = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(2), doc)
    open(API, "w").write(doc)
    print(f"[gen_api] {os.path.relpath(API, ROOT)}: {doc.count(chr(10))} lines")


if __name__ == "__main__":
    main()
