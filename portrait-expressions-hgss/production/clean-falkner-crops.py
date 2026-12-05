from collections import deque
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
CHOICES = [
    ("neutre", 1, 4), ("souriant", 2, 0), ("surpris", 2, 2),
    ("inquiet", 1, 3), ("serieux", 2, 4), ("perplexe", 2, 5), ("enerve", 2, 6)
]

def isolate(image):
    image = image.convert("RGB")
    width, height = image.size
    pix = image.load()
    mask = {(x, y) for y in range(height) for x in range(width) if min(pix[x, y]) < 244}
    parts = []
    while mask:
        seed = mask.pop()
        part = {seed}
        queue = [seed]
        while queue:
            x, y = queue.pop()
            for p in [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]:
                if p in mask:
                    mask.remove(p)
                    part.add(p)
                    queue.append(p)
        if len(part) > 100:
            parts.append(part)
    main = max(parts, key=len)
    outside = set()
    queue = deque([(x, 0) for x in range(width)] + [(x, height - 1) for x in range(width)] + [(0, y) for y in range(height)] + [(width - 1, y) for y in range(height)])
    while queue:
        point = queue.popleft()
        x, y = point
        if point in outside or point in main or x < 0 or y < 0 or x >= width or y >= height:
            continue
        outside.add(point)
        queue.extend([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)])
    result = Image.new("RGB", image.size, "white")
    out = result.load()
    for y in range(height):
        for x in range(width):
            if (x, y) not in outside:
                out[x, y] = pix[x, y]
    left, right = min(x for x, y in main), max(x for x, y in main) + 1
    top, bottom = min(y for x, y in main), max(y for x, y in main) + 1
    return result.crop((left, top, right, bottom))

for state, version, index in CHOICES:
    image = Image.open(ROOT / "sheets" / ("hgss-design-352-v" + str(version) + ".jpg"))
    column, row = index % 4, index // 4
    left = max(0, min(image.width - 280, column * 256))
    top = row * 384
    crop = image.crop((left, top, left + (256 if state == "perplexe" else 280), top + (332 if version == 2 else 372)))
    clean = isolate(crop)
    clean = ImageOps.contain(clean, (316, 360), Image.Resampling.LANCZOS)
    portrait = Image.new("RGB", (340, 384), "white")
    portrait.paste(clean, ((340 - clean.width) // 2, (384 - clean.height) // 2))
    portrait.save(ROOT / "approved/portraits/hgss-design-352" / (state + ".png"))
sheet = Image.new("RGB", (1360, 768), "white")
for index, (state, _, _) in enumerate(CHOICES):
    sheet.paste(Image.open(ROOT / "approved/portraits/hgss-design-352" / (state + ".png")), ((index % 4) * 340, (index // 4) * 384))
sheet.save(ROOT / "approved/hgss-design-352-expressions-final.png")
print(json.dumps({"cleanedPortraits": 7, "output": str(ROOT / "approved/hgss-design-352-expressions-final.png")}))

