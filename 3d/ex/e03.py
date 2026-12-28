import math
from poses import *

T, CERCLE, BAISSE = .32, .014, .56           # corde rapide ; très petit cercle des poignets ; mains un peu plus basses = corde un peu plus courte
h, hd = .020, .150                           # saut simple 2 cm, saut double 15 cm (0,35 s en l'air : deux passages de corde)
# (tour où le saut est au plus haut, hauteur, réception) : simple, simple, double. Le double est centré entre les tours 2 et 3
CYCLES = 3; TOURS = 4 * CYCLES
SAUTS = [(4 * c + a, k, 'lr') for c in range(CYCLES) for a, k in ((0, h), (1, h), (2.5, hd))]
CONTACT = 22                                 # flexion du genou à l'impulsion et à la réception, en degrés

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
    t = u * TOURS * T; z = _vol(t); z0 = _hanches(b, CONTACT, 27); creux = max(0, min(1.35, -z / .055)); vol = max(0, z) / hd
    pied = Plant(.049, -.075 * b.u, z=max(0, z) + .005 * b.u * vol, yaw=4, heel=27 - 13 * creux + 9 * min(1, vol * 1.5))      # en l'air : corps long, pointes relâchées
    return Pose(hips=(0, 0, z0 + z), pitch=3 + 3 * creux, spine=(1 + 3 * creux, 0, 0), neck=(-3 - 4 * creux, 0, 0), l=pied, r=pied, al=_mains(b, t / T), ar=_mains(b, t / T))

def clip(b):
    return Clip(fn=pose, dur=TOURS * T, view=35, props=[_corde(b, pose)])
