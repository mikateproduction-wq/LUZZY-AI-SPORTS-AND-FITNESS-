# Guide d'animation LUZZY AI

Tu animes des exercices de sport pour une application mobile. Un homme et une femme partagent le même squelette :
**un seul fichier par exercice sert aux deux**. Tu écris `3d/ex/<id>.py`, rien d'autre.
Ne modifie JAMAIS `lib/`, `apercu.py`, `GUIDE.md` ni l'exercice d'un autre lot. Pas de git, pas de réseau, pas de sous-agent.

## Ce qui fait un bon clip
1. **Il respecte chaque instruction** de la fiche : position de départ, amplitude, tempo, appuis, dos, genoux dans l'axe des pieds, regard. Une personne qui copie le personnage doit faire l'exercice correctement et sans se blesser.
2. **Anatomie plausible** : poids au-dessus des appuis, rien qui flotte, rien qui traverse le sol ou le corps, pas d'articulation impossible.
3. **Fluide** : départs et arrêts freinés, un seul pied déplacé à la fois (sauf saut), petites pauses là où la fiche en demande.
4. **Boucle parfaite** : la dernière image clé redonne la première. Durée courte : **3 à 15 s**, jamais plus de 30 s. Condense les durées (« 20–40 s » devient 2–4 s de tenue).
5. **Des deux côtés** quand la fiche dit d'alterner ou de changer de côté : fais un côté puis l'autre avec `.mirror()`.
6. **Posture tenue** (planche, chaise, étirement) : montre l'entrée dans la pose, la tenue avec `breathe=1`, puis le retour ; ou seulement la tenue si l'entrée n'apporte rien.
7. **Caméra** (`view`) : l'angle où l'on comprend le mieux le mouvement. Profil 70–90 pour squat, fente, pompe, pont. Face 0–20 pour jumping jack, planche latérale vue de face, écarts latéraux.

## Travailler
```
cd 3d
venv/bin/python apercu.py b05                 # contrôle + planche d'images sheets/b05_homme.png
venv/bin/python apercu.py b05 --femme         # la même chose pour la femme : sheets/b05_femme.png
venv/bin/python apercu.py b05 --sans-image    # contrôle seul, 2 s : à utiliser pendant les réglages
venv/bin/python apercu.py b05 --t 0.8,1.6 --grand --vue 20   # gros plan à des instants précis
```
Donne toujours `timeout: 600000` à ces commandes : la machine est partagée, il peut y avoir de l'attente. Regarde CHAQUE planche avec l'outil Read : rangée du haut = caméra de l'app, rangée du bas = vue tournée de 90°. Le contrôle automatique ne voit pas tout, tes yeux décident.
Règle d'arrêt : zéro ligne `ERREUR` et aucune `attention` que tu ne puisses justifier, pour l'homme ET la femme, et l'image montre bien l'exercice demandé.
`info rien ne touche le sol` est normal pendant un saut, anormal ailleurs. Économise la machine : `--sans-image` tant que le texte signale des erreurs, une image quand il est propre.

## Écrire un clip
```python
from poses import *
def clip(b):                                   # b = mesures du personnage (homme ou femme)
    haut = debout(b, ecart=.20, yaw=18)
    bas  = squat(b, .95, al=Arm(90, 4, 0, 5), ar=Arm(90, 4, 0, 5))
    return Clip([K(0, haut), K(1.6, bas), K(2.0, bas), K(3.2, haut), K(3.6, haut)], view=60)
```
Lis `lib/poses.py` (court) et les classes en tête de `lib/anim.py` avant de commencer ; exemples validés : `ex/b05.py`, `ex/i05.py`, `ex/b09.py`, `ex/b12.py`, `ex/n05.py`, `ex/i08.py`.

**Repères.** Mètres et degrés. Triplet de membre = (dehors, avant, haut) : « dehors » est à gauche pour `l`, à droite pour `r`, donc la même valeur des deux côtés est symétrique. Bassin et accessoires = (gauche, avant, haut). Le personnage regarde vers l'avant, sol à 0.

**Mesures** : `b.stand` hauteur des hanches debout, `b.hip_h(genou, talon)`, `b.leg`, `b.L1` cuisse, `b.L2` tibia, `b.arm`, `b.A1`, `b.A2`, `b.shh` hauteur des épaules au-dessus des hanches, `b.shw` demi-largeur des épaules, `b.hipw`, `b.ankle`, `b.foot`, `b.kneez`, `b.elbowz`, `b.wristz`, `b.thighr` rayon de la cuisse, `b.u` (taille / 1,75 m). Utilise-les plutôt que des nombres fixes : homme 1,86 m, femme 1,65 m.

