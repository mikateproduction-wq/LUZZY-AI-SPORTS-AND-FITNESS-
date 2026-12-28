from poses import *
# Planche sur les avant-bras : genoux posés, on les décolle, corps en ligne droite tenu en respirant, on repose les genoux.

def pied_haut(b, heel=72):
    """Cheville par rapport à l'avant du pied posé sur les orteils : (avant, hauteur)."""
    ft = Matrix.Rotation(rad(heel), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); return ft.y, b.ballz - ft.z

def pose_coudes(b, p, y):
    """Glisse le bassin pour que les vraies épaules (omoplates comprises) soient à y et pile à une longueur de bras des coudes."""
    for _ in range(7):
        _, q = b.solve([(p, 1)]); s = (q['upperarm_l'] + q['upperarm_r']) / 2; dx = q['upperarm_l'].x - p.al.x
        z = b.elbowz + math.sqrt(b.A1 ** 2 - (y - p.al.y) ** 2 - dx * dx); p = p.but(hips=(p.hips[0], p.hips[1] + y + s.y, p.hips[2] + z - s.z))
    return p, b.F['poitrine'][1]

def clip(b):
    bras = Forearm(b.shw * .97, 0, dir=(-.10, 1)); py, pz = pied_haut(b); L = b.shh + b.leg * .999; a = 10; c = V((0, 0, .32))
    dos_plat = dict(spine=(8, 0, 0), neck=(-9, 0, 0), al=bras, ar=bras)
    for _ in range(5):                                          # tête, bassin et talons sur une même droite
        a = math.asin((c.z - pz) / L); yo = -c.y - L * math.cos(a) - py; pied = Toes(b.hipw, yo, heel=72)
        tenue, c = pose_coudes(b, Pose(hips=(0, -c.y - b.shh * math.cos(a), c.z - b.shh * math.sin(a)), pitch=86 - math.degrees(a), l=pied, r=pied, **dos_plat), 0)
    # genoux au sol : le bassin recule un peu, les coudes et les orteils ne bougent pas
    kz = b.kneez + .004; yk = yo + py + math.sqrt(b.L2 ** 2 - (pz - kz) ** 2); rec = -.07 * b.u; sol = tenue.but(pitch=tenue.pitch - 6)
    for _ in range(6):
        sol, c = pose_coudes(b, sol, rec); ys, zz = -c.y, c.z; D = math.hypot(ys - yk, zz - kz); k = (b.L1 ** 2 - b.shh ** 2 + D * D) / (2 * D); h = math.sqrt(max(0, b.L1 ** 2 - k * k)); uy, uz = (ys - yk) / D, (zz - kz) / D
        hy, hz = yk + uy * k - uz * h, kz + uz * k + uy * h; sol = sol.but(hips=(0, hy, hz), pitch=86 - math.degrees(math.atan2(zz - hz, ys - hy)))
    sol, _ = pose_coudes(b, sol, rec)
    return Clip([K(0, sol), K(.3, sol), K(1.5, tenue), K(5.0, tenue), K(6.1, sol), K(6.4, sol)], view=75, elev=12, breathe=1, props=[Prop('tapis', at=(0, -.55 * b.u, 0))])
