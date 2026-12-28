"""personnages.blend + clips exportés + panneau -> apercu_web/LUZZY-exercices-3D.blend, puis contrôle contre le moteur d'animation."""
import os; RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys, json, base64; sys.path.insert(0, RACINE + '/lib')
import bpy, numpy as np, anim, importlib.util
R = RACINE + '/'; import os as _o; _o.makedirs(R + 'apercu_web', exist_ok=True); bpy.ops.wm.open_mainfile(filepath=R + 'personnages.blend'); B = {n: anim.Body(n) for n in ('homme', 'femme')}
def texte(n, s): t = bpy.data.texts.new(n); t.write(s); t.use_fake_user = True; return t
E = json.load(open(R + 'exercises.json')); texte('exercices.json', json.dumps([[e['id'], e['name']] for e in E])); texte('os.json', json.dumps({n: b.order for n, b in B.items()}))
for e in E: s = base64.b64encode(open(f"{R}app3d/data/{e['id']}.bin", 'rb').read()).decode(); texte('clip_' + e['id'], '\n'.join(s[i:i + 4000] for i in range(0, len(s), 4000)))
code = open(R + 'lib/panneau.py').read(); texte('LUZZY_panneau.py', code)
ns = {'__name__': 'panneau'}; exec(compile(code, 'panneau', 'exec'), ns); sc = bpy.context.scene; pire = 0
for i in sys.argv[1:] or ('b05', 'b04', 'x10', 'n24'):
    ns['charger'](i); sp = importlib.util.spec_from_file_location('e', f'{R}ex/{i}.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    for n, b in B.items():
        c = m.clip(b); N = round(c.dur * 24)
        for f in (0, N // 3, N // 2, N - 2):
            sc.frame_set(f + 1); d = bpy.context.evaluated_depsgraph_get(); o = b.ob.evaluated_get(d); me = o.to_mesh(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; v[:, 0] -= b.rig.location.x
            r, p = anim.sample(b, c, c.dur * f / N); g = np.abs(v - b.skin(r, p)).max(); pire = max(pire, g); o.to_mesh_clear()
print('écart maximal Blender / moteur :', round(pire * 1000, 2), 'mm'); ns['charger']('b05')
bpy.ops.wm.save_as_mainfile(filepath=R + 'apercu_web/LUZZY-exercices-3D.blend', compress=True, copy=True)
bad = []
for e in E:
    try: ns['charger'](e['id'])
    except Exception as x: bad.append((e['id'], repr(x)))
print('chargés', len(E) - len(bad), 'échecs', bad)
