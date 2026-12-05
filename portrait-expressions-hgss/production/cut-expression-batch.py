import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

parser = argparse.ArgumentParser()
parser.add_argument("manifest")
parser.add_argument("--design")
parser.add_argument("--debug", action="store_true")
args = parser.parse_args()
manifest = Path(args.manifest).resolve()
root = manifest.parent
items = json.loads(manifest.read_text())
if args.design:
    items = [item for item in items if item["id"] == args.design]
states = ["neutre", "souriant", "surpris", "inquiet", "serieux", "perplexe", "enerve"]
files = []

def boundaries(mask, axis, parts=3):
    counts = mask.sum(axis=axis)
    length = len(counts)
    result = [0]
    for fraction in [index / parts for index in range(1, parts)]:
        expected = length * fraction
        margin = min(0.09, 0.28 / parts)
        low, high = round(expected - length * margin), round(expected + length * margin)
        values = counts[low:high]
        indices = np.flatnonzero(values == values.min())
        groups = np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1)
        group = min(groups, key=lambda value: abs(float(value.mean()) + low - expected))
        result.append(low + round(float(group.mean())))
    return result + [length]

def card_subject(crop, isolate=False):
    pixels = np.asarray(crop).astype(int)
    grey = (pixels.min(2) >= 150) & (pixels.max(2) < 245) & ((pixels.max(2) - pixels.min(2)) < 35)
    counts = grey.sum(0)
    edge = max(6, round(crop.width * 0.08))
    left = np.flatnonzero(counts[:edge] > crop.height * 0.15)
    right = np.flatnonzero(counts[-edge:] > crop.height * 0.15) + crop.width - edge
    x0 = int(left.max()) + 2 if len(left) else 3
    x1 = int(right.min()) - 1 if len(right) else crop.width - 3
    crop = crop.crop((x0, 3, x1, crop.height - 5))
    values = np.asarray(crop).astype(int)
    mask = (values.min(2) < 235) & (((values.max(2) - values.min(2)) > 25) | (values.min(2) < 140))
    size = 256
    small = np.asarray(Image.fromarray(mask.astype("uint8") * 255).resize((size, size), Image.Resampling.NEAREST).filter(ImageFilter.MaxFilter(3))) > 0
    seen = np.zeros(small.shape, dtype=bool)
    largest = []
    for y, x in zip(*np.where(small)):
        if seen[y, x]:
            continue
        queue = [(int(x), int(y))]
        seen[y, x] = True
        component = []
        while queue:
            cx, cy = queue.pop()
            component.append((cx, cy))
            for nx, ny in [(cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)]:
                if 0 <= nx < size and 0 <= ny < size and small[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    queue.append((nx, ny))
        if len(component) > len(largest):
            largest = component
    xs, ys = zip(*largest)
    if isolate:
        silhouette = Image.new("L", (size, size), 0)
        if isolate == "convexHull":
            points = sorted(set(largest))
            def cross(a, b, c):
                return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            chains = []
            for ordered in [points, points[::-1]]:
                chain = []
                for point in ordered:
                    while len(chain) >= 2 and cross(chain[-2], chain[-1], point) <= 0:
                        chain.pop()
                    chain.append(point)
                chains.append(chain[:-1])
            ImageDraw.Draw(silhouette).polygon(chains[0] + chains[1], fill=255)
            coverage = silhouette
        else:
            for x, y in largest:
                silhouette.putpixel((x, y), 255)
            ImageDraw.floodfill(silhouette, (0, 0), 128)
            coverage = Image.fromarray((np.asarray(silhouette) != 128).astype("uint8") * 255)
        coverage = coverage.resize(crop.size, Image.Resampling.NEAREST).filter(ImageFilter.MaxFilter(5))
        crop = Image.composite(crop, Image.new("RGB", crop.size, "white"), coverage)
    padding = max(6, round(max(crop.size) / size) + 3)
    box = (max(0, int(min(xs) * crop.width / size) - padding), max(0, int(min(ys) * crop.height / size) - padding), min(crop.width, round((max(xs) + 1) * crop.width / size) + padding), min(crop.height, round((max(ys) + 1) * crop.height / size) + padding))
    return crop.crop(box)

for item in items:
    sheet = Image.open(item["sourcePath"]).convert("RGB")
    sheet_mask = np.min(np.asarray(sheet), axis=2) < 238
    if item.get("headerFraction"):
        array = np.asarray(sheet).astype(int)
        sheet_mask &= ((array.max(2) - array.min(2)) > 25) | (array.min(2) < 140)
    rows = item.get("rowBoundaries") or boundaries(sheet_mask, 1, item.get("rows", 3))
    cells = item.get("cells", list(range(7)))
    selected_states = item.get("states", states)
    crops = []
    for state, cell in zip(selected_states, cells):
        if item.get("singlePortrait"):
            crop = sheet.copy()
        else:
            column, row = cell % 3, cell // 3
            columns = boundaries(sheet_mask[rows[row]:rows[row + 1]], 0)
            crop = sheet.crop((columns[column], rows[row], columns[column + 1], rows[row + 1]))
        if item.get("headerFraction"):
            crop = card_subject(crop, isolate=item.get("isolateSilhouette", False))
        pixels = np.asarray(crop)
        if args.debug:
            crop.save(root / ("debug-" + item["id"] + "-" + state + ".png"))
        mask = np.min(pixels, axis=2) < 238
        if item.get("headerFraction"):
            values = pixels.astype(int)
            mask &= ((values.max(2) - values.min(2)) > 25) | (values.min(2) < 140)
            edge_columns = np.r_[0:round(mask.shape[1] * 0.15), round(mask.shape[1] * 0.85):mask.shape[1]]
            frame_columns = edge_columns[mask[:, edge_columns].sum(0) > mask.shape[0] * 0.8]
            mask[:, frame_columns] = False
        ys, xs = np.where(mask)
        if not len(xs):
            raise ValueError("Empty portrait: " + item["id"] + " " + state)
        box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        if box[1] == 0 and not item.get("allowUpperEdge"):
            raise ValueError("Hair touches upper cell edge: " + item["id"] + " " + state)
        crops.append((state, cell, crop.crop(box), box))
    scale = min(316 / max(x[2].width for x in crops), 360 / max(x[2].height for x in crops))
    for state, cell, crop, box in crops:
        output = root / "approved/portraits" / item["id"] / (state + ".png")
        output.parent.mkdir(parents=True, exist_ok=True)
        crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (340, 384), "white")
        canvas.paste(crop, ((340 - crop.width) // 2, 372 - crop.height))
        if output.exists():
            existing = Image.open(output).convert("RGB")
            if existing.size != canvas.size or existing.tobytes() != canvas.tobytes():
                raise ValueError("Refusing to overwrite a different approved portrait: " + str(output))
        else:
            canvas.save(output)
        files.append({"designId": item["id"], "state": state, "path": str(output), "sourceCell": cell, "sourceBounds": list(box), "model": item["model"], "sourceSheet": item["sourcePath"]})
print(json.dumps(files, ensure_ascii=False))
