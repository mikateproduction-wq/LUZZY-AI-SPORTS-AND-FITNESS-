"""Table inversée : assis mains derrière, doigts vers les pieds, on pousse jusqu'à aligner épaules, hanches et genoux, on tient, on redescend lentement."""
from poses import *

def doux(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def crabe(b, zh, ye, ouv=.0, r1=.994, r0=.94, recul=.22):
    """Appui dos au sol sur les mains et les pieds, qui ne bougent pas. zh = hauteur des hanches bassin levé, ye = avance des épaules sur les poignets,
    r1 et r0 = tension des bras bassin levé et assis, recul = chemin des hanches vers l'avant pendant la montée.
    Renvoie (pose, y des pieds) ; pose(k, g, resp) : k = 0 assis, 1 bassin levé ; g = omoplates serrées ; resp = respiration."""
    X = b.shw * 1.04; e = b.hipw * 1.05; fes = np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'thigh_tw_l', 'thigh_tw_r')])
    def essai(hy, hz, pitch, k, yp, g=0, resp=0):
        el = (.25, -math.cos(rad(pitch)), -math.sin(rad(pitch))); m = Palm(X, 0, dir=(ouv, 1, 0), elbow=el); q = Plant(e, yp, yaw=3, knee=(.05, .3, 1))
        return Pose(hips=(0, hy, hz), pitch=pitch, spine=(lerp(10, 3, k) - 5 * g - resp, 0, 0), neck=(lerp(16, 6, k) + 2 * g + resp * .6, 0, 0), l=q, r=q, al=m, ar=m, shrug=-3 * g)
    def vise(hy, hz, r, *a):
        """Incline le buste jusqu'à ce que l'épaule soit à la distance r du poignet."""
        lo, hi = -100, -8                                                  # plus le buste est redressé, plus l'épaule est loin du poignet
        for _ in range(16):
            m = (lo + hi) / 2; q = b.solve([(essai(hy, hz, m, *a), 1)])[1]; s = q['upperarm_l']; d = math.dist((s.x, -s.y, s.z), (X, 0, b.wristz)); lo, hi = (m, hi) if d < r else (lo, m)
        return essai(hy, hz, lo, *a), q
    hy = b.shh * .95
    for _ in range(8): p, q = vise(hy, zh, b.arm * r1, 1, hy + .4); hy += ye + q['upperarm_l'].y
    zk = b.ankle + b.L2 * .9985; yp = hy + math.sqrt(max(0, b.L1 ** 2 - (zk - zh) ** 2)) + b.L2 * .03; z0 = .10
    for _ in range(4): z0 -= b.skin(*b.solve([(essai(hy - recul * b.u, z0, -30, 0, yp), 1)]), fes)[:, 2].min()
    memo = {}
    def pose(k, g=0, resp=0):
        c = (round(k, 4), round(g, 3), round(resp, 3))
        if c not in memo: memo[c] = vise(lerp(hy - recul * b.u, hy, k), lerp(z0, zh, k), b.arm * lerp(r0, r1, k), k, yp, g, resp)[0]
        return memo[c]
    return pose, yp

def clip(b):
    zs = b.wristz + b.arm * .99; zk = b.ankle + b.L2; zh = zk + (zs - zk) * b.L1 / (b.L1 + b.shh); pose, yp = crabe(b, zh, .0)       # hanches sur la droite genoux - épaules
    M, H, B, D = 1.5, 5.1, 7.2, 7.7                                         # fin de montée, fin de tenue, fin de descente
    def f(b, u):
        t = (u % 1) * D; k = doux((t - .25) / (M - .25)) - doux((t - H) / (B - H)); g = doux((t - M + .2) / .7) - doux((t - H + .1) / .6)
        return pose(k, g, 1.0 * math.sin(2 * math.pi * (t - M) / 1.8) * g)                                                    # tenue : omoplates serrées, poitrine ouverte
    return Clip(fn=f, dur=D, view=72, elev=8, props=[Prop('tapis', at=(0, (yp - .1) / 2, 0), size=(.80, 1.75 * b.u, .012))])
