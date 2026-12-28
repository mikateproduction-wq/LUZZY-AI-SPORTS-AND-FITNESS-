"""Équilibre au mur, version longue : planche dos au mur, les pieds montent pendant que les mains reculent, tenue gainée, redescente contrôlée."""
from poses import *
import bisect

def piste(t, *pts):
    """Courbe lisse passant par pts = (t, valeur ou n-uplet) : aucun dépassement, paliers immobiles."""
    if isinstance(pts[0][1], tuple): return tuple(piste(t, *[(p[0], p[1][i]) for p in pts]) for i in range(len(pts[0][1])))
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def rampe(u, r=.14):
    """Avance de 0 à 1 à vitesse constante, départ et arrivée freinés."""
    u = max(0, min(1, u)); v = 1 / (1 - r); return v * u * u / (2 * r) if u < r else 1 - v * (1 - u) ** 2 / (2 * r) if u > 1 - r else v * (u - r / 2)

class Pointe(float):
    """Angle de la pointe du pied. Le moteur tire l'angle des orteils de foot * .25 : ici on le choisit (orteils à plat sur le sol ou le mur)."""
    def __new__(c, a=0, orteils=0): o = float.__new__(c, a); o.orteils = orteils; return o
    def __mul__(s, k): return s.orteils

def marche_mur(b, y0, yf, nb, demi, vides, zs, ext, haut, pousse, X, serre, nuque):
    """Marche au mur, dos au mur au départ, ventre vers le mur en haut. Distances comptées depuis le mur. Renvoie (pose(q, souffle), nombre de temps).
    y0, yf = mains au départ et à la fin ; nb = nombre de poses de main ; vides = temps où seuls les pieds bougent ; zs = premiers appuis (fraction de la hauteur finale)."""
    N = vides + nb + 1; s = (y0 - yf) / demi; f0 = {}; iz = {g: np.array([b.v[i] for i in np.where(b.domb == b.gi[g])[0]]) for g in ('foot_l', 'ball_l')}
    bb = b.h['ball_l'] - b.h['foot_l']; vf, vb = iz['foot_l'] - np.array(b.h['foot_l']), iz['ball_l'] - np.array(b.h['ball_l'])
    def appui(zc, th, o):                                   # cheville (distance au mur, hauteur) quand le pied touche le mur, articulation des orteils à la hauteur zc
        Q, W = Rx(th) @ Rz(-b.yaw0['l']), Rx(th + o) @ Rz(-b.yaw0['l']); c = Q @ bb; return max((vf @ np.array(Q).T)[:, 1].max(), (vb @ np.array(W).T)[:, 1].max() + c.y), zc - c.z
    mains = {'r': [(0, y0)], 'l': [(0, y0)]}; geste = []
    for i in range(nb):                                     # une main après l'autre : demi-pas, pas entiers, demi-pas
        k = 'rl'[i % 2]; y = mains[k][-1][1] - (s / 2 if i in (0, nb - 1) else s); mains[k].append((vides + i, y)); geste.append((vides + i, k))
    def main(k, q):
        y, z = y0, 0
        for a, v in mains[k][1:]:
            u = doux((q - a - .06) / .86); z += .05 * math.sin(math.pi * u); y = lerp(y, v, u)
        return y, z
    ps = [(0, y0), (vides, y0 - .015)] + [(vides + i + 1, min(min(v for a, v in mains[k] if a <= vides + i) for k in 'rl') - .022) for i in range(nb - 1)] + [(vides + nb, yf), (N, yf)]
    mx = b.shw * .95
    def epaules(q):
        y = piste(q, *ps); L = .998 * b.arm; h = [z + b.wristz + math.sqrt(L * L - (v - y) ** 2) for v, z in (main('l', q), main('r', q))]; return y, -math.log(sum(math.exp(-150 * v) for v in h)) / 150
    R, p = b.solve([(Pose(hips=(0, 0, 1), pitch=180, al=Arm(178, 0), ar=Arm(178, 0), shrug=pousse), 1)]); m = (p['upperarm_l'] + p['upperarm_r']) / 2; A = math.hypot(m.y, m.z - 1)
    pied = lambda q: piste(q, (0, -4), (N * .5, 4), (N, 34)); orteil = lambda q, th: -min(max(th - 90, 0), piste(q, (0, 45), (N * .6, 45), (N, 12)))
    def plein(q, r):                                        # hauteur de l'avant du pied quand le corps est étendu à la fraction r
        y, z = epaules(q); dz = math.sqrt(max(.01, ((A + piste(q, *ext) * b.leg) * r) ** 2 - (y - .13) ** 2)); return z + dz + (Rx(90 + math.degrees(math.atan2(dz, y)) + pied(q)) @ bb).z
    zf = plein(N, haut); niv = {'r': [], 'l': []}
    for i in range(N):                                      # un pied à la fois, en croix avec les mains
        k = 'lr'[i % 2] if vides % 2 == 0 else 'rl'[i % 2]; z = zf if i >= N - 2 else min(zs[i] * zf if i < len(zs) else 9, plein(i + 1, lerp(*serre, i / (N - 3)))); niv[k].append((i, z))
    c0 = Rx(68) @ Rz(-b.yaw0['l']) @ bb; sol = (max((vf @ np.array(Rx(68)).T)[:, 1].max(), 0) + .012, b.ballz - c0.z, 68, -68)
    def pose(q, souffle=0):
        sy, sz = epaules(q); al, ar = ((lambda v: Palm(mx, v[0], v[1], dir=(.06, 1, 0), elbow=(1, .12, 0)))(main(k, q)) for k in 'lr'); hx = 0
        for a, k in geste: hx += (.026 if k == 'r' else -.026) * b.u * math.sin(math.pi * doux((q - a) / .98))
        etat = {}
        for k in 'lr':
            e = sol; zc = None; bosse = 0; za = 0
            def mur(z): al_ = math.degrees(math.atan2(z - sz, sy)); th = max(88, 90 + al_ + pied(q)); o = orteil(q, th); return (*appui(z, th, o), th, o)
            for a, z in niv[k]:
                u = doux((q - a - .05) / .88)
                if u > 0: e = tuple(lerp(i, j, u) for i, j in zip(e, mur(z))); bosse = math.sin(math.pi * u) * .06 * b.u * min(1, abs(z - za) / .2)
                za = z
            etat[k] = (e[0] + bosse, *e[1:])
        L = piste(q, *ext) * b.leg; r, d = A, 0; cou = piste(q, (0, -8), (N, nuque))
        for _ in range(4):
            def loin(w): hy, hz = sy - r * math.sin(w), sz - r * math.cos(w); v = [math.hypot(hy - e[0], hz - e[1]) for e in etat.values()]; return math.log(sum(math.exp(120 * x) for x in v)) / 120
            my, mz = sum(e[0] for e in etat.values()) / 2, sum(e[1] for e in etat.values()) / 2; lo = math.atan2(sy - my, sz - mz); hi = lo + 2.2
            for _ in range(18): c = (lo + hi) / 2; lo, hi = (c, hi) if loin(c) < L else (lo, c)
            hy, hz = sy - r * math.sin(lo), sz - r * math.cos(lo); J = {}
            for k, (ay, az, th, o) in etat.items():
                dy, dz = ay - hy, az - hz; kn = b._ik(V((0, -hy, hz)), V((0, -ay, az)), b.L1, b.L2, V((0, dz, dy)))[0]; si = math.degrees(math.atan2(-kn.y - ay, kn.z - az)); J[k] = Ankle((X, ay, az), pole=(0, -dz, dy), foot=Pointe((th - si + 180) % 360 - 180, o))
            P = Pose(hips=(hx, hy, hz), pitch=math.degrees(lo - d), spine=(-souffle, 0, 0), neck=(cou + .7 * souffle, 0, 0), l=J['l'], r=J['r'], al=al, ar=ar, shrug=pousse * min(1, q / N))
            _, p = b.solve([(P, 1)]); m = (p['upperarm_l'] + p['upperarm_r']) / 2; vy, vz = -m.y - hy, m.z - hz; r = math.hypot(vy, vz); d = math.atan2(vy, vz) - rad(P.pitch); d = (d + math.pi) % (2 * math.pi) - math.pi
        return P
    return pose, N

