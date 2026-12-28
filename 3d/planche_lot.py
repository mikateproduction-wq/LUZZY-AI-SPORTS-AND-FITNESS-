"""Usage : venv/bin/python planche_lot.py 11 -> sheets/lot_11.png : 2 rangées par exercice (homme vue app, femme vue +90°)."""
import os; RACINE = os.path.dirname(os.path.abspath(__file__))
import sys, re
from PIL import Image, ImageDraw
for k in sys.argv[1:]:
    ids = re.findall(r"^## (\w+)", open(f"{RACINE}/lots/lot_{int(k):02d}.md").read(), re.M); T = 170; s = Image.new("RGB", (8 * T, 10 * T)); d = ImageDraw.Draw(s)
    for r, i in enumerate(ids):
        for j, (w, y) in enumerate((("homme", 0), ("femme", 1))):
            try: im = Image.open(f"{RACINE}/sheets/{i}_{w}.png")
            except FileNotFoundError: continue
            n = im.width // 250; pick = [round(c * (n - 1) / 7) for c in range(8)] if n >= 8 else range(n)
            for c, x in enumerate(pick): s.paste(im.crop((x * 250, y * 250, x * 250 + 250, y * 250 + 250)).resize((T, T)), (c * T, (2 * r + j) * T))
            d.text((4, (2 * r + j) * T + T - 14), f"{i} {w}", fill=(0, 0, 0))
    s.save(f"{RACINE}/sheets/lot_{int(k):02d}.png")
