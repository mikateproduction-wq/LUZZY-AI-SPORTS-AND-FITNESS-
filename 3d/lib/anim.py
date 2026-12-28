"""Moteur d'animation LUZZY. Une pose décrit l'intention (pied posé, main au sol, angle du genou) ;
le moteur calcule le squelette de l'homme ou de la femme, avec appuis verrouillés.

Repères : tous les triplets sont (dehors, avant, haut) en mètres. « dehors » = côté du membre (gauche pour l,
droite pour r). Dans le repère 'monde' aussi, « dehors » est le côté du membre.
Le personnage regarde vers l'avant, le sol est à 0. Tous les angles sont en degrés."""
import bpy, copy, math
import numpy as np
import rapide
from mathutils import Matrix, Vector, Quaternion

V = Vector
rad = math.radians
def _v(t): return V((t[0], -t[1], t[2]))                 # (gauche, avant, haut) -> Blender
def _sv(t, s): return V((t[0] * (1 if s == 'l' else -1), -t[1], t[2]))   # (dehors, avant, haut)
def Rx(a): return Matrix.Rotation(rad(a), 3, 'X')
def Ry(a): return Matrix.Rotation(rad(a), 3, 'Y')
def Rz(a): return Matrix.Rotation(rad(a), 3, 'Z')
def lerp(a, b, t): return a + (b - a) * t
def _frame(d, n):
    d = d.normalized(); n = (n - d * n.dot(d)).normalized(); return Matrix((d, n, d.cross(n))).transposed()
def _map(d0, n0, d, n): return _frame(d, n) @ _frame(d0, n0).transposed()
def _slerp(A, B, t): return A.to_quaternion().slerp(B.to_quaternion(), t).to_matrix()

# ---------------------------------------------------------------- descriptions de membres
class Plant:
    """Pied posé à plat. x = écart au centre (dehors +), y = avant, sous la CHEVILLE. yaw = pointe vers l'extérieur.
    heel = angle de levée du talon (la plante reste au sol). z = hauteur du support (marche, banc). knee = pôle du genou."""
    def __init__(s, x=.12, y=0, z=0, yaw=8, heel=0, knee=None): s.x, s.y, s.z, s.yaw, s.heel, s.knee = x, y, z, yaw, heel, knee
class Toes:
    """Appui sur les orteils (planche, pompe) : x, y = position de l'avant du pied au sol ; heel = 60 à 90."""
    def __init__(s, x=.10, y=0, z=0, yaw=0, heel=75, knee=None): s.x, s.y, s.z, s.yaw, s.heel, s.knee = x, y, z, yaw, heel, knee
class Kneel:
    """Genou posé au sol. x, y = position du genou ; shin = direction du tibia (0 = droit derrière, + vers l'extérieur).
    toes = 'plat' (dessus du pied au sol) ou 'crochet' (orteils au sol). z = hauteur du support."""
    def __init__(s, x=.12, y=0, z=0, shin=0, toes='plat'): s.x, s.y, s.z, s.shin, s.toes = x, y, z, shin, toes
class Leg:
    """Jambe libre en angles, par rapport au bassin : flex = cuisse vers l'avant, abd = vers l'extérieur, rot = rotation
    externe, knee = flexion du genou, foot = pointe de pied (0 = pied à 90°, 40 = pointe tendue)."""
    def __init__(s, flex=0, abd=4, rot=5, knee=5, foot=10): s.flex, s.abd, s.rot, s.knee, s.foot = flex, abd, rot, knee, foot
class Ankle:
    """Cheville placée à un point. frame = 'monde','hanches','poitrine'... pole = direction du genou dans ce repère. foot = pointe."""
    def __init__(s, pos, frame='monde', pole=(0, 1, .2), foot=10): s.pos, s.frame, s.pole, s.foot = pos, frame, pole, foot
class Arm:
    """Bras libre en angles, par rapport à la poitrine : flex = devant (90 = horizontal, 180 = en l'air), abd = sur le côté,
    turn = rotation externe, elbow = flexion du coude, pron = rotation de l'avant-bras (+ = paume vers l'arrière/le bas),
    wrist = flexion du poignet, curl = doigts (0 ouverts, 1 poing)."""
    def __init__(s, flex=0, abd=8, turn=0, elbow=12, pron=0, wrist=0, curl=.15): s.flex, s.abd, s.turn, s.elbow, s.pron, s.wrist, s.curl = flex, abd, turn, elbow, pron, wrist, curl
class Palm:
    """Main posée à plat (sol, mur, banc). x, y, z = point sous le POIGNET (x = dehors). dir = direction des doigts,
    normal = sens vers lequel la paume appuie, dans le repère monde (dehors, avant, haut). elbow = pôle du coude (repère poitrine)."""
    def __init__(s, x=.2, y=0, z=0, dir=(0, 1, 0), normal=(0, 0, -1), elbow=None, curl=0): s.x, s.y, s.z, s.dir, s.normal, s.elbow, s.curl = x, y, z, dir, normal, elbow, curl
