"""Usage : venv/bin/python apercu.py b05 [b06 ...] [--femme] [--n 8] [--t 1.2,1.5] [--vue 90] [--grand] [--sans-image]
Contrôle un ou plusieurs exercices et écrit sheets/<id>_<perso>.png (2 rangées : caméra de l'app, puis vue à +90°)."""
import os; RACINE = os.path.dirname(os.path.abspath(__file__))
import sys, os, fcntl, time, argparse, importlib.util, traceback
sys.path.insert(0, RACINE + '/lib')
ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='+'); ap.add_argument('--femme', action='store_true'); ap.add_argument('--n', type=int, default=8); ap.add_argument('--t'); ap.add_argument('--vue', type=float); ap.add_argument('--grand', action='store_true'); ap.add_argument('--sans-image', action='store_true')
a = ap.parse_args()
def slot():   # 2 calculs à la fois au plus, premier arrivé premier servi
    tour = open('/tmp/luzzy_file', 'w'); fcntl.flock(tour, fcntl.LOCK_EX)
    while True:
        for i in range(2):
            f = open(f'/tmp/luzzy_slot_{i}', 'w')
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); tour.close(); return f
            except OSError: f.close()
        time.sleep(.1)
_s = slot()
import bpy, anim, rapide, props, controle, numpy as np
from PIL import Image, ImageDraw
_o = os.dup(1); _n = os.open(os.devnull, os.O_WRONLY); os.dup2(_n, 1); bpy.ops.wm.open_mainfile(filepath=RACINE + '/personnages.blend'); os.dup2(_o, 1)
who = 'femme' if a.femme else 'homme'; other = 'homme' if a.femme else 'femme'
for o in (other, other + '_rig'): bpy.data.objects.remove(bpy.data.objects[o])
b = anim.Body(who); size = 400 if a.grand else 250;
TRI, COLOR = rapide.mesh(b.ob)
def load(i):
    sp = importlib.util.spec_from_file_location('ex_' + i, f'{RACINE}/ex/{i}.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.clip(b)
for i in a.ids:
    try: c = load(i)
    except Exception: print(f'== {i} : le fichier ne se charge pas'); traceback.print_exc(limit=-3); continue
    try: rep = controle.check(b, c)
    except Exception: print(f'== {i} : le calcul échoue'); traceback.print_exc(limit=-4); continue
    print(f'== {i} ({who}) {c.dur:.1f} s : ' + ('AUCUN PROBLÈME' if not rep else '')); print('\n'.join(rep))
    if a.sans_image: continue
    ts = [float(x) for x in a.t.split(',')] if a.t else [c.dur * k / a.n for k in range(a.n)]
    if not a.t and c.keys and len(c.keys) > 2:                       # images clés d'abord, milieux ensuite
        kt = sorted({round(k.t, 3) for k in c.keys[:-1]}); mids = [(x + y) / 2 for x, y in zip(kt, kt[1:] + [c.dur])]; ts = sorted(kt + mids) if len(kt) * 2 <= a.n + 2 else (kt if len(kt) >= a.n - 2 else ts); ts = [ts[round(j * (len(ts) - 1) / (min(len(ts), a.n) - 1))] for j in range(min(len(ts), a.n))]
    P = [props.make(p, j) for j, p in enumerate(c.props)]
    pts = []; poses = []
    for t in ts:
        R, p = anim.sample(b, c, t); v = b.skin(R, p); poses.append(v); pts += [v.min(0), v.max(0)]
    lo, hi = [min(q[k] for q in pts) for k in range(3)], [max(q[k] for q in pts) for k in range(3)]; cen = [(x + y) / 2 for x, y in zip(lo, hi)]; ext = max(hi[2] - lo[2], ((hi[0] - lo[0]) ** 2 + (hi[1] - lo[1]) ** 2) ** .5 * .92, .9); view = c.view if a.vue is None else a.vue
    sheet = Image.new('RGB', (size * len(ts), size * 2)); d = ImageDraw.Draw(sheet)
    for x, t in enumerate(ts):
        R, p = anim.sample(b, c, t); 
        for o, u in P:
            if u: u(b, t, c.dur)
        ms = [(poses[x], TRI, COLOR)]
        for o, _ in P:
            tr, co = rapide.mesh(o); w = np.array(o.matrix_world if not _ else o.matrix_basis); vo = np.array([q.co for q in o.data.vertices]); ms.append(((vo @ w[:3, :3].T + w[:3, 3]).astype('f4'), tr, co))
        for r, az in enumerate((view, view + 90)): sheet.paste(rapide.render(size, ms, cen, ext * 1.62, az, c.elev), (x * size, r * size))
        d.text((x * size + 6, 4), f'{t:.2f} s', fill=(0, 0, 0))
    d.text((6, size - 14), f'vue app ({view:.0f} deg)', fill=(0, 0, 0)); d.text((6, 2 * size - 14), 'vue +90 deg', fill=(0, 0, 0))
    for o, _ in P: bpy.data.objects.remove(o)
    os.makedirs(RACINE + '/sheets', exist_ok=True); out = f'{RACINE}/sheets/{i}_{who}.png'; sheet.save(out); print('  planche :', out)
