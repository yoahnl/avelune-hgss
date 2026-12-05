import json
import hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parent
records = json.loads((root / "chen-police-review-sources.json").read_text())
output = root / "reviews/chen-police-v12"
output.mkdir(parents=True, exist_ok=True)
groups = defaultdict(list)
for record in records:
    image = Image.open(record["sourcePath"]).convert("RGB")
    ys, xs = np.where(np.asarray(image).min(2) < 238)
    bounds = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    groups[record["designId"]].append((record, image.crop(bounds), bounds))
files = []
for design, values in groups.items():
    scale = min(316 / max(image.width for _, image, _ in values), 360 / max(image.height for _, image, _ in values))
    for record, image, bounds in values:
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (340, 384), "white")
        canvas.paste(image, ((340 - image.width) // 2, 372 - image.height))
        path = output / design / (record["state"] + ".png")
        path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(path)
        files.append({**record, "path": str(path), "sourceBounds": bounds, "dimensions": [340, 384], "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "status": "awaiting_user_visual_review"})
font_path = "/System/Library/Fonts/Supplemental/Arial.ttf"
font = ImageFont.truetype(font_path, 23)
small = ImageFont.truetype(font_path, 17)
comparison = Image.new("RGB", (1140, 950), "#e8ede7")
draw = ImageDraw.Draw(comparison)
for row, (design, label, reference) in enumerate([
    ("hgss-design-366", "Professeur Chen", root / "references/user-revision-chen-police/chen-official-face-reference.png"),
    ("hgss-design-34", "Policier HGSS", root / "references/user-revision-chen-police/policier-hgss-reference.png")
]):
    y = row * 475
    draw.text((18, y + 12), label, fill="#143b2d", font=font)
    for column, (title, path) in enumerate([
        ("Référence", reference),
        ("Ancienne version", root / "approved/portraits" / design / "neutre.png"),
        ("Nouvelle version", output / design / "neutre.png")
    ]):
        x = column * 380
        draw.text((x + 20, y + 48), title, fill="#52655b", font=small)
        image = ImageOps.contain(Image.open(path).convert("RGB"), (340, 384))
        comparison.paste(image, (x + (380 - image.width) // 2, y + 78))
comparison.save(output / "comparaison.jpg", quality=95)
states = ["neutre", "souriant", "surpris", "inquiet", "serieux", "perplexe", "enerve"]
labels = {"neutre": "Neutre", "souriant": "Souriant", "surpris": "Surpris", "inquiet": "Inquiet", "serieux": "Sérieux", "perplexe": "Perplexe", "enerve": "Énervé"}
sheet = Image.new("RGB", (1470, 590), "#e8ede7")
draw = ImageDraw.Draw(sheet)
for row, (design, label) in enumerate([("hgss-design-366", "Professeur Chen"), ("hgss-design-34", "Policier HGSS")]):
    y = row * 295
    draw.text((14, y + 10), label, fill="#143b2d", font=font)
    for column, state in enumerate(states):
        image = ImageOps.contain(Image.open(output / design / (state + ".png")).convert("RGB"), (190, 215))
        x = column * 210 + 10
        sheet.paste(image, (x + (190 - image.width) // 2, y + 48))
        draw.text((x + 22, y + 268), labels[state], fill="#52655b", font=small)
sheet.save(output / "sept-expressions.jpg", quality=95)
print(json.dumps({"files": files, "comparison": str(output / "comparaison.jpg"), "expressions": str(output / "sept-expressions.jpg")}))
