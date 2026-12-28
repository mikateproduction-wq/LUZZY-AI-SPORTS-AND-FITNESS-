"""Poses de départ, adaptées aux proportions du personnage b. Toujours partir d'une de ces poses puis .but(...)."""
import math
from anim import *

def debout(b, ecart=.11, yaw=8, genou=4, **k):
    """Debout, bras le long du corps."""
    p = Pose(hips=(0, 0, b.hip_h(genou) - .012), l=Plant(ecart, .02, yaw=yaw), r=Plant(ecart, .02, yaw=yaw), al=Arm(0, 7, 0, 12), ar=Arm(0, 7, 0, 12)); return p.but(**k)

def squat(b, prof=1.0, ecart=.20, yaw=18, buste=None, **k):
    """Squat. prof : 0 = debout, 1 = cuisses parallèles au sol, 1.3 = squat complet. Bassin et buste équilibrés au-dessus des pieds."""
    th = 90 * prof                                              # angle de la cuisse avec la verticale
    sh = min(38, 32 * prof)                                     # inclinaison du tibia vers l'avant
    fwd = b.L2 * math.sin(math.radians(sh)); kz = b.ankle + b.L2 * math.cos(math.radians(sh))
    y = fwd - b.L1 * math.sin(math.radians(min(th, 130))); z = kz + b.L1 * math.cos(math.radians(min(th, 130)))
    lean = buste if buste is not None else 42 * min(prof, 1.15)
    if prof < .02: z = b.hip_h(4) - .012; y = 0
    kn = (math.tan(math.radians(yaw)), 1, .15)
    return Pose(hips=(0, y + .02, z), pitch=lean, spine=(-4 * prof, 0, 0), neck=(-lean * .45, 0, 0), l=Plant(ecart, .02, yaw=yaw, knee=kn), r=Plant(ecart, .02, yaw=yaw, knee=kn),
                al=Arm(0, 7, 0, 12), ar=Arm(0, 7, 0, 12)).but(**k)

def fente(b, avant='l', prof=1.0, pas=.80, ecart=.10, buste=4, talon=55, **k):
    """Fente : pied avant à plat, pied arrière sur l'avant du pied. prof 0 = jambes presque tendues, 1 = genou arrière près du sol."""
    f, r = pas * .5, -pas * .5
    front = b.ankle + b.L2; low = b.kneez + .045
    z1 = low + b.L1 * .985; ytop = 0
    d = math.hypot(b.leg * .985, 0); z0 = b.ankle + math.sqrt(max(.01, (b.leg * .985) ** 2 - (pas * .5 + .02) ** 2))
    z = lerp(min(z0, b.hip_h(6)), z1, prof)
    L = Plant(ecart, f, yaw=2); R = Plant(ecart, r + b.foot * .6, yaw=0, heel=lerp(talon * .55, talon, prof), knee=(0, .5, -1) if prof > .5 else (0, 1, -.2))
    p = Pose(hips=(0, lerp(-.02, -.02, prof), z), pitch=buste, l=L, r=R, al=Arm(0, 7, 0, 12), ar=Arm(0, 7, 0, 12))
    return (p if avant == 'l' else p.mirror()).but(**k)

