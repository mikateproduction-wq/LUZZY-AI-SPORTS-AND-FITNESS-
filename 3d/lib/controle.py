"""Contrôle automatique d'un clip : appuis, sol, articulations, fluidité, boucle, collisions, équilibre."""
import math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import anim

ANG = lambda a, b: math.degrees(a.angle(b)) if a.length > 1e-6 and b.length > 1e-6 else 0
import os; SEUIL_GENOU = float(os.environ.get('SEUIL_GENOU', .065))
def check(b, clip, fps=30):
    pb = {}; add = lambda lvl, k, t, m: pb.setdefault((lvl, k), []).append((t, m))
    n = max(2, round(clip.dur * fps)); prev = prevv = None; names = [x for x in b.order if not x.startswith(anim.FINGERS + ('thumb', 'Root'))]
    parts = {k: np.isin(b.domb, [b.gi[g] for g in gs if g in b.gi]) for k, gs in {
        'main_l': ('hand_l', 'lowerarm_l', 'lowerarm_tw_l'), 'main_r': ('hand_r', 'lowerarm_r', 'lowerarm_tw_r'), 'tronc': ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01'), 'tete': ('head',),
        'jambe_l': ('thigh_l', 'calf_l'), 'jambe_r': ('thigh_r', 'calf_r'), 'buste': ('spine_02', 'spine_03')}.items()}
    faces = np.array([p.vertices[:3] for p in b.ob.data.polygons]); fdom = b.domb[faces[:, 0]]
    solid = {k: faces[np.isin(fdom, np.unique(b.domb[m]))] for k, m in parts.items()}
    sub = {}
    for k, f in solid.items(): ix, inv = np.unique(f, return_inverse=True); sub[k] = (ix, inv.reshape(-1, 3).tolist())
    fly3 = False; lowest = []; support = [p for p in clip.props if p.kind in ('marche', 'banc', 'chaise', 'tapis')]
    for i in range(n + 1):
        t = clip.dur * i / n; R, p = anim.sample(b, clip, t); H = b.h
        for k, e in b.err.items():
            if k.startswith('poignet'):
                if e > 95: add('ERREUR', f'{k} plié à plus de 95°', t, f'{e:.0f}°')
            elif e > .012: add('ERREUR' if e > .03 else 'attention', f'{k} : cible hors de portée', t, f'{e * 100:.1f} cm')
        for s in 'lr':
            th, sh = p[f'calf_{s}'] - p[f'thigh_{s}'], p[f'foot_{s}'] - p[f'calf_{s}']; ua, fa = p[f'lowerarm_{s}'] - p[f'upperarm_{s}'], p[f'hand_{s}'] - p[f'lowerarm_{s}']
            if ANG(th, sh) > 158: add('ERREUR', f'genou_{s} trop plié', t, f'{ANG(th, sh):.0f}°')
            if ANG(ua, fa) > 155: add('ERREUR', f'coude_{s} trop plié', t, f'{ANG(ua, fa):.0f}°')
            fwd = R[f'foot_{s}'] @ b.foot0[s]; a = ANG(fwd, -sh)                      # 90 = neutre
            if a < 48: add('attention', f'cheville_{s} trop fléchie', t, f'{90 - a:.0f}°')
            if a > 172: add('attention', f'cheville_{s} trop tendue', t, f'{a - 90:.0f}°')
            pelv = R['pelvis'].transposed() @ th; fl = math.degrees(math.atan2(-pelv.y, -pelv.z)); 
            if fl < -45 and fl > -170: add('attention', f'hanche_{s} : extension irréaliste', t, f'{-fl:.0f}°')
        for s in 'lr':                                          # genou d'appui dans l'axe du pied ; réception genou souple
            an, kn, hp = p[f'foot_{s}'], p[f'calf_{s}'], p[f'thigh_{s}']; d = R[f'foot_{s}'] @ b.foot0[s]; flat = an.z < b.ankle + .05 and abs(d.z) < .35; kf = ANG(kn - hp, an - kn)
            if flat and kf > 40 and kn.z > an.z + .2:
                n2 = Vector((-d.y, d.x, 0)).normalized(); off = abs((kn - an).dot(n2))
                if off > SEUIL_GENOU: add('attention', f'genou_{s} hors de l\'axe du pied', t, f'{off * 100:.1f} cm')
            low = min(p[f'foot_{s}'].z - b.ankle, p[f'ball_{s}'].z - b.ballz) < .008
            if fly3 and low and kf < 7: add('attention', f'réception genou_{s} verrouillé', t, f'{kf:.0f}°')
        both = [min(p[f'foot_{s}'].z - b.ankle, p[f'ball_{s}'].z - b.ballz) for s in 'lr']; air = min(both) > .012 and p['pelvis'].z > b.stand * .6; fly3 = air
        A = np.array([[*R[x].to_quaternion()] for x in names])
        if prev is not None:
            d = 2 * np.degrees(np.arccos(np.clip(np.abs((A * prev).sum(1)), 0, 1))); j = int(d.argmax())
            if d[j] > 32: add('ERREUR', f'saccade sur {names[j]}', t, f'{d[j]:.0f}° en 1/30 s')
            q = np.array(p['pelvis']); 
            if prevv is not None and np.linalg.norm(q - prevp) > .16: add('ERREUR', 'bassin qui saute', t, f'{np.linalg.norm(q - prevp) * 100:.0f} cm en 1/30 s')
            prevv = 1
        prev = A; prevp = np.array(p['pelvis'])
        if i == 0: first = {k: (R[k].copy(), p[k].copy()) for k in names}
        if i == n:
            g = max(math.degrees(first[k][0].to_quaternion().rotation_difference(R[k].to_quaternion()).angle) for k in names); g = min(g, 360 - g); dp = (first['pelvis'][1] - p['pelvis']).length
            if g > 2 or dp > .01: add('ERREUR', 'boucle non raccordée', t, f'{g:.0f}°, {dp * 100:.1f} cm')
        if i % 3 == 0:
            v = b.skin(R, p); z = v[:, 2].min(); lowest.append((t, z))
            if z < -.015: add('ERREUR' if z < -.03 else 'attention', f'traverse le sol ({b.gn[b.domb[v[:, 2].argmin()]]})', t, f'{-z * 100:.1f} cm')
        if i % 6 == 0:
            trees = {}; box = {k: (v[ix].min(0), v[ix].max(0)) for k, (ix, _) in sub.items()}
            for lim, sols, tol in (('main_l', ('tronc', 'tete', 'jambe_l', 'jambe_r'), .022), ('main_r', ('tronc', 'tete', 'jambe_l', 'jambe_r'), .022), ('jambe_l', ('jambe_r', 'buste'), .045), ('jambe_r', ('buste',), .045), ('main_l', ('main_r',), .02)):
                pts = v[parts[lim]][::4]
                for so in sols:
                    lo, hi = box[so]; near = pts[((pts > lo + tol * .5) & (pts < hi - tol * .5)).all(1)]; worst = 0          # seuls les points dans la boîte peuvent être à l'intérieur
                    if not len(near): continue
                    if so not in trees: trees[so] = BVHTree.FromPolygons(v[sub[so][0]].tolist(), sub[so][1])
                    for q in near:
                        q = Vector(q); r = trees[so].find_nearest(q, .12)
                        if r[0] is not None and r[3] > worst and (q - r[0]).dot(r[1]) < 0 and (q - r[0]).normalized().dot(-r[1]) > .8: worst = r[3]
                    if worst > tol: add('ERREUR' if worst > tol * 1.8 else 'attention', f'{lim} entre dans {so}', t, f'{worst * 100:.1f} cm')
            for pr in clip.props:
                if pr.kind in ('mur', 'marche', 'banc'):
                    w, d, h = pr.size or {'mur': (1.9, .07, 2.15), 'marche': (.70, .38, .18), 'banc': (1.10, .36, .42)}[pr.kind]; a = math.radians(-pr.yaw); c = np.array([pr.at[0], -pr.at[1]])
                    if pr.kind == 'mur': u = c / (np.linalg.norm(c) or 1); c = c + u * d / 2
                    q = v[:, :2] - c; x = q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a); y = q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a)
                    dep = np.minimum.reduce([w / 2 - np.abs(x), d / 2 - np.abs(y), h - v[:, 2]]); m = dep.max()
                    if m > .022: add('ERREUR' if m > .04 else 'attention', f'entre dans {pr.kind} ({b.gn[b.domb[dep.argmax()]]})', t, f'{m * 100:.1f} cm')
    fly = [t for t, z in lowest if z > .012]
    if fly: pb[('info', 'rien ne touche le sol')] = [(t, '') for t in fly]
    if clip.dur > 30: add('ERREUR', 'plus de 30 secondes', clip.dur, '')
    out = []
    for (lvl, k), L in sorted(pb.items(), key=lambda x: ('ERREUR', 'attention', 'info').index(x[0][0])):
        ts = [t for t, _ in L]; worst = max(L, key=lambda x: float(''.join(c for c in x[1].split(' ')[0] if c.isdigit() or c == '.') or 0))
        out.append(f'  {lvl:9s} {k} — de {min(ts):.1f} à {max(ts):.1f} s' + (f' (pire : {worst[1]} à {worst[0]:.1f} s)' if worst[1] else ''))
    return out
