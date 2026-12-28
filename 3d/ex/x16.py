"""Marche de l'ours en cercle serré : 10 pas dans le sens des aiguilles d'une montre, puis 10 pas dans l'autre sens. Bassin bas, à hauteur constante, sans roulis."""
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
    zs = b.wristz + math.sqrt((b.arm * .976) ** 2 - jeu ** 2); m = Palm(b.shw, .032 * b.u, dir=(.04, 1, 0), elbow=(.5, -.5, -.7)); py, pz = pied_haut(b, TAL)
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
    N, T, PAS, R = 10, .46, 36, .30 * b.u                                        # PAS = angle parcouru par une main ou un pied à chaque foulée ; R = rayon du cercle suivi par le milieu du corps
    jeu = rad(PAS / 4) * .70 * b.u; haut, yo = ours(b, .049, jeu); bas, _ = ours(b, 0, jeu, yo); yc = (yo + .032 * b.u) / 2; TOT = PAS * (N - 1) / 2
    def tourne(x, y, a):
        """Point (gauche, avant) du corps au départ, après une rotation de a degrés vers la droite autour du centre du cercle."""
        x, y, c, s = x + R, y - yc, math.cos(rad(a)), math.sin(rad(a)); return x * c - y * s, x * s + y * c
    LV, D1 = (.20, .75), .90; D2 = D1 + N * T + .30; FI = D2 + N * T; PO = (FI + .10, FI + .70); D = PO[1] + .35
    def f(b, u):
        t = (u % 1) * D; k = doux((t - LV[0]) / (LV[1] - LV[0])) - doux((t - PO[0]) / (PO[1] - PO[0]))
        aller = t < D2 - .15; c, a, la, r, lr = marche(t - D1, N, T) if aller else marche(FI - t, N, T); v = lambda q: q * PAS
        # le corps s'arrondit légèrement du côté du centre et le regard ouvre la route
        vire = -doux((t - D1 + .1) / .6) + 2 * doux((t - D2 + .55) / .8) - doux((t - FI + .35) / .5); courbe = 5 * (doux((t - D1 + .1) / .6) - doux((t - FI + .35) / .5))
        def main(s, q, l):
            sg = 1 if s == 'l' else -1; x, y = tourne(sg * b.shw, .032 * b.u, v(q)); w = rad(v(q)); return Palm(sg * x, y, .050 * b.u * l, dir=(-sg * math.sin(w) + .04, math.cos(w), -.42 * l), elbow=(.5, -.5, -.7))
        def pied(s, q, l):
            sg = 1 if s == 'l' else -1; x, y = tourne(sg * b.hipw, yo, v(q)); return Toes(sg * x, y, .040 * b.u * l, yaw=-sg * v(q), heel=TAL + 4 * l)
        x, y = tourne(0, lerp(bas.hips[1], haut.hips[1], k), v(c)); tw = 2.5 * (a - r)
        return Pose(hips=(x, y, lerp(bas.hips[2], haut.hips[2], k)), pitch=lerp(bas.pitch, haut.pitch, k), yaw=-v(c), spine=(8, -courbe, -tw), neck=(-15, 0, tw * .8 + 13 * vire),
                    l=pied('l', r, lr), r=pied('r', a, la), al=main('l', a, la), ar=main('r', r, lr))
    return Clip(fn=f, dur=D, view=-62, elev=26, props=[Prop('tapis', size=(2.15 * b.u, 2.15 * b.u, .012))])
