import math
from poses import *

T, CERCLE, BAISSE = .36, .022, .45           # corde rapide, 167 tours par minute ; rayon du cercle des poignets
h = .022                                     # sauts bas et silencieux
# (tour où le saut est au plus haut, hauteur, pied(s) à la réception) : 5 rebonds faciles pieds joints puis 10 montées de genoux à fond
SAUTS = [(i, h, 'lr') for i in range(5)] + [(i, h, 'l' if i % 2 else 'r') for i in range(5, 15)]; TOURS = 15
CONTACT = 20                                 # flexion du genou à l'impulsion et à la réception, en degrés

def courbe(P, t, D):
    """Courbe lisse et périodique (période D) qui passe par les points (temps, valeur) sans jamais les dépasser."""
    P = sorted((x % D, y) for x, y in P); P = [(x - D, y) for x, y in P[-2:]] + P + [(x + D, y) for x, y in P[:2]]; t %= D
    i = max(j for j in range(1, len(P) - 2) if P[j][0] <= t); pente = lambda j: (P[j + 1][1] - P[j][1]) / (P[j + 1][0] - P[j][0])
    def m(j): a, c = pente(j - 1), pente(j); return 2 * a * c / (a + c) if a * c > 0 else 0
    d = P[i + 1][0] - P[i][0]; s = (t - P[i][0]) / d
    return (1 + 2 * s) * (1 - s) ** 2 * P[i][1] + s * (1 - s) ** 2 * d * m(i) + s * s * (3 - 2 * s) * P[i + 1][1] + s * s * (s - 1) * d * m(i + 1)

def _vol(t):
    """Trajectoire du corps au-dessus de sa hauteur d'impulsion : chute libre en l'air, amorti souple entre deux sauts."""
    n = len(SAUTS); D = TOURS * T
    for i in range(-1, n + 1):
        a, h = SAUTS[i % n][0] * T + (i // n) * D, SAUTS[i % n][1]; c, k = SAUTS[(i + 1) % n][0] * T + ((i + 1) // n) * D, SAUTS[(i + 1) % n][1]
        if a <= t < c:
            f, g = math.sqrt(2 * h / 9.81), math.sqrt(2 * k / 9.81)                               # demi-durées de vol
            if t < a + f: return h - 9.81 * (t - a) ** 2 / 2
            if t > c - g: return k - 9.81 * (t - c) ** 2 / 2
            d = c - g - a - f; s = (t - a - f) / d; return -9.81 * f * d * s * (1 - s) ** 2 - 9.81 * g * d * s * s * (1 - s)

def _pied(cote, t):
    """Renvoie (hauteur de semelle, avance 0..1 dans le balancement ou None si le pied est à l'appui ou en saut simple)."""
    n = len(SAUTS); D = TOURS * T
    for i in range(-3, n + 1):
        if cote not in SAUTS[(i - 1) % n][2]: continue                                           # le pied quitte le sol au saut i
        j = i
        while cote not in SAUTS[j % n][2]: j += 1                                                 # et se repose après le saut j
        dep = SAUTS[i % n][0] * T + (i // n) * D - math.sqrt(2 * SAUTS[i % n][1] / 9.81); arr = SAUTS[j % n][0] * T + (j // n) * D + math.sqrt(2 * SAUTS[j % n][1] / 9.81)
        if dep <= t <= arr: return (max(0, _vol(t)), None) if i == j else (None, (t - dep) / (arr - dep))
    return 0, None

def _mains(b, tour):
    """Poignées à hauteur de hanches, coudes près des côtes ; seuls les poignets tracent un petit cercle qui entraîne la corde."""
    f = b.A2 + b.palm; a = 2 * math.pi * (tour + .08); s, c = math.sin(a), math.cos(a)            # 0 = vers le bas, puis vers l'arrière
    pos = (b.shw + .03 + f * .54, f * .50 - CERCLE * s, b.shh - b.A1 * .97 - f * BAISSE - CERCLE * c)
    return Hand(pos, 'hanches', dir=(.28, .85 - 10 * CERCLE * s, -.36 - 10 * CERCLE * c), normal=(0, .45 + 10 * CERCLE * c, .88 - 10 * CERCLE * s), elbow=(-1.1, -.8, -.3), curl=.92)

def _corde(b, f):
    """Longueur fixe : au sommet du saut, la corde est sous le milieu des pieds et frôle le sol entre les semelles."""
    b.solve([(f(b, 0), 1)]); m = (b.F['main_l'][1] + b.F['main_r'][1]) / 2; pied = b.F['pied_l'][1]
    av = -m.y - (-pied.y + b.foot * .75); L = math.hypot(av, m.z + .025); return Prop('corde', tours=-TOURS, phase=-math.asin(av / L) / (2 * math.pi), long=L)

def _hanches(b, genou, talon, x=.049, y=-.075):
    """Hauteur du bassin pour un vrai angle de genou, en tenant compte du pied serré, placé un peu en arrière et talon levé."""
    a = rad(talon); g = rad(genou); h = b.ankle - b.ballz
    av = y * b.u + b.foot * (1 - math.cos(a)) + h * math.sin(a); z = b.ballz + b.foot * math.sin(a) + h * math.cos(a)      # cheville
    d2 = b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(g); return z + math.sqrt(d2 - av * av - (b.hipw - x) ** 2)

def pose(b, u):
    t = u * TOURS * T; D = TOURS * T; z = _vol(t); z0 = _hanches(b, CONTACT, 27); creux = max(0, min(1.2, -z / .045))
    cote = courbe([((i + .5) * T, 0 if len(a) == 2 else 1 if a == 'l' else -1) for i, _, a in SAUTS], t, D)      # +1 = appui gauche
    fort = courbe([(4.3 * T, 0), (5.6 * T, 1), (14 * T, 1), (15 * T, 0)], t, D)                                    # 0 = rythme facile, 1 = à fond
    def pied(s):
        hz, v = _pied(s, t)
        if v is None: return Plant(.049, -.075 * b.u, z=hz, yaw=4, heel=27 - 14 * creux + 4 * min(1, hz / h))
        k = math.sin(math.pi * v) ** 1.7; return Plant(.049 + .030 * k, (-.075 + .200 * k) * b.u, z=.300 * b.u * k, yaw=4, heel=27 + 8 * k)     # genou haut devant, pied sous le genou
    return Pose(hips=(.014 * cote, .012 * fort, z0 + z), pitch=3 + 2 * creux + 2 * fort, roll=-1.5 * cote, yaw=5 * cote, spine=(1 + 2 * creux, 1.5 * cote, -6 * cote), neck=(-3 - 3 * creux - fort, 0, 1 * cote),
                l=pied('l'), r=pied('r'), al=_mains(b, t / T), ar=_mains(b, t / T))

def clip(b):
    return Clip(fn=pose, dur=TOURS * T, view=55, props=[_corde(b, pose)])
