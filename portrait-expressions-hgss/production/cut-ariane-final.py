import json
import shutil
from pathlib import Path
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent
source = root / "hgss-design-223-cards-v4.webp"
sheet = Image.open(source).convert("RGB")
states = ["neutre", "souriant", "surpris", "inquiet", "serieux", "perplexe", "enerve"]
crops = []
for cell, state in enumerate(states):
    row, column = divmod(cell, 3)
    outer = (round(column * sheet.width / 3), round(row * sheet.height / 3), round((column + 1) * sheet.width / 3), round((row + 1) * sheet.height / 3))
    image = sheet.crop(outer)
    values = np.asarray(image).astype(int)
    grey = (values.min(2) >= 80) & (values.max(2) < 245) & ((values.max(2) - values.min(2)) < 35)
    rows = grey.sum(1)
    columns = grey.sum(0)
    header = np.flatnonzero(rows[:round(image.height * 0.25)] > image.width * 0.70)
    bottom = np.flatnonzero(rows[round(image.height * 0.85):] > image.width * 0.70) + round(image.height * 0.85)
    left = np.flatnonzero(columns[:round(image.width * 0.2)] > image.height * 0.35)
    right = np.flatnonzero(columns[round(image.width * 0.8):] > image.height * 0.35) + round(image.width * 0.8)
    if not all(len(value) for value in [header, bottom, left, right]):
        raise ValueError("Missing card edges: " + state)
    bounds = (int(left.max()) + 1, int(header.max()) + 2, int(right.min()), int(bottom.min()))
    crop = image.crop(bounds)
    pixels = np.asarray(crop)
    ys, xs = np.where(pixels.min(2) < 235)
    crop = crop.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    crops.append((state, crop, [outer[0] + bounds[0], outer[1] + bounds[1], outer[0] + bounds[2], outer[1] + bounds[3]]))
output = root / "approved/portraits/hgss-design-223"
archive = root / "superseded/ariane-caption-cleanup-incomplete/hgss-design-223"
archive.parent.mkdir(parents=True, exist_ok=True)
if archive.exists():
    raise ValueError("Archive exists")
shutil.move(output, archive)
output.mkdir(parents=True)
scale = min(316 / max(crop.width for _, crop, _ in crops), 360 / max(crop.height for _, crop, _ in crops))
files = []
for state, crop, bounds in crops:
    crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (340, 384), "white")
    canvas.paste(crop, ((340 - crop.width) // 2, 372 - crop.height))
    path = output / (state + ".png")
    canvas.save(path)
    files.append({"designId": "hgss-design-223", "state": state, "path": str(path), "sourceSheet": str(source), "sourceBounds": bounds, "model": "muse-image-1.0", "manualCardBounds": True})
print(json.dumps(files))
