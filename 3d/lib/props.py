"""Accessoires simples, au style du studio."""
import bpy, bmesh, math
from mathutils import Matrix, Vector
from anim import _v

COL = {'mur': (.62, .66, .72), 'bois': (.62, .40, .22), 'metal': (.16, .18, .22), 'orange': (1, .15, .036), 'tapis': (.10, .13, .19), 'marche': (.16, .18, .22)}
def _mat(k):
    m = bpy.data.materials.get('acc_' + k)
    if not m:
        m = bpy.data.materials.new('acc_' + k); m.use_nodes = True; n = m.node_tree.nodes['Principled BSDF']; n.inputs['Base Color'].default_value = (*COL[k], 1); n.inputs['Roughness'].default_value = .75
    return m
def _obj(name, parts):
    """parts : liste de (forme, taille, centre, couleur, rotation)"""
    bm = bmesh.new(); mats = []
    for shape, size, cen, col, rot in parts:
        if col not in mats: mats.append(col)
        n0 = set(bm.faces); 
        if shape == 'box':
            r = bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=r['verts'])
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in set(r['verts'])], offset=min(.012, min(size) * .25), segments=2, affect='EDGES')
        else: bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=size[0], radius2=size[0], depth=size[2])
        fs = [f for f in bm.faces if f not in n0]; vs = list({v for f in fs for v in f.verts}); bmesh.ops.transform(bm, matrix=Matrix.Translation(cen) @ rot.to_4x4(), verts=vs)
        for f in fs: f.material_index = mats.index(col); f.smooth = shape != 'box'
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for c in mats: me.materials.append(_mat(c))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
I = Matrix.Identity(3); RX = Matrix.Rotation(math.pi / 2, 3, 'X'); RY = Matrix.Rotation(math.pi / 2, 3, 'Y')

def make(prop, i=0):
    """Crée l'objet et renvoie (objet, fonction de mise à jour(corps, temps, durée))."""
    k, s = prop.kind, prop.size; at = _v(prop.at); q = Matrix.Rotation(math.radians(prop.yaw), 3, 'Z'); n = f'acc_{k}_{i}'
    static = lambda o: (setattr(o, 'matrix_world', Matrix.Translation(at) @ q.to_4x4()), (o, None))[1]
    if k == 'tapis': w, d, h = s or (.75, 1.95, .012); return static(_obj(n, [('box', (w, d, h), (0, 0, -h / 2 + .0005), 'tapis', I)]))
    if k == 'mur':   # at = surface du mur ; l'épaisseur s'éloigne du personnage
        w, d, h = s or (1.9, .07, 2.15); away = q.transposed() @ Vector((at.x, at.y, 0)); sg = 1 if away.y >= 0 else -1; return static(_obj(n, [('box', (w, d, h), (0, sg * d / 2, h / 2), 'mur', I)]))
    if k == 'chaise':
        w, d, h = s or (.44, .42, .45); p = [('box', (w, d, .035), (0, 0, h - .0175), 'bois', I)]
        for x in (-1, 1):
            for y in (-1, 1): p.append(('cyl', (.014, 0, h - .03), (x * (w / 2 - .03), y * (d / 2 - .03), (h - .03) / 2), 'metal', I))
            if not prop.k.get('sans_dossier'): p.append(('cyl', (.012, 0, .46), (x * (w / 2 - .03), d / 2 - .02, h + .21), 'metal', I))
        if not prop.k.get('sans_dossier'): p.append(('box', (w, .02, .20), (0, d / 2 - .02, h + .35), 'bois', I))
        return static(_obj(n, p))
    if k == 'banc':
        w, d, h = s or (1.10, .36, .42); p = [('box', (w, d, .07), (0, 0, h - .035), 'marche', I)]
        for x in (-1, 1): p.append(('box', (.06, d * .8, h - .07), (x * (w / 2 - .12), 0, (h - .07) / 2), 'metal', I))
        return static(_obj(n, p))
    if k == 'marche': w, d, h = s or (.70, .38, .18); return static(_obj(n, [('box', (w, d, h - .02), (0, 0, (h - .02) / 2), 'marche', I), ('box', (w + .01, d + .01, .02), (0, 0, h - .01), 'orange', I)]))
    if k == 'barre': w, r, h = s or (1.0, .02, .12); return static(_obj(n, [('cyl', (r, 0, w), (0, 0, h), 'metal', RY)] + [('box', (.05, .22, h), (x * w / 2, 0, h / 2), 'metal', I) for x in (-1, 1)]))
    if k == 'cadre':
        w, d, h = s or (.95, .12, 2.10); return static(_obj(n, [('box', (.09, d, h), (x * (w / 2 + .045), 0, h / 2), 'mur', I) for x in (-1, 1)] + [('box', (w + .18, d, .09), (0, 0, h + .045), 'mur', I)]))
    if k in ('elastique', 'serviette'):
        r = .009 if k == 'elastique' else .018; o = _obj(n, [('cyl', (r, 0, 1), (0, 0, 0), 'orange', I)]); a, b_ = prop.k['de'], prop.k['a']
        def pt(b, x): return b.F[x][1].copy() if isinstance(x, str) else _v(x)
        def upd(b, t, dur):
            p, c = pt(b, a), pt(b, b_); d = c - p; o.matrix_world = Matrix.LocRotScale((p + c) / 2, d.to_track_quat('Z', 'Y'), (1, 1, max(.01, d.length)))
        return o, upd
    if k == 'corde':  # tours = nombre de tours par boucle ; phase = tours de décalage (0 = la corde passe sous les pieds à t = 0)
        bm = bmesh.new(); N = 40; ring = None
        for j in range(N + 1):
            a = math.pi * j / N; x, z = -math.cos(a), -math.sin(a) ** .8; tx, tz = math.sin(a), -math.cos(a); L = math.hypot(tx, tz) or 1; nx, nz = -tz / L, tx / L
            new = [bm.verts.new((x + nx * .006 * math.cos(c), .006 * math.sin(c), z + nz * .006 * math.cos(c))) for c in (2 * math.pi * m / 6 for m in range(6))]
            if ring: [bm.faces.new((ring[m], ring[(m + 1) % 6], new[(m + 1) % 6], new[m])) for m in range(6)]
            ring = new
        me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); me.materials.append(_mat('orange')); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); tours, phase = prop.k.get('tours', 1), prop.k.get('phase', 0)
        def upd(b, t, dur):
            p, c = b.F['main_l'][1], b.F['main_r'][1]; m = (p + c) / 2; R = Matrix.Rotation(-2 * math.pi * (tours * t / dur + phase), 3, 'X'); low = -b.rope_air if hasattr(b, 'rope_air') else .012
            o.matrix_world = Matrix.Translation(m) @ R.to_4x4() @ Matrix.Diagonal((abs(p.x - c.x) / 2, 1, prop.k.get('long', m.z - low), 1))
        return o, upd
    raise ValueError(f'accessoire inconnu : {k}')
