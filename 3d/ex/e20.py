from poses import *
def clip(b):
    """Posture de la chaise : descente bras levés, tenue avec respiration, remontée lente, puis on secoue une jambe après l'autre."""
    e = b.hipw; deb = debout(b, ecart=e, yaw=4); bras = Arm(172, 6, 0, 5, curl=0)
    ch = squat(b, .85, ecart=e, yaw=4, buste=30, neck=(-20, 0, 0), al=bras, ar=bras)
    appui = deb.but(hips=(-e * .95, .005, b.hip_h(6) - .01), al=Arm(4, 14, 0, 14), ar=Arm(4, 14, 0, 14))      # poids sur la jambe droite
    a1, a2 = appui.but(l=Leg(38, 6, 2, 50, 8)), appui.but(l=Leg(33, 10, 10, 20, 2))
    def secoue(t, cote): return [K(t + .2 * (i + 1), cote(a1 if i % 2 else a2)) for i in range(6)]
    g, d = (lambda p: p), (lambda p: p.mirror())
    cles = [K(0, deb), K(1.8, ch), K(5.4, ch), K(7.2, deb), K(7.9, g(a1))] + secoue(7.9, g) + [K(9.7, deb), K(10.4, d(a1))] + secoue(10.4, d) + [K(12.2, deb), K(12.4, deb)]
    return Clip(cles, view=65, breathe=1)
