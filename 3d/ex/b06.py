from poses import *

def dos_au_mur(b, p):
    """Distance entre le centre des hanches et l'arrière du corps (sans les bras) : le mur se place juste à ce contact."""
    R, q = b.solve([(p, 1)]); idx = np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_tw_l', 'thigh_tw_r')])
    return float(b.skin(R, q, idx)[:, 1].max())

def clip(b):
    """Chaise au mur : pieds déjà avancés, le dos glisse contre le mur jusqu'aux genoux à 90°, tenue, remontée, repos."""
    e, u = b.hipw + .02, b.u
    pied = lambda: Plant(e, b.L1 * .985, yaw=5, knee=(.09, 1, .1))
    bras = lambda k: Arm(-2, 9, 0, 10 + 6 * k, pron=20, curl=.1)
    bas = Pose(hips=(0, 0, b.ankle + b.L2 + .004), pitch=0, spine=(3, 0, 0), neck=(-2, 0, 0), l=pied(), r=pied(), al=bras(1), ar=bras(1))
    haut = bas.but(hips=(0, 0, b.ankle + math.sqrt((b.leg * .985) ** 2 - (b.L1 * .985) ** 2)), al=bras(0), ar=bras(0))
    y = max(dos_au_mur(b, bas), dos_au_mur(b, haut))
    return Clip([K(0, haut), K(.4, haut), K(2.4, bas), K(6.4, bas), K(8.2, haut), K(8.8, haut)], view=78, breathe=1, props=[Prop('mur', at=(0, -y + .008, 0))])
