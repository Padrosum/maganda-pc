"""Gerçekçi ağaçlar -> assets/trees.glb

Şehirdeki eski top ağaçların (iki ikosfer + silindir) yerine dallı gövde ve
yaprak kartlarından oluşan üç tür: geniş taçlı çınar (A), yuvarlak ıhlamur (B),
tepelerde çam (C), Körfez sahilinde palmiye (P). Her türün yakın (hi) ve uzak (lo) sürümü var.

Nesneler: Tree_<tür>_<hi|lo>_bark / _leaf. Orijin gövde dibinde, ölçek 1 =
eski `tree(s=1)` boyu (taç tepesi ~5,5 m). Yaprak kartlarının UV'si tam doku;
yaprak dokusu, yumuşak küresel normaller ve taç gölgesi web/src/trees.js'te.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import lib  # noqa: E402
from lib import V, empty, mat  # noqa: E402

lib.reset()
BARK = mat("Tree_Bark", (0.16, 0.12, 0.09), rough=0.92)
LEAF = mat("Tree_Leaves", (0.30, 0.42, 0.18), rough=0.8)
NEEDLE = mat("Tree_Needles", (0.18, 0.30, 0.15), rough=0.85)


class Mesh:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def tube(self, pts, radii, seg):
        """Çoklu çizgi boyunca halkalı boru (uçlar açık); halkalar yönü yumuşak döndürür."""
        bm, rings = self.bm, []
        prev_side = None
        for i, (p, r) in enumerate(zip(pts, radii)):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = prev_side if prev_side is not None else d.orthogonal().normalized()
            side = (side - d * side.dot(d)).normalized()
            prev_side = side
            up = d.cross(side).normalized()
            rings.append([bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * r)
                          for a in (2 * math.pi * k / seg for k in range(seg))])
        for i in range(len(rings) - 1):
            for k in range(seg):
                a, b = rings[i][k], rings[i][(k + 1) % seg]
                c, e = rings[i + 1][(k + 1) % seg], rings[i + 1][k]
                f = bm.faces.new((a, b, c, e))
                f.smooth = True
                v0, v1 = i / (len(rings) - 1) * 3, (i + 1) / (len(rings) - 1) * 3
                for loop, uv in zip(f.loops, ((k / seg, v0), ((k + 1) / seg, v0), ((k + 1) / seg, v1), (k / seg, v1))):
                    loop[self.uv].uv = uv

    def card(self, c, size, normal, spin):
        """Yaprak kartı: c merkezli kare, normal yönüne bakar, kendi ekseninde spin kadar döner."""
        n = Vector(normal).normalized()
        q = n.to_track_quat("Z", "Y" if abs(n.z) < 0.95 else "X")
        R = q.to_matrix() @ Matrix.Rotation(spin, 3, "Z")
        h = size / 2
        vs = [self.bm.verts.new(Vector(c) + R @ Vector((x, y, 0))) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))]
        f = self.bm.faces.new(vs)
        f.smooth = True
        for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[self.uv].uv = uv

    def build(self, name, m, parent):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = parent
        return ob


def curve(p0, d, length, n, bend, rnd):
    """Hafif kıvrılan dal ekseni: her adımda yön rastgele sapar, ucu yukarı kalkar."""
    pts, p, d = [V(p0)], V(p0), V(d).normalized()
    for _ in range(n):
        d = (d + Vector((rnd.uniform(-bend, bend), rnd.uniform(-bend, bend), rnd.uniform(-bend, bend) + 0.06))).normalized()
        p = p + d * (length / n)
        pts.append(p)
    return pts


def broadleaf(kind, lod, seed):
    """A: çınar (yüksek gövde, geniş, seyrek taç); B: ıhlamur (kısa gövde, yuvarlak, sık)."""
    rnd = random.Random(seed)
    bark, leaf = Mesh(), Mesh()
    seg = 7 if lod == "hi" else 5
    trunk_h = 2.6 if kind == "A" else 1.9
    crown_c = V((0, 0, 3.9 if kind == "A" else 3.4))
    crown_r = V((2.2, 2.2, 1.65)) if kind == "A" else V((1.85, 1.85, 1.75))
    trunk = curve((0, 0, -0.15), (0, 0, 1), trunk_h + 0.6, 5, 0.06, rnd)
    bark.tube(trunk, [0.2 - 0.07 * i / 5 for i in range(6)], seg)
    # kök şişkinliği
    bark.tube([V((0, 0, -0.15)), V((0, 0, 0.35))], [0.3, 0.19], seg)
    tips = []
    nb = 7 if kind == "A" else 6
    for b in range(nb):
        a = 2 * math.pi * (b + rnd.uniform(-0.25, 0.25)) / nb
        h0 = trunk_h * rnd.uniform(0.78, 1.02)
        out = Vector((math.cos(a), math.sin(a), rnd.uniform(0.7, 1.4) if kind == "A" else rnd.uniform(0.5, 1.0)))
        L = rnd.uniform(1.9, 2.6) if kind == "A" else rnd.uniform(1.6, 2.1)
        pts = curve(trunk[0] + (trunk[-1] - trunk[0]) * (h0 / (trunk_h + 0.6)), out, L, 4, 0.18, rnd)
        bark.tube(pts, [0.1 - 0.018 * i for i in range(5)], seg - 2)
        tips.append(pts[-1])
        # ikincil dallar
        for s in range(2 if lod == "hi" else 1):
            q = pts[rnd.randint(2, 3)]
            d2 = (out + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 0.8)))).normalized()
            p2 = curve(q, d2, rnd.uniform(0.8, 1.3), 3, 0.25, rnd)
            if lod == "hi":
                bark.tube(p2, [0.04, 0.033, 0.025, 0.016], 4)
            tips.append(p2[-1])
    # yaprak kartları: taç elipsoidinin içinde, kabuğa yakın yoğun; dal uçlarının çevresinde öbek
    ncard = (150 if kind == "A" else 170) if lod == "hi" else 46
    size = (1.05 if lod == "hi" else 1.75)
    for i in range(ncard):
        if i % 3 == 0 and tips:
            t = tips[rnd.randrange(len(tips))]
            p = t + Vector((rnd.gauss(0, 0.45), rnd.gauss(0, 0.45), rnd.gauss(0, 0.35)))
        else:
            while True:
                u = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
                if 0.35 < u.length <= 1:
                    break
            u = u.normalized() * (u.length ** 0.45)  # kabuğa doğru it
            p = crown_c + Vector((u.x * crown_r.x, u.y * crown_r.y, u.z * crown_r.z))
        # karta dışa yakın ama karışık yön: hem yandan hem üstten dolu görünsün
        out = (p - crown_c).normalized()
        nrm = (out + Vector((rnd.gauss(0, 0.8), rnd.gauss(0, 0.8), rnd.gauss(0, 0.8)))).normalized()
        leaf.card(p, size * rnd.uniform(0.8, 1.2), nrm, rnd.uniform(0, math.pi * 2))
    return bark, leaf


def pine(lod, seed):
    """C: çam; düz gövde, kat kat aşağı sarkan dal katları, katlarda iğne kartları."""
    rnd = random.Random(seed)
    bark, leaf = Mesh(), Mesh()
    seg = 6 if lod == "hi" else 5
    H = 6.4
    trunk = [V((0, 0, -0.15 + H * i / 6)) + Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0)) for i in range(7)]
    bark.tube(trunk, [0.2 - 0.03 * i for i in range(7)], seg)
    tiers = 7 if lod == "hi" else 5
    for t in range(tiers):
        z = 1.5 + (H - 1.7) * t / (tiers - 1)
        rad = 1.9 * (1 - t / tiers) + 0.35
        nb = 6 if lod == "hi" else 4
        for b in range(nb):
            a = 2 * math.pi * (b + rnd.uniform(-0.3, 0.3)) / nb + t * 0.7
            d = Vector((math.cos(a), math.sin(a), -0.18))
            pts = curve((0, 0, z), d, rad, 3, 0.08, rnd)
            if lod == "hi":
                bark.tube(pts, [0.05, 0.035, 0.022, 0.012], 4)
            cards = 5 if lod == "hi" else 3
            for k in range(cards):
                f = (k + 1) / cards
                p = pts[0].lerp(pts[-1], f) + Vector((0, 0, 0.05))
                nrm = Vector((d.x * 0.3 + rnd.gauss(0, 0.3), d.y * 0.3 + rnd.gauss(0, 0.3), 1)).normalized()
                leaf.card(p, (1.0 + 0.6 * (1 - f)) * (1 if lod == "hi" else 1.4), nrm, a + rnd.uniform(-0.4, 0.4))
                if lod == "hi" and k % 2 == 0:  # yan kart: yandan bakınca da dolu
                    side = Vector((-d.y, d.x, 0.25)).normalized()
                    leaf.card(p, 0.9, side, rnd.uniform(0, 6.28))
    leaf.card(V((0, 0, H + 0.1)), 1.0, (1, 0, 0.2), 0)
    leaf.card(V((0, 0, H + 0.1)), 1.0, (0, 1, 0.2), 0)
    return bark, leaf


def palm(lod, seed):
    """P: palmiye (Körfez); hafif kavisli halkalı gövde, tepede kemer gibi sarkan yaprak kolları."""
    rnd = random.Random(seed)
    bark, leaf = Mesh(), Mesh()
    seg = 7 if lod == "hi" else 5
    H = 6.8
    lean = Vector((rnd.uniform(0.5, 0.8), rnd.uniform(-0.2, 0.2), 0))
    n = 9 if lod == "hi" else 5
    trunk = [V((0, 0, -0.15)) + lean * ((i / n) ** 2) + V((0, 0, H * i / n)) for i in range(n + 1)]
    # gövde halkaları: palmiyenin pürüzlü kabuğu (yarıçap hafif dalgalı)
    radii = [0.2 - 0.06 * i / n + (0.018 if i % 2 else 0) for i in range(n + 1)]
    bark.tube(trunk, radii, seg)
    top = trunk[-1]
    nf = 11 if lod == "hi" else 7
    for f in range(nf):
        a = 2 * math.pi * (f + rnd.uniform(-0.25, 0.25)) / nf
        d = Vector((math.cos(a), math.sin(a), 0))
        L = rnd.uniform(2.6, 3.4)
        steps = 6 if lod == "hi" else 4
        pts = []
        for k in range(steps + 1):
            t = k / steps
            # kemer: önce yükselir, sonra uca doğru sarkar
            pts.append(top + d * (L * t) + V((0, 0, 0.9 * math.sin(t * math.pi * 0.8) - 1.3 * t * t)))
        if lod == "hi":
            bark.tube(pts, [0.035 * (1 - 0.8 * k / steps) for k in range(steps + 1)], 3)
        side = Vector((-d.y, d.x, 0))
        for k in range(1, steps + 1):
            t = k / steps
            p = pts[k]
            sz = (1.25 - 0.55 * t) * (1 if lod == "hi" else 1.35)
            # yaprakçıklar kolun iki yanında aşağı sarkar
            for sg in (-1, 1):
                q = p + side * (sg * sz * 0.38) - V((0, 0, 0.12))
                nrm = (V((0, 0, 1)) + side * (sg * 0.9) - d * 0.2).normalized()
                leaf.card(q, sz, nrm, a + sg * 0.7)
    for k in range(5 if lod == "hi" else 3):  # tepe tomurcuğu
        a = rnd.uniform(0, 6.28)
        leaf.card(top + V((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.35)), 0.9, (math.cos(a), math.sin(a), 1.2), a)
    return bark, leaf


root = empty("Trees_Lib", size=1)
tris = {}
for kind in ("A", "B", "C", "P"):
    for lod in ("hi", "lo"):
        seed = {"A": 11, "B": 23, "C": 37, "P": 41}[kind]
        b, lf = pine(lod, seed) if kind == "C" else palm(lod, seed) if kind == "P" else broadleaf(kind, lod, seed)
        ob_b = b.build(f"Tree_{kind}_{lod}_bark", BARK, root)
        ob_l = lf.build(f"Tree_{kind}_{lod}_leaf", NEEDLE if kind == "C" else LEAF, root)
        tris[f"{kind}_{lod}"] = sum(len(p.vertices) - 2 for o in (ob_b, ob_l) for p in o.data.polygons)

out = os.path.join(lib.ASSETS, "trees.glb")
lib.export_glb(root, out, animations=False, draco=True)
print("UCGEN agaclar", tris)
if "--preview" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "trees.blend"))