class Forearm:
    """Avant-bras posé au sol. x, y = position du COUDE ; dir = direction de l'avant-bras (dehors, avant)."""
    def __init__(s, x=.2, y=0, z=0, dir=(0, 1), curl=.8): s.x, s.y, s.z, s.dir, s.curl = x, y, z, dir, curl
class Hand:
    """Main placée à un point du corps ou du monde. pos = position du CENTRE DE LA PAUME dans frame
    ('monde','tete','poitrine','hanches','cuisse','tibia','pied', suffixe _l/_r, '~' = même côté, '^' = côté opposé, 'main^').
    dir / normal = doigts et paume dans ce même repère (None = poignet naturel, pos vise alors le poignet). elbow = pôle du coude, repère poitrine."""
    def __init__(s, pos, frame='monde', dir=None, normal=None, elbow=None, curl=.15, pron=0): s.pos, s.frame, s.dir, s.normal, s.elbow, s.curl, s.pron = pos, frame, dir, normal, elbow, curl, pron

class Pose:
    """hips = centre des hanches (gauche, avant, haut). pitch = buste vers l'avant (+), 90 = à plat ventre, -90 = sur le dos.
    roll = penché à gauche (+). yaw = tourné à gauche (+). spine / neck = (flexion avant, inclinaison gauche, rotation gauche).
    rest = parties du corps qui reposent au sol : la hauteur du bassin est alors calculée ('dos','fesses','ventre','cuisses','cote','tete','mollets').
    lift = hauteur ajoutée. z du support : base."""
    def __init__(s, hips=(0, 0, .9), pitch=0, roll=0, yaw=0, spine=(0, 0, 0), neck=(0, 0, 0), l=None, r=None, al=None, ar=None,
                 rest=None, lift=0, base=0, shrug=0):
        s.hips, s.pitch, s.roll, s.yaw, s.spine, s.neck = hips, pitch, roll, yaw, spine, neck
        s.l, s.r, s.al, s.ar = l or Plant(), r or Plant(), al or Arm(), ar or Arm(); s.rest, s.lift, s.base, s.shrug = rest, lift, base, shrug
    def but(s, **k):
        """Copie de la pose avec quelques champs changés : pose.but(pitch=20, l=Leg(flex=90))."""
        p = copy.deepcopy(s)
        for a, b in k.items():
            if not hasattr(p, a): raise AttributeError(f'champ inconnu : {a}')
            setattr(p, a, b)
        return p
    def mirror(s):
        """Même pose, côtés gauche et droit échangés."""
        p = copy.deepcopy(s); p.l, p.r, p.al, p.ar = p.r, p.l, p.ar, p.al
        p.hips = (-p.hips[0], p.hips[1], p.hips[2]); p.roll, p.yaw = -p.roll, -p.yaw
        p.spine = (p.spine[0], -p.spine[1], -p.spine[2]); p.neck = (p.neck[0], -p.neck[1], -p.neck[2])
        for a in (p.al, p.ar, p.l, p.r):
            f = getattr(a, 'frame', None)
            if f and f[-2:] in ('_l', '_r'): a.frame = f[:-1] + ('r' if f[-1] == 'l' else 'l')
            if f == 'monde': pass
        return p

class K:
    """Image clé : t en secondes, pose, ease = façon d'ARRIVER ici depuis la clé précédente
    ('doux' = départ et arrivée freinés, 'lin', 'in' = accélère, 'out' = freine, 'saut' = trajectoire balistique du bassin)."""
    def __init__(s, t, pose, ease='doux', arc=None): s.t, s.pose, s.ease, s.arc = t, pose, ease, arc
class Prop:
    """Accessoire. kind : 'mur','chaise','banc','marche','tapis','corde','elastique','serviette','barre','cadre'.
    at = (gauche, avant, haut) du centre au sol ; size = (largeur, profondeur, hauteur) ; yaw. Voir GUIDE.md."""
    def __init__(s, kind, at=(0, 0, 0), size=None, yaw=0, **k): s.kind, s.at, s.size, s.yaw, s.k = kind, at, size, yaw, k
class Clip:
    """keys = images clés (la dernière doit redonner la première : boucle). fn = pose en fonction de la phase 0..1 (marche, course).
    view = angle de caméra (0 face, 90 = son côté gauche, 45 = trois quarts). breathe = respiration visible (poses tenues)."""
    def __init__(s, keys=None, fn=None, dur=None, props=(), view=40, breathe=0, elev=10, note=''):
        s.keys, s.fn, s.props, s.view, s.breathe, s.elev, s.note = keys, fn, list(props), view, breathe, elev, note
        s.dur = dur if dur else keys[-1].t

def _ease(e, u):
    if e in ('doux', 'saut'): return u * u * u * (u * (u * 6 - 15) + 10) if e == 'doux' else u
    if e == 'in': return u * u
    if e == 'out': return 1 - (1 - u) ** 2
    if e == 'lin': return u
    raise ValueError(f'ease inconnu : {e}')

