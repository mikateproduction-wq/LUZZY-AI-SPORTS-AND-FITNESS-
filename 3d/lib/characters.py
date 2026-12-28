"""Construit l'homme et la femme LUZZY : même squelette (53 os), tenue de sport, sans texture externe."""
import bpy, bmesh, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import addon_utils

def _mpfb():
    bpy.utils.user_resource('EXTENSIONS', path='user_default', create=True)
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    return HumanService, TargetService

SPEC = {
    'homme': dict(
        macro=dict(gender=1.0, age=0.5, muscle=0.78, weight=0.46, proportions=0.85, height=0.56, cupsize=0.5, firmness=0.5,
                   race=dict(asian=0.0, caucasian=0.25, african=0.75)),
        skin='#8A5A3C', lips='#7A4636', hair='#17120F', top='#FF6B35', bottom='#22262E', shoe='#F4F4F2', sole='#FF6B35',
        sleeve=0.50, leg=0.72, bun=False),
    'femme': dict(
        macro=dict(gender=0.0, age=0.5, muscle=0.62, weight=0.44, proportions=0.85, height=0.52, cupsize=0.42, firmness=0.75,
                   race=dict(asian=0.1, caucasian=0.35, african=0.55)),
        skin='#A9714C', lips='#A04C48', hair='#1B1310', top='#FF6B35', bottom='#22262E', shoe='#F4F4F2', sole='#FF6B35',
        sleeve=0.0, leg=1.78, bun=True),
}

def _hex(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]

def _mat(name, color, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = _hex(color); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.35
    m.diffuse_color = _hex(color)
    return m

TWIST = {  # os de torsion : parent, os suivi, vrai si la torsion est côté main
    'upperarm_tw': ('clavicle', 'upperarm', False), 'thigh_tw': ('pelvis', 'thigh', False), 'lowerarm_tw': ('lowerarm', 'lowerarm', True)}

def add_twist_bones(rig, ob):
    """Répartit la torsion le long du bras et de la cuisse au lieu de tordre la peau à l'articulation."""
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); eb = rig.data.edit_bones
    for tw, (par, ref, _) in TWIST.items():
        for s in 'lr':
            b = eb.new(f'{tw}_{s}'); r = eb[f'{ref}_{s}']; b.head, b.tail, b.roll = r.head, r.tail, r.roll
            b.parent = eb['pelvis' if par == 'pelvis' else f'{par}_{s}']
    bpy.ops.object.mode_set(mode='OBJECT')
    for tw, (_, ref, distal) in TWIST.items():
        for s in 'lr':
            bone = rig.data.bones[f'{ref}_{s}']; a, d = bone.head_local, bone.tail_local - bone.head_local
            g = ob.vertex_groups[f'{ref}_{s}']; h = ob.vertex_groups.new(name=f'{tw}_{s}')
            for v in ob.data.vertices:
                w = next((e.weight for e in v.groups if e.group == g.index), 0)
                if w <= 0: continue
                t = max(0, min(1, (v.co - a).dot(d) / d.length_squared)); t = t * t * (3 - 2 * t)
                k = t if distal else 1 - t
                if k > .001: h.add([v.index], w * k, 'REPLACE'); g.add([v.index], w * (1 - k), 'REPLACE')