def recule(P, c):
    """Décale la pose de c vers l'avant (repère du mur vers repère du clip)."""
    P = P.but(hips=(P.hips[0], P.hips[1] + c, P.hips[2]))
    for a in (P.al, P.ar): a.y += c
    for j in (P.l, P.r): j.pos = (j.pos[0], j.pos[1] + c, j.pos[2])
    return P

def assemble(b, pose, N, repos, monte, tenue, C, view):
    a, c, d = repos, repos + monte, repos + monte + tenue; F = d + monte + repos * .5; cyc = tenue / 2
    def f(b, w):
        t = w * F; q = N * (rampe((t - a) / monte) if t < d else 1 - rampe((t - d) / monte)); v = 1.2 * math.sin(math.pi * (t - c) / cyc) ** 2 if c < t < d else 0
        return recule(pose(q, v), -C)
    cles = [0] + [a + monte * k for k in (.25, .5, .75)] + [c, (c + d) / 2, d + monte * .35, d + monte * .7]
    return Clip([K(t, None) for t in cles] + [K(F, None)], fn=f, dur=F, view=view, elev=8, props=[Prop('mur', at=(0, -C, 0), size=(1.5, .07, 2.45))])

def clip(b):
    T = b.shh + b.leg; pose, N = marche_mur(b, y0=.95 * T + .10, yf=.34 * b.u, nb=9, demi=4, vides=3, zs=(.20, .31, .39), ext=((0, .985), (12, .995)), haut=.9985, pousse=2, X=.075, serre=(.95, .985), nuque=-16)
    return assemble(b, pose, N, .7, 4.7, 3.4, .75 * b.u, 74)
