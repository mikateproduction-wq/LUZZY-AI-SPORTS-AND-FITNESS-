"""Marche de l'ours : genoux décollés de 4 cm, 6 pas en avant puis 6 en arrière, main et pied opposés ensemble, bassin bas et immobile."""
from poses import *

def doux(u): u = min(1, max(0, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def suit(T, X, t):
    """Courbe lisse sans dépassement passant par les points (T, X), immobile aux deux bouts."""
    T, X = np.array(T, float), np.array(X, float); h = np.diff(T); d = np.diff(X) / h; m = np.zeros(len(T)); t = min(max(t, T[0]), T[-1])
    for i in range(1, len(T) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(h) - 1)); s = (t - T[i]) / h[i]
    return float((1 + 2 * s) * (1 - s) ** 2 * X[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * X[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])
def pied_haut(b, heel):
    """Cheville par rapport à l'avant du pied posé sur les orteils : (avant, hauteur)."""
    ft = Matrix.Rotation(rad(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); return ft.y, b.ballz - ft.z

TAL = 74
def ours(b, garde, jeu, yo=None):
    """À quatre pattes sur mains et orteils : mains sous les épaules, genoux sous les hanches à garde mètres du sol, dos plat.
    jeu = avance maximale d'une main par rapport à l'épaule pendant la marche ; yo = orteils imposés."""
    zs = b.wristz + math.sqrt((b.arm * .985) ** 2 - jeu ** 2); m = Palm(b.shw, .032 * b.u, dir=(.04, 1, 0), elbow=(.5, -.5, -.7)); py, pz = pied_haut(b, TAL)
    zh, a, h = b.kneez + garde + b.L1, 2, (0, -b.shh, 0); jambes = np.isin(b.domb, [b.gi[g] for g in ('thigh_l', 'calf_l')]); fixe = yo
    for _ in range(14):
        kz = b.kneez + garde
        if fixe is None: yo = h[1] - math.sqrt(b.L2 ** 2 - (pz - kz) ** 2) - py
        o = Toes(b.hipw, yo, heel=TAL); p = Pose(hips=(0, h[1], zh), pitch=86 - a, spine=(8, 0, 0), neck=(-15, 0, 0), l=o, r=o, al=m, ar=m)
        R, q = b.solve([(p, 1)]); s = (q['upperarm_l'] + q['upperarm_r']) / 2; h = (0, h[1] + s.y, zh); a += math.degrees((zs - s.z) / b.shh); zh += garde - b.skin(R, q, jambes)[:, 2].min()
    return p, yo

def marche(t, N, T):
    """Marche croisée de N pas de durée T, en longueurs de pas : (corps, paire main gauche-pied droit, sa levée, paire main droite-pied gauche, sa levée)."""
    inc = lambda k: .5 if k in (0, N - 1) else 1
    def paire(i0, t):
        pos = lev = 0
        for k in range(i0, N, 2): u = t / T - k; pos += inc(k) * doux((u - .06) / .88); lev += math.sin(math.pi * (u - .06) / .88) ** 2 if .06 < u < .94 else 0
        return pos, lev
    n = range(N + 1); c = suit([k * T for k in n], [(paire(0, k * T)[0] + paire(1, k * T)[0]) / 2 for k in n], t); return (c, *paire(0, t), *paire(1, t))

def clip(b):
    N, T, S = 6, .52, .28 * b.u; haut, yo = ours(b, .040, S / 4); bas, _ = ours(b, 0, S / 4, yo); L = S * (N - 1) / 2       # L = distance parcourue
    LV, D1 = (.25, .85), 1.05; D2 = D1 + N * T + .25; FI = D2 + N * T; PO = (FI + .15, FI + .80); D = PO[1] + .55
    def f(b, u):
        t = (u % 1) * D; k = doux((t - LV[0]) / (LV[1] - LV[0])) - doux((t - PO[0]) / (PO[1] - PO[0]))
        c, a, la, r, lr = marche(t - D1, N, T) if t < D2 - .1 else marche(FI - t, N, T)
        y = lambda v: v * S - L / 2 + .45 * b.u; tw = 2.5 * (a - r)                                  # l'épaule accompagne à peine la main qui avance
        main = lambda v, l: Palm(b.shw, y(v) + .032 * b.u, .050 * b.u * l, dir=(.04, 1, -.42 * l), elbow=(.5, -.5, -.7))
        pied = lambda v, l: Toes(b.hipw, yo + y(v), .040 * b.u * l, heel=TAL + 4 * l)
        return Pose(hips=(0, lerp(bas.hips[1], haut.hips[1], k) + y(c), lerp(bas.hips[2], haut.hips[2], k)), pitch=lerp(bas.pitch, haut.pitch, k), spine=(8, 0, -tw), neck=(-15, 0, tw * .8),
                    l=pied(r, lr), r=pied(a, la), al=main(a, la), ar=main(r, lr))
    return Clip(fn=f, dur=D, view=68, elev=12, props=[Prop('tapis', at=(0, -.03 * b.u, 0), size=(.80, 2.35 * b.u, .012))])
