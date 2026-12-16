"""One-off: Natural Earth 10m countries (India POV) -> small simplified JSON for engine/news_gfx.py.
usage: python3 -I make_map.py <in.geojson> <out.json>"""
import json, sys


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1; n = (dx * dx + dy * dy) ** 0.5 or 1e-12
        best, bi = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n
            if d > best:
                best, bi = d, i
        if bi is not None and best > tol:
            keep[bi] = True; stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def dp_ring(pts, tol):
    """Closed ring: simplify the two halves separately (start == end breaks plain Douglas-Peucker)."""
    h = len(pts) // 2
    return dp(pts[:h + 1], tol)[:-1] + dp(pts[h:], tol)


def area(r):
    return abs(sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r)))) / 2


src = json.load(open(sys.argv[1]))
out = {"source": "Natural Earth 1:10m Admin 0 countries, India point of view (ne_10m_admin_0_countries_ind), "
                  "public domain, naturalearthdata.com; simplified", "countries": []}
for f in src["features"]:
    p = f["properties"]; g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    name = p.get("NAME_EN") or p.get("NAME")
    rings_w, rings_i = [], []
    for poly in polys:
        ring = poly[0]
        if area(ring) < 0.05:
            continue
        w = dp_ring([(round(x, 2), round(y, 2)) for x, y in ring], 0.25)
        if len(w) >= 4:
            rings_w.append(w)
        if -5 < ring[0][1] < 45 and 55 < ring[0][0] < 105:   # detail only around India
            i = dp_ring([(round(x, 3), round(y, 3)) for x, y in ring], 0.03)
            if len(i) >= 4:
                rings_i.append(i)
    if not rings_w and not rings_i:
        continue
    out["countries"].append({"name": name, "iso": p.get("ISO_A3") if p.get("ISO_A3") != "-99" else p.get("ADM0_A3"),
                             "label": [round(p.get("LABEL_X", 0), 2), round(p.get("LABEL_Y", 0), 2)],
                             "world": rings_w, "detail": rings_i})
json.dump(out, open(sys.argv[2], "w"), separators=(",", ":"))
print(len(out["countries"]), "countries")
