"""Exporte les personnages et les clips pour l'app. Usage : venv/bin/python export_app.py modeles | <id> [<id> ...]"""
import os; RACINE = os.path.dirname(os.path.abspath(__file__))
import sys, os, json, struct, zlib, math, importlib.util
sys.path.insert(0, RACINE + '/lib')
import numpy as np, bpy, anim, props, controle
OUT = RACINE + '/app3d/data'; os.makedirs(OUT, exist_ok=True); FPS = 24
bpy.ops.wm.open_mainfile(filepath=RACINE + '/personnages.blend')
B = {n: anim.Body(n) for n in ('homme', 'femme')}
def pack(path, head, arrays):
    """en-tête JSON + tableaux little-endian, le tout compressé (deflate)."""
    blob = b''; head = dict(head); head['t'] = []
    for k, a in arrays:
        while len(blob) % 4: blob += b'\0'
        head['t'].append([k, a.dtype.str[1:], len(blob), a.size]); blob += a.tobytes()
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    open(path, 'wb').write(zlib.compress(struct.pack('<I', len(h)) + h + blob, 9)[2:-4])
def tris(me):
    me.calc_loop_triangles(); n = len(me.loop_triangles); i = np.empty(n * 3, 'i4'); m = np.empty(n, 'i4'); me.loop_triangles.foreach_get('vertices', i); me.loop_triangles.foreach_get('material_index', m); o = m.argsort(kind='stable'); return i.reshape(-1, 3)[o], m[o]
def color(mat): return [round(c, 4) for c in mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]], round(mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value, 2)
def model(n):
    b = B[n]; me = b.ob.data; idx, mi = tris(me); v = b.v; lo, hi = v.min(0), v.max(0); q = np.round((v - lo) / (hi - lo) * 65535).astype('<u2')
    nm = np.empty(len(v) * 3); me.vertices.foreach_get('normal', nm); order = np.argsort(-b.W, 1)[:, :4]; w = np.take_along_axis(b.W, order, 1); w = np.round(w / w.sum(1, keepdims=True) * 255).astype('u1'); bi = {x: i for i, x in enumerate(b.order)}
    si = np.array([bi[x] for x in b.gn], 'u1')[order]; groups = [[int(k), int((mi < k).sum() * 3), int((mi == k).sum() * 3)] for k in np.unique(mi)]
    pack(f'{OUT}/{n}.bin', dict(bones=[[x, bi[b.par[x]] if b.par[x] else -1, *[round(c, 5) for c in b.h[x]]] for x in b.order], lo=lo.tolist(), hi=hi.tolist(), groups=groups, mats=[color(m) for m in me.materials]),
         [('p', q), ('n', np.round(nm * 127).astype('i1')), ('s', si), ('w', w), ('i', idx.astype('<u2').ravel())]); print(n, os.path.getsize(f'{OUT}/{n}.bin') // 1024, 'Ko')
def clip(i):
    sp = importlib.util.spec_from_file_location('ex_' + i, f'{RACINE}/ex/{i}.py'); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); head = dict(id=i, fps=FPS, who={}); arrays = []
    for n, b in B.items():
        c = mod.clip(b); N = max(2, round(c.dur * FPS)); head.update(view=c.view, elev=c.elev); Q = np.zeros((N, len(b.order), 4)); P = np.zeros((N, 3)); pr = [props.make(p, j) for j, p in enumerate(c.props)]; M = [np.zeros((N, 16), '<f4') if u else None for _, u in pr]; lo, hi = np.full(3, 9.), np.full(3, -9.)
        for f in range(N):
            t = c.dur * f / N; R, p = anim.sample(b, c, t)
            for k, x in enumerate(b.order): q = ((R[b.par[x]].transposed() @ R[x]) if b.par[x] else R[x]).to_quaternion(); Q[f, k] = (q.x, q.y, q.z, q.w)
            P[f] = p['pelvis']
            if f % 3 == 0: v = b.skin(R, p); lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
            for (o, u), m in zip(pr, M):
                if u: u(b, t, c.dur); m[f] = np.array(o.matrix_world).T.ravel()
        for f in range(1, N): s = np.sign((Q[f] * Q[f - 1]).sum(1)); Q[f] *= np.where(s == 0, 1, s)[:, None]     # pas de saut de signe
        mv = [k for k in range(len(b.order)) if np.abs(Q[:, k] - Q[0, k]).max() > 2e-4]; q16 = np.round(Q * 32767).astype('<i2'); first = q16[0]
        d = np.diff(q16[:, mv], axis=0, prepend=np.zeros((1, len(mv), 4), '<i2')).astype('<i2').transpose(1, 2, 0)       # par os et par composante, en différences : se compresse bien
        P0 = np.round(P * 10000).astype('<i2'); head['who'][n] = dict(dur=round(c.dur, 3), frames=N, mv=mv, lo=np.round(lo, 3).tolist(), hi=np.round(hi, 3).tolist(), props=[])
        arrays += [(n + '.q0', first), (n + '.dq', d), (n + '.p', P0)]
        for j, ((o, u), m) in enumerate(zip(pr, M)):
            ix, mi = tris(o.data); v = np.array([x.co for x in o.data.vertices], '<f4'); mw = np.array(o.matrix_world); 
            if not u: v = (v @ mw[:3, :3].T + mw[:3, 3]).astype('<f4'); 
            head['who'][n]['props'].append(dict(kind=c.props[j].kind, dyn=bool(u), col=[color(x) for x in o.data.materials], groups=[[int(k), int((mi < k).sum() * 3), int((mi == k).sum() * 3)] for k in np.unique(mi)]))
            arrays += [(f'{n}.v{j}', v), (f'{n}.i{j}', ix.astype('<u2').ravel())] + ([(f'{n}.m{j}', m)] if u else []); bpy.data.objects.remove(o)
    pack(f'{OUT}/{i}.bin', head, arrays); print(i, round(os.path.getsize(f'{OUT}/{i}.bin') / 1024, 1), 'Ko', '/'.join(str(w['dur']) for w in head['who'].values()), 's')
for a in sys.argv[1:]:
    if a == 'modeles': [model(n) for n in B]
    else: clip(a)