**Pose** : `hips` (centre des hanches), `pitch` (buste vers l'avant ; 90 = à plat ventre, -90 = sur le dos), `roll` (penché à gauche), `yaw` (tourné à gauche), `spine=(flexion avant, inclinaison gauche, rotation gauche)`, `neck` idem, `l`/`r` jambes, `al`/`ar` bras, `rest` = parties posées au sol qui fixent la hauteur du bassin (`'dos','fesses','ventre','cuisses','cote','tete','mollets','genoux'`), `lift` = hauteur en plus, `base` = hauteur du support (chaise). `pose.but(pitch=20, l=Leg(flex=90))` copie en changeant des champs. `pose.mirror()` échange les côtés.

**Jambes** : `Plant` pied à plat (x, y sous la cheville, `yaw`, `heel` talon levé, `z` hauteur du support, `knee` direction du genou dans le monde) ; `Toes` appui sur les orteils ; `Kneel` genou au sol ; `Leg` jambe libre en angles (flex, abd, rot, knee, foot) ; `Ankle` cheville à un point.
Entre deux `Plant` différents, le pied fait un pas en l'air tout seul. `Kneel` impose la distance hanche-genou et corrige le bassin.
**Bras** : `Arm` bras libre en angles (flex 90 devant, 180 en l'air ; abd 90 sur le côté ; turn rotation externe ; elbow ; pron paume ; wrist ; curl 0 ouvert, 1 poing) ; `Palm` main à plat sur sol, mur ou banc (x, y, z sous le poignet) ; `Forearm` avant-bras au sol ; `Hand` main sur un point du corps, repères `'tete','poitrine','hanches','cuisse','tibia','pied','main'` avec suffixe `_l`, `_r` ou `^` (côté opposé). Dans les repères cuisse et tibia, « haut » pointe vers la hanche : le genou est à (0, 0, -b.L1). Dans `'main_l'`, « avant » = bout des doigts, « haut » = dos de la main.
`elbow=(dehors, avant, haut)` choisit où part le coude, dans le repère de la poitrine.

**Images clés** : `K(t, pose, ease)`, ease = façon d'arriver : `'doux'` (défaut), `'lin'`, `'in'` accélère, `'out'` freine ; `arc=.2` ajoute une bosse de 20 cm au bassin pendant le trajet (saut). Saut : impulsion pieds au sol, puis vol avec `Plant(z=...)` et `heel=35`, montée en `'out'`, descente en `'in'`, réception genoux fléchis.
**Cycle continu** (marche, course, cercles) : `Clip(fn=f, dur=1.1)` avec `f(b, u)` qui renvoie la pose pour la phase u de 0 à 1 ; tout doit être périodique (sin, cos de 2πu). Sur place : pour marche et course, le pied au sol recule de façon régulière comme sur un tapis roulant.

**Accessoires** : `props=[Prop('tapis', at=(0, y, 0)), ...]`. `mur` (at = surface côté personnage ; yaw=90 pour un mur latéral), `chaise` (at = centre de l'assise, dossier derrière ; `size=(l, p, h)`, `sans_dossier=True`), `banc`, `marche` (dessus à z = .18, `size` pour une boîte plus haute), `barre`, `cadre` (porte), `tapis` (yaw=90 pour l'orienter gauche-droite), `elastique` et `serviette` (`de='main_l', a='main_r'` ou un point), `corde` (`tours` par boucle, passe sous les pieds quand la phase est entière). Mets un tapis pour le travail au sol.

## Pièges connus
- Bras croisés ou mains jointes : donne des cibles `Hand` décalées de 2–3 cm pour que les mains se touchent sans se traverser.
- Bras ou jambe « hors de portée » : rapproche la cible ou bouge le bassin, ne l'ignore pas.
- Passage par-dessus le corps : ajoute une image clé intermédiaire pour contourner.
- Dos rond ou cambré : utilise `spine[0]` (40 = très rond, -30 = cambré).
- Tête : elle doit prolonger le dos ; compense le `pitch` avec `neck[0]`.
- Debout, garde `hips[1]` proche de l'aplomb des pieds.

## Rendu du lot
Quand les 5 exercices sont propres pour l'homme et la femme, laisse les 10 planches finales à jour dans `sheets/` (sans `--t` ni `--vue`) et écris `revue/lot_XX.md` : pour chaque exercice, une ligne par instruction de la fiche avec l'instant où on la voit, puis les `attention` restantes et leur justification. Le vérificateur relira tout ; ses remarques te reviendront et tu devras corriger.
