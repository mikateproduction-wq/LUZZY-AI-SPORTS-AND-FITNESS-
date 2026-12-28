from poses import *
def clip(b):
    """Squat, quatre petites pulsations de 7 à 9 cm en bas, puis remontée."""
    bras = Arm(110, 3, 0, 8); pied = Plant(b.shw * .95, .02, yaw=18, knee=(.42, 1, .15))
    haut = debout(b, l=pied, r=pied)
    bas = squat(b, .95, buste=33, l=pied, r=pied, al=bras, ar=bras)
    mi = squat(b, .85, buste=32, l=pied, r=pied, al=bras, ar=bras)       # haut de la pulsation, cuisses encore basses
    cles, t = [K(0, haut), K(1.5, bas)], 1.5
    for _ in range(4): cles += [K(t + .42, mi), K(t + .84, bas)]; t += .84
    return Clip(cles + [K(t + 1.3, haut), K(t + 1.64, haut)], view=65, breathe=1)
