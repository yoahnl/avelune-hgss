import ast
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
tree = ast.parse((ROOT / "cut-expression-batch.py").read_text())
function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "boundaries")
exec(compile(ast.Module(body=[function], type_ignores=[]), "boundaries", "exec"))
selections = {"233": 2, "382": 0, "375": 3, "371": 3, "372": 3, "357": 0}
output = ROOT / "references/repair-anchors"
output.mkdir(parents=True, exist_ok=True)
records = []
for design, cell in selections.items():
    source = ROOT / ("hgss-design-" + design + "-muse-v1.webp")
    if design == "357":
        source = ROOT / "hgss-design-357-lite-v1.jpg"
    sheet = Image.open(source).convert("RGB")
    mask = np.asarray(sheet).min(2) < 238
    rows = boundaries(mask, 1)
    row, column = divmod(cell, 3)
    columns = boundaries(mask[rows[row]:rows[row + 1]], 0)
    crop = sheet.crop((columns[column], rows[row], columns[column + 1], rows[row + 1]))
    image = ImageOps.contain(crop, (560, 560), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (640, 640), "white")
    canvas.paste(image, ((640 - image.width) // 2, (640 - image.height) // 2))
    path = output / ("hgss-design-" + design + ".png")
    canvas.save(path)
    records.append({"id": "hgss-design-" + design, "path": str(path), "sourceCell": cell, "sourceSheet": str(source)})
print(json.dumps(records))
