"""Print the triangle count of each mesh, modifiers included, as one JSON line."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c

args = c.parse(c.parser(__doc__))
counts = {}
for obj in c.targets(args.objects):
    with c.evaluated(obj) as mesh:
        counts[obj.name] = len(mesh.loop_triangles)
print(json.dumps(counts))
