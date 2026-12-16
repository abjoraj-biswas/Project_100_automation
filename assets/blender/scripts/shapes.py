"""Extra low-poly shape builders for the 3D hosts and sets (run inside Blender). Same conventions as common.py:
bmesh only, real size, INK inverted-hull outline via common._obj.
"""
import math
import bmesh
import bpy
from mathutils import Vector
import common as C


def scale_mesh(ob, sx=1.0, sy=1.0, sz=1.0):
    """Scale the mesh data (not the object), so outlines and children stay unscaled."""
    for v in ob.data.vertices:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    return ob


def half_ellipsoid(name, coll, r, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=16, rings=8, parent=None):
    """Lower half of an ellipsoid (flat top), e.g. a sleepy half-closed eye. Origin on the flat edge."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1e-4], context="VERTS")
    for v in bm.verts:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    bmesh.ops.holes_fill(bm, edges=bm.edges, sides=0)
    return C._obj(name, bm, coll, [m], loc, rot, True, 0.0, parent)


def star_pts(r, inner=0.5, points=5, rot=90.0):
    out = []
    for k in range(points * 2):
        a = math.radians(rot + k * 180.0 / points)
        rr = r if k % 2 == 0 else r * inner
        out.append((rr * math.cos(a), rr * math.sin(a)))
    return out


def prism(name, coll, pts_xz, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), outline=0.0, parent=None):
    """Polygon in the XZ plane (facing -Y) extruded `depth` along Y, e.g. a barn gable."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts_xz]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(list(reversed(front))); bm.faces.new(back)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return C._obj(name, bm, coll, [m], loc, rot, False, outline, parent)


def star(name, coll, r, depth, m, inner=0.5, points=5, loc=(0, 0, 0), rot=(0, 0, 0), outline=0.0, parent=None,
         bevel=0.0):
    """Flat star standing upright (in the XZ plane, facing -Y), `depth` thick along Y."""
    bm = bmesh.new()
    pts = star_pts(r, inner, points)
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(list(reversed(front)))
    bm.faces.new(back)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = C._obj(name, bm, coll, [m], loc, rot, False, outline, parent)
    if bevel:
        bv = ob.modifiers.new("Bevel", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = "NONE"
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def tube(name, coll, pts, radii, m, seg=16, yscale=1.0, outline=0.0, parent=None, cap_start=True, cap_end=True):
    """Tube along a path that lies in the XZ plane (rings perpendicular to the path, Y radius * yscale)."""
    pts = [Vector(p) for p in pts]
    bm = bmesh.new(); rings = []
    Y = Vector((0, 1, 0))
    for i, (c, r) in enumerate(zip(pts, radii)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = t.cross(Y).normalized()
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ring.append(bm.verts.new(c + nrm * (math.cos(a) * r) + Y * (math.sin(a) * r * yscale)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return C._obj(name, bm, coll, [m], (0, 0, 0), (0, 0, 0), True, outline, parent)


def along(name, coll, a, b, r, m, kind="ellipsoid", r2=None, flat=1.0, outline=0.0, parent=None, seg=14, pad=0.0):
    """Ellipsoid (or cone) whose long axis runs from a to b. flat scales the Y-ish thickness."""
    a, b = Vector(a), Vector(b); d = b - a
    if kind == "ellipsoid":
        ob = C.ellipsoid(name, coll, (r, r * flat, d.length / 2 + pad), m, (a + b) / 2, seg=seg, rings=max(6, seg // 2),
                         outline=outline, parent=parent)
    else:
        ob = C.cylinder(name, coll, r, d.length, m, (a + b) / 2, seg=seg, r2=r2, outline=outline, parent=parent)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return ob


def facing(normal):
    """Euler that turns a flat (thin in Y) feature to lie on a surface with this outward normal."""
    return Vector(normal).normalized().to_track_quat("Y", "Z").to_euler()


def facing_z(normal):
    """Euler that points an object's local Z (e.g. a torus axis or cylinder) along the normal."""
    return Vector(normal).normalized().to_track_quat("Z", "Y").to_euler()


class Surface:
    """Union of ellipsoids (centre, radii); front() finds the most -Y point at (x, z) and its normal."""

    def __init__(self, *ells):
        self.e = [(Vector(c), Vector(r)) for c, r in ells]

    def hit(self, x, z):
        best = None
        for c, r in self.e:
            k = 1 - ((x - c.x) / r.x) ** 2 - ((z - c.z) / r.z) ** 2
            if k > 0:
                y = c.y - r.y * math.sqrt(k)
                if best is None or y < best[0]:
                    best = (y, c, r)
        if best is None:
            raise ValueError(f"no surface at x={x:.3f} z={z:.3f}")
        y, c, r = best
        p = Vector((x, y, z))
        n = Vector(((p.x - c.x) / r.x ** 2, (p.y - c.y) / r.y ** 2, (p.z - c.z) / r.z ** 2)).normalized()
        return p, n

    def y(self, x, z):
        return self.hit(x, z)[0].y

    def curve(self, pts_xz, out=0.003):
        res = []
        for x, z in pts_xz:
            p, n = self.hit(x, z)
            res.append(tuple(p + n * out))
        return res
