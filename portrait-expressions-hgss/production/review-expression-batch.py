import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

parser = argparse.ArgumentParser()
parser.add_argument("manifest")
args = parser.parse_args()
manifest = Path(args.manifest)
items = json.loads(manifest.read_text())
board = Image.new("RGB", (1440, ((len(items) + 1) // 2) * 850), "#e5e9f0")
draw = ImageDraw.Draw(board)
for index, item in enumerate(items):
    x, y = index % 2 * 720, index // 2 * 850
    draw.text((x + 10, y + 8), item["id"] + " / " + item["label"], fill="black")
    for ref_index, path in enumerate(item.get("referencePaths", [])[:3]):
        reference = Image.open(path).convert("RGB")
        reference = ImageOps.contain(reference, (190, 100))
        board.paste(reference, (x + 10 + ref_index * 210, y + 30))
    sheet = ImageOps.contain(Image.open(item["sourcePath"]).convert("RGB"), (710, 710))
    board.paste(sheet, (x + (720 - sheet.width) // 2, y + 135))
board.save(manifest.with_suffix(".jpg"), quality=94)
print(manifest.with_suffix(".jpg"))
