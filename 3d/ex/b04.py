import math
from poses import *

TOURS, T = 6, .50          # 6 tours de corde, un saut par tour, 120 sauts par minute
H = .020                   # hauteur du saut sous la pointe des pieds : 2 cm au plus haut
CONTACT = 20               # flexion du genou à l'impulsion et à la réception, en degrés

def _vol(p, h, T):
    """Un saut par tour, sommet à p = 0. Renvoie (en l'air, montée balistique, creux de l'amorti 0..1)."""
    tf = 2 * math.sqrt(2 * h / 9.81); tau = ((p + .5) % 1 - .5) * T
    if abs(tau) < tf / 2: return True, h - 9.81 * tau * tau / 2, 0
    s = (p % 1 * T - tf / 2) / (T - tf); return False, 0, math.sin(math.pi * s)

def _mains(b, tour, ouvre=1.0):
    """Poignées à hauteur de hanches, coudes près des côtes ; seuls les poignets tracent un petit cercle qui entraîne la corde."""
    f = b.A2 + b.palm; a = 2 * math.pi * (tour + .08); s, c = math.sin(a), math.cos(a)            # 0 = vers le bas, puis vers l'arrière
    pos = (b.shw + .03 + f * .54 * ouvre, f * .50 - .022 * s, b.shh - b.A1 * .97 - f * .45 - .022 * c)
    return Hand(pos, 'hanches', dir=(.28, .85 - .22 * s, -.36 - .22 * c), normal=(0, .45 + .22 * c, .88 - .22 * s), elbow=(-1.1, -.8, -.3), curl=.92)

def _corde(b, f, dur, tours):
    """Longueur fixe : au sommet du saut, la corde est sous le milieu des pieds et frôle le sol entre les semelles."""
    b.solve([(f(b, 0), 1)]); m = (b.F['main_l'][1] + b.F['main_r'][1]) / 2; pied = b.F['pied_l'][1]
    av = -m.y - (-pied.y + b.foot * .75); L = math.hypot(av, m.z + .025); return Prop('corde', tours=-tours, phase=-math.asin(av / L) / (2 * math.pi), long=L)

def _hanches(b, genou, talon, x=.049, y=-.075):
    """Hauteur du bassin pour un vrai angle de genou, en tenant compte du pied serré, placé un peu en arrière et talon levé."""
    a = rad(talon); g = rad(genou); h = b.ankle - b.ballz
    av = y * b.u + b.foot * (1 - math.cos(a)) + h * math.sin(a); z = b.ballz + b.foot * math.sin(a) + h * math.cos(a)      # cheville
    d2 = b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(g); return z + math.sqrt(d2 - av * av - (b.hipw - x) ** 2)

def pose(b, u):
    p = u * TOURS; air, z, creux = _vol(p, H, T); heel = 27 - 14 * creux + (4 * z / H if air else 0)
    z0 = _hanches(b, CONTACT, 27); haut = z0 + z - (z0 - _hanches(b, CONTACT + 13, 13)) * creux      # genou souple au contact, puis amorti
    pied = Plant(.049, -.075 * b.u, z=z, yaw=4, heel=heel)
    return Pose(hips=(0, 0, haut), pitch=3 + 2 * creux, spine=(1 + 2 * creux, 0, 0), neck=(-3 - 3 * creux, 0, 0), l=pied, r=pied, al=_mains(b, p), ar=_mains(b, p))

def clip(b):
    return Clip(fn=pose, dur=TOURS * T, view=35, props=[_corde(b, pose, TOURS * T, TOURS)])