PARTS = {'dos': ('spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'), 'fesses': ('pelvis', 'thigh_tw_l', 'thigh_tw_r'), 'ventre': ('spine_01', 'spine_02', 'spine_03', 'pelvis'),
         'cuisses': ('thigh_l', 'thigh_r', 'thigh_tw_l', 'thigh_tw_r'), 'tete': ('head',), 'mollets': ('calf_l', 'calf_r'),
         'cote': ('pelvis', 'thigh_tw_l', 'thigh_tw_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'spine_01'), 'genoux': ('calf_l', 'calf_r', 'thigh_l', 'thigh_r')}
FINGERS = ('index', 'middle', 'ring', 'pinky')

class Body:
    """Mesures et résolution du squelette d'un personnage."""
    def __init__(b, name):
        b.name = name; b.ob = bpy.data.objects[name]; b.rig = bpy.data.objects[f'{name}_rig']
        bs = b.rig.data.bones; b.h = {x.name: x.head_local.copy() for x in bs}; b.t = {x.name: x.tail_local.copy() for x in bs}
        b.rest = {x.name: x.matrix_local.to_3x3() for x in bs}; b.par = {x.name: x.parent.name if x.parent else None for x in bs}
        b.order = [x.name for x in bs]; order = []
        while len(order) < len(b.order): order += [n for n in b.order if n not in order and (b.par[n] is None or b.par[n] in order)]
        b.order = order; h = b.h
        b.hip0 = (h['thigh_l'] + h['thigh_r']) / 2; b.hipw = abs(h['thigh_l'].x)
        b.L1 = (h['calf_l'] - h['thigh_l']).length; b.L2 = (h['foot_l'] - h['calf_l']).length; b.leg = b.L1 + b.L2
        b.ankle = h['foot_l'].z; ft = h['ball_l'] - h['foot_l']; b.foot = math.hypot(ft.x, ft.y); b.ballz = h['ball_l'].z
        b.toe = (V((b.t['ball_l'].x, b.t['ball_l'].y, 0)) - V((h['ball_l'].x, h['ball_l'].y, 0))).length
        b.A1 = (h['lowerarm_l'] - h['upperarm_l']).length; b.A2 = (h['hand_l'] - h['lowerarm_l']).length; b.arm = b.A1 + b.A2
        b.palm = (h['middle_01_l'] - h['hand_l']).length * .62; b.wristz = .034; b.elbowz = .046
        b.shw = abs(h['upperarm_l'].x); b.shh = h['upperarm_l'].z - b.hip0.z; b.shy = -(h['upperarm_l'].y - b.hip0.y)
        b.kneez = .062 if name == 'homme' else .056; b.thighr = .105 if name == 'homme' else .082   # rayon de la cuisse à mi-longueur
        b.H = b.h['head'].z + .22; b.u = b.H / 1.75
        b.stand = b.ankle + b.leg                                     # hauteur des hanches, jambes tendues
        b.yaw0 = {s: math.degrees(math.atan2((h[f'ball_{s}'].x - h[f'foot_{s}'].x) * (1 if s == 'l' else -1), -(h[f'ball_{s}'].y - h[f'foot_{s}'].y))) for s in 'lr'}
        me = b.ob.data; n = len(me.vertices); b.v = np.empty(n * 3); me.vertices.foreach_get('co', b.v); b.v = b.v.reshape(-1, 3)
        gn = [g.name for g in b.ob.vertex_groups]; b.gi = {g: i for i, g in enumerate(gn)}; W = np.zeros((n, len(gn)))
        for v in me.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        b.gn = gn; b.gb = [x for x in gn]; b.W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); b.domb = b.W.argmax(1); o4 = np.argsort(-b.W, 1)[:, :4]; b.s4 = o4.astype('u1').copy(); b.w4 = np.take_along_axis(b.W, o4, 1).astype('f4').copy(); b.v4 = b.v.astype('f4').copy(); b.hn = np.array([b.h[x] for x in gn])
        b.n0e = {s: (h[f'lowerarm_{s}'] - h[f'upperarm_{s}']).cross(h[f'hand_{s}'] - h[f'lowerarm_{s}']).normalized() for s in 'lr'}
        b.m0 = {}
        for s in 'lr':
            f = (h[f'middle_01_{s}'] - h[f'hand_{s}']).normalized(); m = f.cross(h[f'index_01_{s}'] - h[f'pinky_01_{s}']).normalized()
            b.m0[s] = m if m.z < 0 else -m
        b.foot0 = {s: V((h[f'ball_{s}'].x - h[f'foot_{s}'].x, h[f'ball_{s}'].y - h[f'foot_{s}'].y, 0)).normalized() for s in 'lr'}

    # --- mesures utiles pour écrire une pose
    def hip_h(b, knee=0, heel=0):
        """Hauteur des hanches, jambes verticales, pour une flexion de genou donnée et un talon levé de heel degrés."""
        k = rad(knee); d = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(k)); return b.ankle + d + b.foot * math.sin(rad(heel)) * .95

    # --- résolution
    def solve(b, P, want=None):
        """Calcule la rotation (écart au repos) et la position de chaque os. P : liste de (pose, poids), 1 ou 2 poses."""
        (A, _), (B, t) = (P[0], P[1]) if len(P) == 2 else (P[0], (P[0][0], 0))
        f = lambda n: lerp(getattr(A, n), getattr(B, n), t); f3 = lambda n: [lerp(x, y, t) for x, y in zip(getattr(A, n), getattr(B, n))]
        pel = _slerp(Rz(A.yaw) @ Rx(A.pitch) @ Ry(A.roll), Rz(B.yaw) @ Rx(B.pitch) @ Ry(B.roll), t) if max(abs(A.yaw - B.yaw), abs(A.roll - B.roll)) > 1e-6 and abs(A.pitch - B.pitch) > 40 \
            else Rz(f('yaw')) @ Rx(f('pitch')) @ Ry(f('roll'))
        hips = _v(f3('hips')); sp, nk = f3('spine'), f3('neck'); base, lift = f('base'), f('lift')
        shrug = f('shrug')
        def run(hips): return b._chain(A, B, t, pel, hips, sp, nk, shrug)
        if A.rest or B.rest:
            def ground(parts, hips):
                idx = np.isin(b.domb, [b.gi[g] for p in parts for g in PARTS[p]])
                for _ in range(3):
                    R, p = run(hips); z = b.skin(R, p, idx)[:, 2].min(); hips = hips + V((0, 0, base + lift - z))
                    if abs(base + lift - z) < 5e-4: break
                return hips.z
            za = ground(A.rest, hips) if A.rest else A.hips[2]
            zb = (za if A.rest == B.rest else ground(B.rest, hips)) if B.rest else B.hips[2]
            hips.z = lerp(za, zb, t)
        kn = [(x, y, s) for x, y, s in ((A.l, B.l, 'l'), (A.r, B.r, 'r')) if isinstance(x, Kneel) and isinstance(y, Kneel)]
        for _ in range(4 if kn else 0):       # genou au sol : la hanche reste à une longueur de cuisse du genou
            off = V((0, 0, 0))
            for x, y, s in kn:
                k = _sv((lerp(x.x, y.x, t), lerp(x.y, y.y, t), lerp(x.z, y.z, t) + b.kneez), s); hj = hips + pel @ (b.h[f'thigh_{s}'] - b.hip0); d = hj - k
                off += d.normalized() * (b.L1 - d.length)
            hips = hips + off / len(kn)
        return run(hips)

    def _chain(b, A, B, t, pel, hips, sp, nk, shrug):
        h = b.h; R, p = {}, {}
        R['Root'] = Matrix.Identity(3); p['Root'] = h['Root'].copy()
        R['pelvis'] = pel; p['pelvis'] = hips + pel @ (h['pelvis'] - b.hip0)
        def child(n, q): par = b.par[n]; p[n] = p[par] + R[par] @ (h[n] - h[par]); R[n] = q
        step = Rz(sp[2] / 3) @ Rx(sp[0] / 3) @ Ry(sp[1] / 3); q = pel
        for n in ('spine_01', 'spine_02', 'spine_03'): q = q @ step; child(n, q)
        for n, w in (('neck_01', .45), ('head', .55)): q = q @ Rz(nk[2] * w) @ Rx(nk[0] * w) @ Ry(nk[1] * w); child(n, q)
        ch = R['spine_03']; b.err = {}
        # repères du corps
        F = {'monde': (Matrix.Identity(3), V((0, 0, 0))), 'hanches': (pel, hips), 'tete': (R['head'], p['head'])}
        sh = {s: p['spine_03'] + ch @ (h[f'upperarm_{s}'] - h['spine_03']) for s in 'lr'}; F['poitrine'] = (ch, (sh['l'] + sh['r']) / 2)
        for s in 'lr': b._leg(A, B, t, s, pel, hips, R, p, F)
        b.F = F
        first = 'r' if any('main' in str(getattr(x.al, 'frame', '')) for x in (A, B)) else 'l'
        for s in (first, 'r' if first == 'l' else 'l'): b._arm(A, B, t, s, ch, R, p, F, shrug)
        return R, p

    def _at(b, F, frame, s):
        o = 'r' if s == 'l' else 'l'; k = {'cuisse': 'cuisse_' + s, 'tibia': 'tibia_' + s, 'pied': 'pied_' + s}.get(frame, frame)
        if k.endswith('~'): k = k[:-1].rstrip('_') + '_' + s
        if k.endswith('^'): k = k[:-1].rstrip('_') + '_' + o
        if k not in F: raise KeyError(f'repère inconnu : {frame}')
        side = k[-1] if k[-2:] in ('_l', '_r') else s
        return F[k][0], F[k][1], side

    def _ik(b, a, c, l1, l2, pole):
        d = c - a; L = d.length; m = l1 + l2 - 1e-5; miss = max(0, L - m, abs(l1 - l2) + 1e-4 - L); L2 = min(max(L, abs(l1 - l2) + 1e-4), m)
        x = d.normalized(); pole = pole - x * pole.dot(x)
        if pole.length < 1e-4: pole = x.orthogonal()
        pole.normalize(); k = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); mid = a + x * k + pole * math.sqrt(max(0, l1 * l1 - k * k)); return mid, a + x * L2, pole.cross(x), miss

    # jambes -------------------------------------------------------------
    def _leg_goal(b, X, s, pel, hj, F, R):
        sg = 1 if s == 'l' else -1
        if isinstance(X, Leg):
            q = pel @ Rx(-X.flex) @ Ry(-sg * X.abd) @ Rz(sg * X.rot); n = q @ V((1, 0, 0)); d1 = q @ V((0, 0, -1)); q2 = q @ Rx(X.knee); d2 = q2 @ V((0, 0, -1))
            k = hj + d1 * b.L1; a = k + d2 * b.L2; ft = q2 @ Rx(X.foot) @ Rz(-sg * b.yaw0[s]); return dict(k=k, a=a, n=n, foot=ft, toe=ft @ Rx(X.foot * .25), fk=(X.flex, X.abd, X.rot, X.knee, X.foot))
        if isinstance(X, (Plant, Toes)):
            yw = Rz(sg * X.yaw); ft = yw @ Rx(X.heel) @ Rz(-sg * b.yaw0[s]); flat = yw @ Rz(-sg * b.yaw0[s]); ref = _sv((X.x, X.y, X.z), s)
            ball = ref + (yw @ V((0, -b.foot, 0)) if isinstance(X, Plant) else V((0, 0, 0))) + V((0, 0, b.ballz))
            a = ball - ft @ (b.h[f'ball_{s}'] - b.h[f'foot_{s}'])
            pole = _sv(X.knee, s) if X.knee else (yw @ V((0, -1, 0)) if X.heel < 50 else F['hanches'][0] @ V((0, -1, -.0)))
            return dict(a=a, pole=pole, foot=ft, toe=flat)
        if isinstance(X, Kneel):
            k = _sv((X.x, X.y, X.z + b.kneez), s); yb = Rz(-sg * X.shin); back = yb @ V((0, 1, 0))
            ft = yb @ Rx(168 if X.toes == 'plat' else 66) @ Rz(-sg * b.yaw0[s])
            az = X.z + (.050 if X.toes == 'plat' else b.ballz - (ft @ (b.h[f'ball_{s}'] - b.h[f'foot_{s}'])).z)
            a = k + back * math.sqrt(max(0, b.L2 ** 2 - (k.z - az) ** 2)); a.z = az
            return dict(a=a, kfix=k, pole=V((0, 0, -1)) + yb @ V((0, -1, 0)), foot=ft, toe=ft if X.toes == 'plat' else yb @ Rz(-sg * b.yaw0[s]))
        if isinstance(X, Ankle):
            Q, o, side = b._at(F, X.frame, s); return dict(a=o + Q @ _sv(X.pos, side), pole=Q @ _sv(X.pole, side), footp=X.foot)
        raise TypeError(f'jambe : {type(X).__name__}')

    def _leg(b, A, B, t, s, pel, hips, R, p, F):
        h = b.h; th, ca, fo, ba = (f'{n}_{s}' for n in ('thigh', 'calf', 'foot', 'ball')); hj = hips + pel @ (h[th] - b.hip0); sg = 1 if s == 'l' else -1
        X, Y = getattr(A, s), getattr(B, s)
        if isinstance(X, Leg) and isinstance(Y, Leg): g = b._leg_goal(Leg(*[lerp(x, y, t) for x, y in zip((X.flex, X.abd, X.rot, X.knee, X.foot), (Y.flex, Y.abd, Y.rot, Y.knee, Y.foot))]), s, pel, hj, F, R)
        elif type(X) is type(Y) and isinstance(X, (Plant, Toes)):
            Z = copy.copy(X); mv = math.dist((X.x, X.y, X.z), (Y.x, Y.y, Y.z))
            for n in ('x', 'y', 'z', 'yaw', 'heel'): setattr(Z, n, lerp(getattr(X, n), getattr(Y, n), t))
            if X.knee and Y.knee: Z.knee = tuple(lerp(i, j, t) for i, j in zip(X.knee, Y.knee))
            if mv > .02 and not getattr(b, 'slide', False): Z.z += min(.14, .35 * mv) * math.sin(math.pi * t) if abs(X.z - Y.z) < .02 else .06 * math.sin(math.pi * t)
            g = b._leg_goal(Z, s, pel, hj, F, R)
        elif type(X) is type(Y) and isinstance(X, Kneel) and X.toes == Y.toes:
            g = b._leg_goal(Kneel(lerp(X.x, Y.x, t), lerp(X.y, Y.y, t), lerp(X.z, Y.z, t), lerp(X.shin, Y.shin, t), X.toes), s, pel, hj, F, R)
        else:
            a, c = b._leg_goal(X, s, pel, hj, F, R), b._leg_goal(Y, s, pel, hj, F, R)
            def full(g):
                if 'n' not in g:
                    mid, end, n, _ = b._ik(hj, g['a'], b.L1, b.L2, g['pole']); g['n'] = n; g['k'] = mid
                g['pole'] = (g['k'] - (hj + g['a']) / 2); g['pole'] = g['pole'].normalized() if g['pole'].length > .02 else V((0, 0, 0)) - g['n'].cross((g['a'] - hj).normalized())
                if 'foot' not in g: g['foot'], g['toe'] = b._foot_from(g['k'], g['a'], g['n'], g['footp'], s)
                return g
            a, c = full(a), full(c); lift = .05 * math.sin(math.pi * t) if isinstance(X, (Plant, Toes, Kneel)) and isinstance(Y, (Plant, Toes, Kneel)) else 0
            g = dict(a=a['a'].lerp(c['a'], t) + V((0, 0, lift)), pole=a['pole'].lerp(c['pole'], t), foot=_slerp(a['foot'], c['foot'], t), toe=_slerp(a['toe'], c['toe'], t))
        if 'k' in g and 'fk' in g: k, a, n, miss = g['k'], g['a'], g['n'], 0
        elif 'kfix' in g:
            k = g['kfix']; miss = abs((k - hj).length - b.L1); k = hj + (k - hj).normalized() * b.L1; a = k + (g['a'] - k).normalized() * b.L2; n = (k - hj).cross(a - k); n = n.normalized() if n.length > 1e-4 else V((1, 0, 0))
        else: k, a, n, miss = b._ik(hj, g['a'], b.L1, b.L2, g['pole'])
        if 'foot' not in g: g['foot'], g['toe'] = b._foot_from(k, a, n, g['footp'], s)
        b.err[f'jambe_{s}'] = miss; n0 = V((1, 0, 0)); d01, d02 = h[ca] - h[th], h[fo] - h[ca]; d1, d2 = k - hj, a - k
        p[th], R[th] = hj, _map(d01, n0, d1, n); p[ca], R[ca] = k, _map(d02, n0, d2, n); p[fo], R[fo] = a, g['foot']; p[ba], R[ba] = a + g['foot'] @ (h[ba] - h[fo]), g['toe']
        tw = f'thigh_tw_{s}'; p[tw] = hj; d1l = pel.transposed() @ d1; R[tw] = _slerp(pel @ d01.rotation_difference(d1l).to_matrix(), R[th], .35)
        F[f'cuisse_{s}'] = (_frame_leg(d1, n), hj); F[f'tibia_{s}'] = (_frame_leg(d2, n), k); F[f'pied_{s}'] = (g['foot'] @ Rz(sg * b.yaw0[s]), a)

    def _foot_from(b, k, a, n, foot, s):
        sg = 1 if s == 'l' else -1; up = (k - a).normalized(); x = (n - up * n.dot(up)).normalized(); Q = Matrix((x, up.cross(x), up)).transposed(); ft = Q @ Rx(foot) @ Rz(-sg * b.yaw0[s]); return ft, ft @ Rx(foot * .25)

    # bras ---------------------------------------------------------------
    def _arm(b, A, B, t, s, ch, R, p, F, shrug):
        h = b.h; cl, ua, la, ha = (f'{n}_{s}' for n in ('clavicle', 'upperarm', 'lowerarm', 'hand')); sg = 1 if s == 'l' else -1; X, Y = getattr(A, 'a' + s), getattr(B, 'a' + s)
        s0 = p['spine_03'] + ch @ (h[ua] - h['spine_03'])
        def clav(dirw):
            d = ch.transposed() @ dirw.normalized(); up = math.degrees(math.asin(max(-1, min(1, d.z)))); e = max(0, up + 25) * .24 + shrug; f = -d.y * 10
            Q = ch @ Rz(-sg * f) @ Ry(-sg * e); pc = p['spine_03'] + ch @ (h[cl] - h['spine_03']); return Q, pc, pc + Q @ (h[ua] - h[cl])
        def fk(x):
            q = ch @ Rx(-x.flex) @ Ry(-sg * x.abd) @ Rz(sg * x.turn); return q, q @ V((0, 0, -1)), q @ V((-1, 0, 0)), q @ Rx(-x.elbow) @ V((0, 0, -1))
        def goal(x):
            if isinstance(x, Arm):
                _, d1, n, d2 = fk(x); Q, pc, sj = clav(d1); e = sj + d1 * b.A1; w = e + d2 * b.A2
                return dict(sj=(Q, pc, sj), e=e, w=w, n=n, hand=b._hand_nat(d2, n, s, x.pron, x.wrist), curl=x.curl)
            pole = ch @ _sv(getattr(x, 'elbow', None) or (.45, -.55, -.7), s); hand = None
            if isinstance(x, Forearm):
                e = _sv((x.x, x.y, x.z + b.elbowz), s); d2 = _sv((x.dir[0], x.dir[1], 0), s).normalized(); w = e + d2 * b.A2 + V((0, 0, .004)); hand = b._hand(d2, V((-sg * .9, 0, -.43)).lerp(V((0, 0, -1)), 0 if x.curl > .5 else 1), s)
                return dict(w=w, e=e, efix=e, pole=pole, hand=hand, curl=x.curl)
            if isinstance(x, Palm):
                nm = _sv(x.normal, s).normalized(); hand = b._hand(_sv(x.dir, s), nm, s); w = _sv((x.x, x.y, x.z), s) - nm * b.wristz
                return dict(w=w, pole=pole, hand=hand, curl=x.curl)
            if isinstance(x, Hand):
                Qf, o, side = b._at(F, x.frame, s); c = o + Qf @ _sv(x.pos, side)
                if x.dir is None or x.normal is None: return dict(w=c, pole=pole, hand=None, curl=x.curl, pron=x.pron)
                fd, nm = (Qf @ _sv(x.dir, side)).normalized(), (Qf @ _sv(x.normal, side)).normalized(); hand = b._hand(fd, nm, s); return dict(w=c - fd * b.palm - nm * .022, pole=pole, hand=hand, curl=x.curl)
            raise TypeError(f'bras : {type(x).__name__}')
        miss = 0
        if isinstance(X, Arm) and isinstance(Y, Arm):
            Z = Arm(*[lerp(getattr(X, n), getattr(Y, n), t) for n in ('flex', 'abd', 'turn', 'elbow', 'pron', 'wrist', 'curl')]); g = goal(Z); (Q, pc, sj), e, w, n, hand = g['sj'], g['e'], g['w'], g['n'], g['hand']; curl = Z.curl
        else:
            a, c = goal(X), goal(Y)
            def full(g):
                if 'n' not in g:
                    Q, pc, sj = clav(g['w'] - s0)
                    if 'efix' in g: e = g['efix']; n = (e - sj).cross(g['w'] - e).normalized()
                    else: e, _, n, _ = b._ik(sj, g['w'], b.A1, b.A2, g['pole'].copy())
                    g['e'], g['n'] = e, n
                    if g['hand'] is None: g['hand'] = b._hand_nat(g['w'] - e, n, s, g.get('pron', 0), 0)
                sj = clav(g['w'] - s0)[2]; q = g['e'] - (sj + g['w']) / 2; ax = (g['w'] - sj).normalized(); q -= ax * q.dot(ax)
                g['pole'] = q.normalized() if q.length > .015 else ax.cross(g['n'])
                return g
            if X is Y or t == 0: a = full(a); c = a
            else: a, c = full(a), full(c)
            w = a['w'].lerp(c['w'], t); mv = (a['w'] - c['w']).length
            if type(X) is type(Y) and isinstance(X, (Palm, Forearm)) and mv > .03 and not getattr(b, 'slide', False): w = w - _sv(getattr(X, 'normal', (0, 0, -1)), s).normalized() * min(.12, .35 * mv) * math.sin(math.pi * t)
            Q, pc, sj = clav(w - s0); fixed = 'efix' in a and 'efix' in c and mv <= .03
            if fixed: e = a['efix'].lerp(c['efix'], t); miss = abs((e - sj).length - b.A1); e = sj + (e - sj).normalized() * b.A1; w = e + (w - e).normalized() * b.A2; n = (e - sj).cross(w - e).normalized()
            else: e, w, n, miss = b._ik(sj, w, b.A1, b.A2, a['pole'].lerp(c['pole'], t))
            hand = _slerp(a['hand'], c['hand'], t); curl = lerp(a['curl'], c['curl'], t)
        b.err[f'bras_{s}'] = miss; d01, d02 = h[la] - h[ua], h[ha] - h[la]; d1, d2 = e - sj, w - e; n0 = b.n0e[s]
        R[cl], p[cl] = Q, pc; R[ua], p[ua] = _map(d01, n0, d1, n), sj; R[la], p[la] = _map(d02, n0, d2, n), e; R[ha], p[ha] = hand, w
        tw = f'upperarm_tw_{s}'; p[tw] = sj; R[tw] = _slerp(Q @ d01.rotation_difference(Q.transposed() @ d1).to_matrix(), R[ua], .35)
        rel = (hand @ R[la].transposed()).to_quaternion(); ax = d2.normalized(); k = V((rel.x, rel.y, rel.z)).dot(ax); ang = 2 * math.atan2(k, rel.w); ang = (ang + math.pi) % (2 * math.pi) - math.pi
        tf = f'lowerarm_tw_{s}'; p[tf] = e; R[tf] = Matrix.Rotation(ang * .85, 3, ax) @ R[la]; b.err[f'poignet_{s}'] = math.degrees((R[tf] @ d02).angle(hand @ d02))
        F[f'main_{s}'] = (hand @ _frame_hand(h[f'middle_01_{s}'] - h[ha], b.m0[s], sg), w + hand @ (h[f'middle_01_{s}'] - h[ha]) * .62)
        for f in FINGERS + ('thumb',):
            base = hand; amt = (.12 + .88 * curl) if curl else 0
            if f == 'thumb' and curl < .1:                         # main à plat : le pouce s'écarte dans le plan de la paume
                d = b.t[f'thumb_03_{s}'] - h[f'thumb_01_{s}']; m0 = b.m0[s]; base = hand @ d.rotation_difference(d - m0 * (d.dot(m0) + .012)).to_matrix(); amt = 0
            if f == 'thumb' and curl > .5:                          # poing : le pouce se replie devant les doigts
                d = b.t[f'thumb_03_{s}'] - h[f'thumb_01_{s}']; m0 = b.m0[s]; f0 = (h[f'middle_01_{s}'] - h[ha]).normalized(); ac = h[f'pinky_01_{s}'] - h[f'index_01_{s}']; ac = (ac - f0 * ac.dot(f0)).normalized()
                k = (curl - .5) / .5; base = hand @ Quaternion().slerp(d.rotation_difference(f0 * .95 + m0 * .05 + ac * .30), k).to_matrix(); amt *= 1 - .10 * k
            for i in (1, 2, 3):
                n_ = f'{f}_0{i}_{s}'; dirf = (b.t[n_] - h[n_]).normalized(); axf = dirf.cross(b.m0[s]).normalized(); deg = (28 if i == 1 else 40) if f == 'thumb' else (78 if i == 1 else 92 if i == 2 else 55)
                open_ = -14 if not curl and i == 1 and f != 'thumb' else (-10 if not curl and f != 'thumb' else 0); loc = Matrix.Rotation(rad(deg * amt + open_), 3, axf); par = b.par[n_]
                p[n_] = p[par] + R[par] @ (h[n_] - h[par]); base = base @ loc; R[n_] = base

    def _hand(b, fd, nm, s): f0 = b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']; return _map(f0, b.m0[s], fd, nm)
    def _hand_nat(b, d2, n, s, pron, wrist):
        sg = 1 if s == 'l' else -1; ax = d2.normalized()      # bras pendant : paume vers la cuisse ; pron la tourne vers l'arrière
        nm = Matrix.Rotation(rad(sg * pron), 3, ax) @ (n * sg)
        hd = Matrix.Rotation(rad(wrist), 3, ax.cross(nm)) @ ax; return b._hand(hd, nm - hd * nm.dot(hd), s)

    # peau ---------------------------------------------------------------
    def skin(b, R, p, idx=None):
        Q = np.array([R[n] for n in b.gn]); T = np.array([p[n] for n in b.gn]) - np.einsum('nij,nj->ni', Q, b.hn)
        M = np.concatenate([Q, T[:, :, None]], 2).astype('f4').reshape(-1).copy()
        return rapide.skin(b.v4, b.s4, b.w4, M) if idx is None else rapide.skin(b.v4[idx].copy(), b.s4[idx].copy(), b.w4[idx].copy(), M)

