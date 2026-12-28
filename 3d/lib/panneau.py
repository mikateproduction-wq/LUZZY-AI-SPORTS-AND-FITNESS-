# LUZZY AI : panneau de chargement des 150 animations (Vue 3D > touche N > onglet LUZZY). Alt+P pour l'activer après ouverture du fichier.
import bpy, json, zlib, base64, struct, numpy as np
from mathutils import Matrix, Quaternion, Vector
QUI, ECART = ('homme', 'femme'), .75
def lire(i):
    raw = zlib.decompress(base64.b64decode(bpy.data.texts[f'clip_{i}'].as_string()), -15); n = struct.unpack('<I', raw[:4])[0]; h = json.loads(raw[4:4 + n]); b = raw[4 + n:]
    return h, {k: np.frombuffer(b, '<' + t, s, o) for k, t, o, s in h['t']}
def courbes(ob, nom):
    a = bpy.data.actions.new(nom); s = a.slots.new('OBJECT', ob.name); c = a.layers.new('Mouvement').strips.new(type='KEYFRAME').channelbag(s, ensure=True); ad = ob.animation_data_create(); ad.action = a; ad.action_slot = s; return c
def cles(c, path, k, y):
    y = np.asarray(y, 'f4')
    if np.ptp(y) < 1e-5: y = y[:1]
    f = c.fcurves.new(path, index=k); f.keyframe_points.add(len(y)); co = np.empty(len(y) * 2, 'f4'); co[::2] = np.arange(len(y)) + 1; co[1::2] = y; f.keyframe_points.foreach_set('co', co); f.keyframe_points.foreach_set('interpolation', np.ones(len(y), 'i4')); f.update()
def matiere(nom, c):
    m = bpy.data.materials.new(nom); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c[0], 1); p.inputs['Roughness'].default_value = c[1]; m.diffuse_color = (*c[0], 1); return m
def charger(i):
    sc = bpy.context.scene; h, T = lire(i); col = bpy.data.collections.get('Accessoires') or bpy.data.collections.new('Accessoires')
    if col.name not in sc.collection.children: sc.collection.children.link(col)
    for o in list(col.objects): me, a = o.data, o.animation_data and o.animation_data.action; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); a and bpy.data.actions.remove(a)
    for m in [m for m in bpy.data.materials if m.name.startswith('acc_') and not m.users]: bpy.data.materials.remove(m)
    fin = 1
    for j, n in enumerate(QUI):
        rig = bpy.data.objects[n + '_rig']; w = h['who'][n]; N = w['frames']; ordre = json.loads(bpy.data.texts['os.json'].as_string())[n]; fin = max(fin, N); rig.location.x = (j * 2 - 1) * ECART
        vieux = rig.animation_data and rig.animation_data.action
        if vieux: rig.animation_data.action = None; bpy.data.actions.remove(vieux)
        c = courbes(rig, f'{i}_{n}'); q0 = T[n + '.q0'].reshape(-1, 4).astype('f8') / 32767; mv = w['mv']; dq = np.cumsum(T[n + '.dq'].reshape(len(mv), 4, N).astype('i4'), 2); dq = ((dq + 32768) % 65536 - 32768) / 32767
        for k, x in enumerate(ordre):
            b = rig.data.bones[x]; r = np.array(b.matrix_local.to_3x3()); q = dq[mv.index(k)].T if k in mv else q0[k:k + 1]; q = q / np.linalg.norm(q, axis=1, keepdims=True)
            v = q[:, :3] @ r; rig.pose.bones[x].rotation_mode = 'QUATERNION'                    # rotation du corps ramenée dans le repère de l'os
            for e, y in enumerate((q[:, 3], v[:, 0], v[:, 1], v[:, 2])): cles(c, f'pose.bones["{x}"].rotation_quaternion', e, y)
            if x == 'pelvis':
                p = (T[n + '.p'].reshape(-1, 3) / 10000. - np.array(b.head_local)) @ r
                for e in range(3): cles(c, 'pose.bones["pelvis"].location', e, p[:, e])
        for k, pr in enumerate(w['props']):
            me = bpy.data.meshes.new(f'{pr["kind"]}_{n}'); v = T[f'{n}.v{k}'].reshape(-1, 3); f = T[f'{n}.i{k}'].reshape(-1, 3); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new(me.name, me); col.objects.link(o)
            for m in pr['col']: me.materials.append(matiere('acc_' + pr['kind'], m))
            mi = np.zeros(len(f), 'i4')
            for g, s, z in pr['groups']: mi[s // 3:(s + z) // 3] = g
            me.polygons.foreach_set('material_index', mi); me.update(); dx = (j * 2 - 1) * ECART; o.location.x = dx
            if pr['dyn']:
                M = T[f'{n}.m{k}'].reshape(-1, 4, 4); o.rotation_mode = 'QUATERNION'; c2 = courbes(o, f'{i}_{me.name}'); L = [Matrix(m.T.tolist()).decompose() for m in M]
                for z in range(1, len(L)):
                    if L[z][1].dot(L[z - 1][1]) < 0: L[z][1].negate()
                for e in range(3): cles(c2, 'location', e, [l[0][e] + (dx if e == 0 else 0) for l in L]); cles(c2, 'scale', e, [l[2][e] for l in L])
                for e in range(4): cles(c2, 'rotation_quaternion', e, [l[1][e] for l in L])
    sc.render.fps = h['fps']; sc.frame_start = 1; sc.frame_end = fin; sc.frame_set(1); sc['luzzy_exercice'] = i
LISTE = [tuple(x) for x in json.loads(bpy.data.texts['exercices.json'].as_string())]; ENUM = [(i, f'{i}  {n}', '') for i, n in LISTE]
class LUZZY_OT_pas(bpy.types.Operator):
    bl_idname = 'luzzy.pas'; bl_label = 'Changer d\'exercice'; sens: bpy.props.IntProperty(default=1)
    def execute(s, c): ids = [x[0] for x in LISTE]; c.scene.luzzy_choix = ids[(ids.index(c.scene.luzzy_choix) + s.sens) % len(ids)]; return {'FINISHED'}
class LUZZY_PT_panneau(bpy.types.Panel):
    bl_label = 'LUZZY AI : exercices'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'LUZZY'
    def draw(s, c): l = s.layout; l.prop(c.scene, 'luzzy_choix', text=''); r = l.row(align=True); r.operator('luzzy.pas', text='Précédent').sens = -1; r.operator('luzzy.pas', text='Suivant').sens = 1; l.operator('screen.animation_play', text='Lecture / pause')
def register():
    for k in (LUZZY_OT_pas, LUZZY_PT_panneau):
        try: bpy.utils.unregister_class(getattr(bpy.types, k.__name__))
        except (AttributeError, RuntimeError): pass
        bpy.utils.register_class(k)
    bpy.types.Scene.luzzy_choix = bpy.props.EnumProperty(name='Exercice', items=ENUM, update=lambda s, c: charger(s.luzzy_choix))
if __name__ == '__main__': register(); bpy.context.scene.luzzy_choix = bpy.context.scene.get('luzzy_exercice', LISTE[0][0])