def _ligne(b, zs, ys, pieds_z=0, heel=72):
    """Corps gainé : épaules à la hauteur zs, au-dessus de ys. Renvoie (hanches, angle du buste, y des orteils)."""
    ft = Matrix.Rotation(math.radians(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); za = pieds_z + b.ballz - ft.z
    T = b.shh; L = T + b.leg - .004; s = max(-1, min(1, (zs - za) / L)); a = math.asin(s)              # angle du corps avec le sol
    hips = (0, ys - T * math.cos(a) + b.shy * math.sin(a) * 0, zs - T * math.sin(a)); ya = ys - L * math.cos(a); return hips, 90 - math.degrees(a), ya - (-ft.y) * 0 + (-ft.y), a

def planche(b, bras=1.0, mains=.20, ecart=.10, bassin=0, support=0, pieds=0, mainy=0, coude=None, **k):
    """Planche haute / pompe. bras : 1 = bras tendus, 0 = poitrine à 4 cm du sol. mains = écart des mains.
    bassin = décalage vertical des hanches (doit rester 0 pour un corps droit). support = hauteur des mains, pieds = hauteur des pieds."""
    top = b.wristz + math.sqrt(max(.01, (b.arm * .992) ** 2 - max(0, mains - b.shw) ** 2)); low = .195 * b.u
    zs = support + lerp(low, top, bras); hips, pitch, yt, a = _ligne(b, zs, mainy + lerp(.045, 0, bras), pieds)
    el = coude or (.75, -.75, -.15)
    return Pose(hips=(0, hips[1], hips[2] + bassin), pitch=pitch, neck=(-8, 0, 0), l=Toes(ecart, yt, pieds, heel=72), r=Toes(ecart, yt, pieds, heel=72),
                al=Palm(mains, mainy, support, elbow=el), ar=Palm(mains, mainy, support, elbow=el)).but(**k)

def planche_genoux(b, bras=1.0, mains=.22, **k):
    """Pompe sur les genoux : ligne droite des genoux à la tête, tibias relevés."""
    top = b.wristz + b.arm * .985; low = .175 * b.u; zs = lerp(low, top, bras); T = b.shh + b.L1; a = math.asin((zs - b.kneez) / T); ys = lerp(.045, 0, bras)
    yk = ys - T * math.cos(a); el = (.75, -.75, -.15)
    return Pose(hips=(0, ys - b.shh * math.cos(a), zs - b.shh * math.sin(a)), pitch=90 - math.degrees(a), neck=(-8, 0, 0), l=Kneel(.10, yk), r=Kneel(.10, yk), al=Palm(mains, 0, elbow=el), ar=Palm(mains, 0, elbow=el)).but(**k)

def planche_coudes(b, ecart=.10, bassin=0, **k):
    """Planche sur les avant-bras, coudes sous les épaules."""
    zs = b.elbowz + b.A1 * .985; hips, pitch, yt, a = _ligne(b, zs, 0)
    return Pose(hips=(0, hips[1], hips[2] + bassin), pitch=pitch, neck=(-6, 0, 0), l=Toes(ecart, yt), r=Toes(ecart, yt), al=Forearm(b.shw * .95, 0, dir=(-.12, 1)), ar=Forearm(b.shw * .95, 0, dir=(-.12, 1))).but(**k)

def quatre_pattes(b, mains=None, genoux=.11, **k):
    """À quatre pattes : mains sous les épaules, genoux sous les hanches, dos plat."""
    zs = b.wristz + b.arm * .985; zh = b.kneez + b.L1; a = math.asin(max(-1, min(1, (zs - zh) / b.shh))); yh = -b.shh * math.cos(a); m = mains or b.shw
    return Pose(hips=(0, yh, zh), pitch=90 - math.degrees(a), neck=(-6, 0, 0), l=Kneel(genoux, yh), r=Kneel(genoux, yh), al=Palm(m, 0), ar=Palm(m, 0)).but(**k)

def dos(b, genoux=0, pieds=None, ecart=.13, **k):
    """Allongé sur le dos, tête vers l'arrière du repère (les pieds pointent vers l'avant). genoux : 0 = jambes tendues, 1 = pieds à plat."""
    p = Pose(hips=(0, 0, .11), pitch=-90, neck=(6, 0, 0), rest=('dos', 'fesses'), al=None, ar=None)
    p.al, p.ar = (Palm(b.shw + .13, -b.shh + b.arm * .93, dir=(.12, 1, 0), elbow=(1, 0, .15)) for _ in 'lr')
    if genoux:
        y = pieds if pieds is not None else b.leg * .52; p.l = p.r = None; p.l = Plant(ecart, y, yaw=2, knee=(0, .3, 1)); p.r = Plant(ecart, y, yaw=2, knee=(0, .3, 1))
    else: p.l, p.r = Leg(0, 5, 8, 2, 25), Leg(0, 5, 8, 2, 25)
    return p.but(**k)

def pont(b, monte=1.0, **k):
    """Pont fessier : dos (haut) et pieds au sol, hanches levées. monte : 0 = fesses au sol, 1 = genoux-hanches-épaules alignés."""
    p = dos(b, genoux=1); a = 31 * monte; c = math.cos(math.radians(a))
    return p.but(hips=(0, b.shh * (1 - c) * -1 + .0, .11), pitch=-90 - a, neck=(6 + a * 1.36, 0, 0)).but(**k)

def ventre(b, **k):
    """Allongé à plat ventre, bras devant."""
    return Pose(hips=(0, 0, .11), pitch=90, neck=(-14, 0, 0), rest=('ventre', 'cuisses'), l=Leg(0, 5, 0, 2, 55), r=Leg(0, 5, 0, 2, 55), al=Arm(172, 12, 0, 6, pron=0, curl=.1), ar=Arm(172, 12, 0, 6, pron=0, curl=.1)).but(**k)

def assis(b, jambes='tendues', buste=0, **k):
    """Assis au sol. jambes : 'tendues', 'pliees' (pieds à plat), 'tailleur'. buste : + vers l'avant."""
    p = Pose(hips=(0, 0, .10), pitch=buste, rest=('fesses',), al=Arm(10, 12, 0, 15), ar=Arm(10, 12, 0, 15))
    if jambes == 'tendues': p.l, p.r = Ankle((.10, b.leg * .985, .055), pole=(.1, .2, 1), foot=8), Ankle((.10, b.leg * .985, .055), pole=(.1, .2, 1), foot=8)
    elif jambes == 'pliees': p.l, p.r = Plant(.13, b.leg * .55, yaw=3, knee=(.05, .3, 1)), Plant(.13, b.leg * .55, yaw=3, knee=(.05, .3, 1))
    else: p.l, p.r = Ankle((-.10, .30, .06), pole=(1, .35, .12), foot=20), Ankle((-.02, .40, .06), pole=(1, .35, .12), foot=20)
    return p.but(**k)

def assis_chaise(b, siege=.45, **k):
    """Assis au bord d'une chaise (Prop('chaise', at=(0, -.10, 0)))."""
    y = b.L1 * .96
    return Pose(hips=(0, 0, siege + .10), pitch=2, rest=('fesses', 'cuisses'), base=siege, l=Plant(.12, y, yaw=5), r=Plant(.12, y, yaw=5), al=Hand((0, b.thighr + .03, -.27), 'cuisse', dir=(-.1, .1, -1), normal=(0, -1, 0)), ar=Hand((0, b.thighr + .03, -.27), 'cuisse', dir=(-.1, .1, -1), normal=(0, -1, 0))).but(**k)

def cote(b, sur='l', genoux=0, hanches=0, **k):
    """Allongé sur le côté (sur = côté au sol), jambes superposées. La tête repose sur le bras du dessous."""
    p = Pose(hips=(0, 0, .17), roll=90, rest=('cote',), neck=(0, -4, 0), l=Leg(hanches, 0, 0, genoux, 15), r=Leg(hanches, -3, 0, genoux, 15), al=Arm(168, -9, 0, 12, curl=.1), ar=Palm(.0, .0))
    p.ar = Arm(28, -14, 0, 85, curl=.1)
    return (p if sur == 'l' else p.mirror()).but(**k)

def planche_laterale(b, sur='l', monte=1.0, coude=True, **k):
    """Planche latérale sur l'avant-bras (coude=True) ou la main. monte : 1 = corps droit, 0 = hanche près du sol. L'avant du corps regarde vers l'avant."""
    zs = (b.elbowz + b.A1 if coude else b.wristz + b.arm) * .985; sag = (1 - monte) * .17; T, S, W, L = b.shh, b.shw, b.hipw, b.leg * .992; a = .3
    for _ in range(30):                                          # inclinaison telle que la cheville du bas soit au ras du sol
        zc = zs - (T + L) * math.sin(a) + (S - W) * math.cos(a) * 0; a += (zc - .055) * .5
    roll = 90 - math.degrees(a); q = Matrix.Rotation(math.radians(roll), 3, 'Y'); sh = Vector((0, 0, zs)); hips = sh - q @ Vector((S, 0, T)); hips.z -= sag
    def foot(w, dz, y): j = hips + q @ Vector((w, 0, 0)); d = q @ Vector((0, 0, -1)); d.z += sag / L * .9; d.normalize(); e = j + d * L * .985; return (e.x, y, max(.055, e.z) + dz)
    lo, hi = foot(W, 0, .02), foot(-W, 0, -.02); hi = (hi[0], hi[1], lo[2] + .085)
    p = Pose(hips=(hips.x, 0, hips.z), roll=roll, spine=(0, sag * 70, 0), neck=(0, -8, 0), l=Ankle(lo, pole=(0, 1, 0), foot=5), r=Ankle((-hi[0], hi[1], hi[2]), pole=(0, 1, 0), foot=5), ar=Arm(0, 6, 0, 8),
             al=Forearm(0, 0, dir=(0, 1)) if coude else Palm(0, 0, dir=(.2, 1, 0)))
    return (p if sur == 'l' else p.mirror()).but(**k)