def _frame_leg(d, n):  # repère d'un segment : dehors = axe du genou, avant = devant du segment, haut = vers le haut du segment
    up = -d.normalized(); x = (n - up * n.dot(up)).normalized(); return Matrix((x, up.cross(x), up)).transposed()
def _frame_hand(f, m, sg):
    f = f.normalized(); m = (m - f * m.dot(f)).normalized(); y = -f; z = -m; x = y.cross(z); return Matrix((x, y, z)).transposed()

def sample(b, clip, time):
    """Rotations et positions à l'instant donné."""
    if clip.fn: return b.solve([(clip.fn(b, (time / clip.dur) % 1), 1)])
    ks = clip.keys; time = min(max(time, 0), clip.dur); i = 0
    while i < len(ks) - 2 and time > ks[i + 1].t: i += 1
    a, c = ks[i], ks[i + 1]; u = (time - a.t) / max(1e-6, c.t - a.t); s = _ease(c.ease, u); A, B = a.pose, c.pose
    if clip.breathe:
        w = clip.breathe * math.sin(2 * math.pi * time / (clip.dur / max(1, round(clip.dur / 4)))); A, B = A.but(spine=(A.spine[0] - w, A.spine[1], A.spine[2]), neck=(A.neck[0] + w * .7, A.neck[1], A.neck[2])), B.but(spine=(B.spine[0] - w, B.spine[1], B.spine[2]), neck=(B.neck[0] + w * .7, B.neck[1], B.neck[2]))
    if c.arc: A = copy.copy(A); B = copy.copy(B); dz = c.arc * 4 * u * (1 - u); A.hips = (*A.hips[:2], A.hips[2] + dz); B.hips = (*B.hips[:2], B.hips[2] + dz)
    return b.solve([(A, 1), (B, s)])