def build(name):
    HumanService, TargetService = _mpfb()
    S = SPEC[name]
    hu = HumanService.create_human(macro_detail_dict=S['macro'], feet_on_ground=True, scale=0.1)
    rig = HumanService.add_builtin_rig(hu, 'game_engine')
    TargetService.bake_targets(hu)
    for m in list(hu.modifiers): hu.modifiers.remove(m)
    rig.name = rig.data.name = f'{name}_rig'
    J = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones}
    gi = {g.name: g.index for g in hu.vertex_groups}
    deform = {rig.data.bones[i].name for i in range(len(rig.data.bones))}
    gname = {g.index: g.name for g in hu.vertex_groups}

    bm = bmesh.new(); bm.from_mesh(hu.data); bm.transform(hu.matrix_world)
    dl = bm.verts.layers.deform.verify()
    has = lambda v, g: gi[g] in v[dl]
    body_i, scalp_i = gi['body'], gi['scalp']
    eyes = {s: [v.co.copy() for v in bm.verts if has(v, f'helper-{s}-eye')] for s in 'lr'}
    keep_helper = [gi[g] for g in ('helper-l-eye', 'helper-r-eye', 'helper-l-eyelashes-1', 'helper-l-eyelashes-2', 'helper-r-eyelashes-1', 'helper-r-eyelashes-2')]
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if body_i not in v[dl] and not any(k in v[dl] for k in keep_helper)], context='VERTS')

    def dom(face):
        acc = {}
        for v in face.verts:
            for g, w in v[dl].items():
                n = gname[g]
                if n in deform: acc[n] = acc.get(n, 0) + w
        return max(acc, key=acc.get) if acc else 'head'

    def cut(bones, co, no):
        geom = set()
        for f in bm.faces:
            if dom(f) in bones: geom.add(f); geom.update(f.edges); geom.update(f.verts)
        bmesh.ops.bisect_plane(bm, geom=list(geom), dist=1e-5, plane_co=co, plane_no=no)

    H = max(v.co.z for v in bm.verts)
    hip_z = J['thigh_l'][0].z + 0.075 * H / 1.75
    limb = {}
    for s in 'lr':
        ua, ub = J[f'upperarm_{s}']; ad = (ub - ua)
        ta, tb = J[f'thigh_{s}'][0], J[f'calf_{s}'][0]; ca, cb = J[f'calf_{s}']
        limb[s] = dict(ua=ua, ad=ad, ta=ta, td=tb - ta, ca=ca, cd=cb - ca)
        if S['sleeve'] > 0: cut({f'upperarm_{s}', f'clavicle_{s}'}, ua + ad * S['sleeve'], ad.normalized())
        else: cut({f'upperarm_{s}', f'clavicle_{s}', 'spine_03', 'spine_02'}, ua + Vector((-.028 if s == 'l' else .028, 0, 0)), Vector((1 if s == 'l' else -1, 0, .12)).normalized())
        if S['leg'] <= 1: cut({f'thigh_{s}', f'calf_{s}'}, ta + (tb - ta) * S['leg'], (tb - ta).normalized())
        else: cut({f'calf_{s}', f'foot_{s}'}, ca + (cb - ca) * (S['leg'] - 1), (cb - ca).normalized())
        cut({f'calf_{s}', f'foot_{s}'}, cb + Vector((0, 0, .035)), Vector((0, 0, 1)))
    cut({'pelvis', 'spine_01', 'thigh_l', 'thigh_r'}, Vector((0, 0, hip_z)), Vector((0, 0, 1)))
    neck = J['neck_01'][0]
    neck_no = Vector((0, -.42, 1)).normalized(); neck_co = neck + Vector((0, 0, .012))
    cut({'neck_01', 'spine_03', 'clavicle_l', 'clavicle_r'}, neck_co, neck_no)

    mats = [_mat(f'{name}_peau', S['skin'], .55), _mat(f'{name}_haut', S['top'], .75), _mat(f'{name}_bas', S['bottom'], .7),
            _mat(f'{name}_cheveux', S['hair'], .8), _mat(f'{name}_levres', S['lips'], .5), _mat(f'{name}_oeil', '#F3F0EA', .25),
            _mat(f'{name}_iris', '#1E120B', .2), _mat(f'{name}_chaussure', S['shoe'], .6), _mat(f'{name}_semelle', S['sole'], .7)]
    SKIN, TOP, BOT, HAIR, LIPS, EYE, IRIS, SHOE, SOLE = range(9)

    def part(face):
        c = face.calc_center_median(); d = dom(face)
        if any(k in face.verts[0][dl] for k in keep_helper[:2]): return EYE
        if any(k in face.verts[0][dl] for k in keep_helper[2:]): return HAIR
        s = d[-1] if d[-2:] in ('_l', '_r') else None
        if d.startswith(('foot', 'ball')) or (d.startswith('calf') and c.z < J[f'calf_{s}'][1].z + .035): return SHOE
        if d.startswith(('thigh', 'calf')):
            L = limb[s]; tt = (c - L['ta']).dot(L['td']) / L['td'].length_squared; tc = (c - L['ca']).dot(L['cd']) / L['cd'].length_squared
            if c.z > hip_z: return TOP
            if S['leg'] <= 1: return BOT if tt < S['leg'] and d.startswith('thigh') else SKIN
            return BOT if d.startswith('thigh') or tc < S['leg'] - 1 else SKIN
        if d == 'pelvis': return BOT if c.z < hip_z else TOP
        if d.startswith('spine') or d.startswith('clavicle') or d.startswith('upperarm') or d == 'neck_01':
            if (c - neck_co).dot(neck_no) > 0 and abs(c.x) < .12: return SKIN
            if d == 'neck_01' : return SKIN if (c - neck_co).dot(neck_no) > 0 else TOP
            if c.z < hip_z: return BOT
            side = 'l' if c.x > 0 else 'r'; L = limb[side]
            if S['sleeve'] > 0:
                return SKIN if d.startswith('upperarm') and (c - L['ua']).dot(L['ad']) / L['ad'].length_squared > S['sleeve'] else TOP
            no = Vector((1 if side == 'l' else -1, 0, .12)).normalized()
            return SKIN if (c - (L['ua'] + Vector((-.028 if side == 'l' else .028, 0, 0)))).dot(no) > 0 else TOP
        if all(scalp_i in v[dl] for v in face.verts): return HAIR
        if sum(gi['lips'] in v[dl] for v in face.verts) >= 3: return LIPS
        return SKIN

    bm.faces.ensure_lookup_table(); bm.verts.index_update()
    kind = {f: part(f) for f in bm.faces}
    # Suppression des pieds nus : la chaussure les remplace. Coordonnées gardées pour sa forme.
    feet = {s: [v.co.copy() for f, k in kind.items() if k == SHOE and (f.calc_center_median().x > 0) == (s == 'l') for v in f.verts] for s in 'lr'}
    body_tree = BVHTree.FromBMesh(bm)

    out = bmesh.new(); odl = out.verts.layers.deform.verify()
    def copy_faces(faces, mat, offset=None, smooth=0, hem=0.0, bust=0, sink=()):
        vm = {}; new = []
        for f in faces:
            vs = []
            for v in f.verts:
                if v not in vm:
                    nv = out.verts.new(v.co)
                    for g, w in v[dl].items():
                        if gname[g] in deform: nv[odl][g] = w
                    vm[v] = nv
                vs.append(vm[v])
            try: nf = out.faces.new(vs)
            except ValueError: continue
            nf.material_index = mat; nf.smooth = True; new.append(nf)
        verts = list(vm.values())
        border = {nv for nv in verts if any(len(e.link_faces) == 1 for e in nv.link_edges)}
        for _ in range(smooth): bmesh.ops.smooth_vert(out, verts=[v for v in verts if v not in border], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        if bust:                                               # brassière de sport : volume adouci à l'avant de la poitrine
            import numpy as np
            zc = (J['spine_03'][0].z + J['upperarm_l'][0].z) / 2 - .035; st, hx, hz = .005, .17, .19
            nx, nz = int(2 * hx / st), int(2 * hz / st); g = np.full((nx, nz), np.nan)
            for i in range(nx):
                for j in range(nz):
                    h = body_tree.ray_cast(Vector((-hx + i * st, -1, zc - hz + j * st)), Vector((0, 1, 0)))
                    if h[0]: g[i, j] = h[0].y
            m = ~np.isnan(g); k = np.exp(-.5 * (np.arange(-16, 17) * st / .026) ** 2)
            def blur(q):
                for ax in (0, 1): q = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), ax, q)
                return q
            sm = blur(np.where(m, g, 0)) / np.maximum(blur(m.astype(float)), 1e-6)
            for v in verts:
                if v.co.y > J['spine_03'][0].y - .03: continue
                fx, fz = (v.co.x + hx) / st, (v.co.z - zc + hz) / st; i, j = int(fx), int(fz)
                if not (0 <= i < nx - 1 and 0 <= j < nz - 1): continue
                y = (sm[i, j] * (1 - fx + i) + sm[i + 1, j] * (fx - i)) * (1 - fz + j) + (sm[i, j + 1] * (1 - fx + i) + sm[i + 1, j + 1] * (fx - i)) * (fz - j)
                w = max(0, 1 - max(0, abs(v.co.x) - .085) / .045) * max(0, 1 - max(0, abs(v.co.z - zc) - .10) / .06); v.co.y += (y - v.co.y) * w
        if sink:
            out.normal_update()
            for v, nv in vm.items():
                if v in sink: nv.co -= nv.normal * .005
        if offset:
            out.normal_update()
            shift = {nv: nv.normal * offset(nv.co) for nv in verts}
            for nv, d in shift.items(): nv.co += d
        if hem:
            edges = [e for f in new for e in f.edges if len(e.link_faces) == 1]
            r = bmesh.ops.extrude_edge_only(out, edges=list(set(edges)))
            nvs = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
            inv = {}
            out.normal_update()
            src = {}
            for e in (g for g in r['geom'] if isinstance(g, bmesh.types.BMEdge)): pass
            for nv in nvs:
                near = min((v for v in border), key=lambda b: (b.co - nv.co).length_squared)
                inv[nv] = near.normal.copy() * -hem
                for g, w in near[odl].items(): nv[odl][g] = w
            for nv, d in inv.items(): nv.co += d
            for g in r['geom']:
                if isinstance(g, bmesh.types.BMFace): g.material_index = mat; g.smooth = True
        return verts

    by = lambda k: [f for f, x in kind.items() if x == k]
    skin = by(SKIN); touch = {v for f in skin for v in f.verts}
    margin = [f for f, k in kind.items() if k in (TOP, BOT) and any(v in touch for v in f.verts)]
    touch |= {v for f in margin for v in f.verts}
    margin += [f for f, k in kind.items() if k in (TOP, BOT) and f not in set(margin) and any(v in touch for v in f.verts)]
    bare = {v for f in skin for v in f.verts}
    copy_faces(skin + margin, SKIN, sink={v for f in margin for v in f.verts} - bare); copy_faces(by(LIPS), LIPS)
    copy_faces(by(TOP), TOP, offset=lambda c: .007 if name == 'femme' else .010, smooth=6 if name == 'homme' else 5, hem=.014, bust=0 if name == 'homme' else 26)
    def bottom_offset(c):
        if S['leg'] > 1: return .005
        t = max(0, min(1, (hip_z - c.z) / (S['leg'] * limb['l']['td'].length)))
        return .008 + .017 * t
    copy_faces(by(BOT), BOT, offset=bottom_offset, smooth=4 if S['leg'] <= 1 else 2, hem=.014 if S['leg'] <= 1 else .006)
    top_z = H
    copy_faces([f for f in by(HAIR) if all(scalp_i in v[dl] for v in f.verts)], HAIR, offset=lambda c: .006 + .012 * max(0, min(1, (c.z - (top_z - .10)) / .09)), smooth=2, hem=.012)
    copy_faces([f for f in by(HAIR) if not all(scalp_i in v[dl] for v in f.verts)], HAIR)
    # Yeux : iris = faces tournées vers l'avant, au centre du globe.
    for s in 'lr':
        cen = sum(eyes[s], Vector()) / len(eyes[s]); rad = max((p - cen).length for p in eyes[s])
        vs = bmesh.ops.create_uvsphere(out, u_segments=20, v_segments=14, radius=rad * .98)['verts']
        for v in vs:
            v.co = Vector((v.co.x, -v.co.z, v.co.y)) + cen; v[odl][gi['head']] = 1
        for f in {f for v in vs for f in v.link_faces}:
            c = f.calc_center_median() - cen; f.smooth = True
            f.material_index = IRIS if -c.y / rad > .86 else EYE
        # Sourcils : ruban posé sur la peau.
        sg = 1 if s == 'l' else -1; pts = []
        for i in range(9):
            t = i / 8; x = cen.x + sg * (-.016 + .040 * t); z = cen.z + .0225 + .0055 * math.sin(math.pi * min(1, t * 1.15)) - .004 * t
            hit = body_tree.ray_cast(Vector((x, cen.y - .15, z)), Vector((0, 1, 0)))
            if hit[0]: pts.append((hit[0] + hit[1] * .0018, .0036 * (1 - .65 * t)))
        prev = None
        for p, w in pts:
            a = out.verts.new(p + Vector((0, 0, w))); b = out.verts.new(p - Vector((0, 0, w)))
            for q in (a, b): q[odl][gi['head']] = 1
            if prev:
                f = out.faces.new((prev[0], prev[1], b, a) if sg > 0 else (a, b, prev[1], prev[0])); f.material_index = HAIR; f.smooth = True
            prev = (a, b)
    if S['bun']:
        hc = Vector((0, J['head'][0].y + .055, H + .004))
        vs = bmesh.ops.create_uvsphere(out, u_segments=20, v_segments=14, radius=.043)['verts']
        for v in vs:
            r = 1 + .05 * math.sin(6 * math.atan2(v.co.y, v.co.x)); v.co = Vector((v.co.x * r, v.co.y * r, v.co.z * .82)) + hc; v[odl][gi['head']] = 1
        for f in {f for v in vs for f in v.link_faces}: f.material_index = HAIR; f.smooth = True
    # Baskets : sections le long du pied.
    for s in 'lr':
        P = feet[s]; an = J[f'foot_{s}'][0]; ball = J[f'ball_{s}'][0]; tip = J[f'ball_{s}'][1]
        fwd = Vector((tip.x - an.x, tip.y - an.y, 0)).normalized(); side = Vector((-fwd.y, fwd.x, 0))
        u = [(p - an).dot(fwd) for p in P]; u0, u1 = min(u) - .008, max(u) + .012
        ballu = (ball - an).dot(fwd); N, M = 18, 24
        def section(t):
            uu = u0 + (u1 - u0) * t
            near = [p for p, q in zip(P, u) if abs(q - max(min(uu, u1 - .02), u0 + .012)) < .016 and p.z < an.z + .035]
            w = [(p - an).dot(side) for p in near]
            return uu, (min(w) + max(w)) / 2, (max(w) - min(w)) / 2 + .006, max(p.z for p in near) + .008
        secs = [section(i / (N - 1)) for i in range(N)]
        for _ in range(3):
            secs = [secs[0]] + [tuple([secs[i][0]] + [(secs[i-1][k] + 2 * secs[i][k] + secs[i+1][k]) / 4 for k in (1, 2, 3)]) for i in range(1, N - 1)] + [secs[-1]]
        def weight(v, uu):
            b = max(0, min(1, (uu - ballu + .025) / .05)); v[odl][gi[f'foot_{s}']] = 1 - b
            if b > 0: v[odl][gi[f'ball_{s}']] = b
        def taper(i):
            t = i / (N - 1); a = min(1, math.sqrt(max(0, 1 - ((.09 - t) / .09) ** 2)) if t < .09 else 1); b = math.sqrt(max(.0, 1 - ((t - .80) / .2005) ** 2)) if t > .80 else 1
            return max(.30, a) * max(.18, b)
        def loft(z_of, mat, grow):
            rings = []
            for i, (uu, c, w, top) in enumerate(secs):
                k = taper(i); ring = []
                for j in range(M):
                    a = 2 * math.pi * j / M; ca, sa = math.cos(a), math.sin(a)
                    x = math.copysign(abs(ca) ** .75, ca) * (w * k + grow); z = z_of(sa, top, i)
                    v = out.verts.new(Vector((an.x, an.y, 0)) + fwd * uu + side * (c + x) + Vector((0, 0, z))); weight(v, uu); ring.append(v)
                rings.append(ring)
            fs = []
            for a, b in zip(rings, rings[1:]):
                for j in range(M): fs.append(out.faces.new((a[j], a[(j + 1) % M], b[(j + 1) % M], b[j])))
            fs += [out.faces.new(rings[0][::-1]), out.faces.new(rings[-1])]
            for f in fs: f.material_index = mat; f.smooth = True
            bmesh.ops.recalc_face_normals(out, faces=fs)
        def upper(sa, top, i):
            t = i / (N - 1); h = min(top, an.z + .032); h = h if t < .45 else h * (1 - .10 * (t - .45)); 
            if t > .8: h = .045 + (h - .045) * math.sqrt(max(0, 1 - ((t - .8) / .21) ** 2))
            return .004 + (h - .004) * (.5 + .5 * math.copysign(abs(sa) ** .8, sa))
        loft(upper, SHOE, 0)
        loft(lambda sa, top, i: -.004 + .013 * (sa * 1.0) + (.004 * max(0, (i / (N - 1) - .8) / .2)), SOLE, .005)

    bmesh.ops.recalc_face_normals(out, faces=[f for f in out.faces if f.material_index in (EYE, IRIS)])
    me = bpy.data.meshes.new(name); out.to_mesh(me); out.free(); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    order = sorted(gname.items())
    for i, n in order: ob.vertex_groups.new(name=n)
    for i, n in order:
        if n not in deform: ob.vertex_groups.remove(ob.vertex_groups[n])
    bpy.data.objects.remove(hu)
    # Au plus 4 os par sommet : limite du temps réel sur mobile.
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    add_twist_bones(rig, ob)
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    from mathutils import Matrix
    low = min(v.co.z for v in me.vertices); T = Matrix.Translation((0, 0, -low)); me.transform(T); rig.data.transform(T)
    mod = ob.modifiers.new('Squelette', 'ARMATURE'); mod.object = rig; mod.use_deform_preserve_volume = False
    ob.parent = rig
    bpy.context.view_layer.update()
    return rig, ob
