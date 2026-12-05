from pathlib import Path
from PIL import Image
import numpy as np

root = Path(__file__).resolve().parent
source = root.parent / "orme-hgss-six-expressions-v1.jpg"
sheet = Image.open(source).convert("RGB")
cell = sheet.crop((0, 0, 342, 390))
pixels = np.asarray(cell)
ys, xs = np.where(pixels.min(2) < 235)
crop = cell.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
scale = min(316 / crop.width, 360 / crop.height)
crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.Resampling.LANCZOS)
canvas = Image.new("RGB", (340, 384), "white")
canvas.paste(crop, ((340 - crop.width) // 2, 372 - crop.height))
output = root / "approved/portraits/hgss-design-99/souriant.png"
output.parent.mkdir(parents=True, exist_ok=True)
canvas.save(output)
print(output)
