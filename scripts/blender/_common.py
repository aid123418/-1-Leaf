"""Shared helpers for the headless Blender scripts. Nothing here saves the .blend."""
import argparse, contextlib, os, re, sys
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def parser(text):
    p = argparse.ArgumentParser(prog=os.path.basename(sys.argv[sys.argv.index("--python") + 1]), description=text)
    p.add_argument("--objects", help="comma-separated mesh names (default: visible meshes, skipping *_High)")
    return p


def parse(p):
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def targets(names):
    meshes = {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}
    if names:
        wanted = [n.strip() for n in names.split(",") if n.strip()]
        missing = [n for n in wanted if n not in meshes]
        if missing:
            sys.exit(f"ERROR: no mesh named {', '.join(missing)}. Meshes: {', '.join(meshes)}")
        found = [meshes[n] for n in wanted]
    else:
        found = [o for o in meshes.values()
                 if o.visible_get() and not o.hide_render and not o.name.endswith("_High")]
    if not found:
        sys.exit("ERROR: no meshes to work on. Pass --objects NAME,NAME")
    return found


@contextlib.contextmanager
def evaluated(obj):
    """The object's mesh with modifiers applied and loop triangles ready."""
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    try:
        yield mesh
    finally:
        ev.to_mesh_clear()


def out_dir(path, default_name):
    path = os.path.abspath(path) if path else os.path.join(os.path.dirname(bpy.data.filepath), default_name)
    os.makedirs(path, exist_ok=True)
    return path


def hex_to_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def to_srgb(c):
    return tuple(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in c)


def palette():
    """Hex codes from the Palette list in CLAUDE.md, so the colours live in one place."""
    with open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8") as f:
        block = re.search(r"^\*\*Palette\*\*(.*?)\n\s*\n", f.read(), re.S | re.M)
    found = re.findall(r"#[0-9A-Fa-f]{6}", block.group(1)) if block else []
    if not found:
        sys.exit("ERROR: no palette colours found in CLAUDE.md")
    return found


@contextlib.contextmanager
def quiet():
    """Hide Blender's own export/render chatter, including output from C code."""
    sys.stdout.flush()
    saved, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    try:
        yield
    finally:
        sys.stdout.flush()
        os.dup2(saved, 1)
        os.close(saved)
        os.close(null)
