from poses import *
def clip(b):
    e, kn = b.shw * .95, (.42, 1, .15)                                  # pieds largeur d'épaules, genoux poussés dans l'axe des orteils
    pied = Plant(e, .02, yaw=18, knee=kn)
    haut = debout(b, l=pied, r=pied)
    bas = squat(b, .95, l=pied, r=pied, al=Arm(118, 3, 0, 6), ar=Arm(118, 3, 0, 6))     # bras à l'horizontale, buste penché
    return Clip([K(0, haut), K(1.6, bas), K(2.0, bas), K(3.2, haut), K(3.6, haut)], view=60)
