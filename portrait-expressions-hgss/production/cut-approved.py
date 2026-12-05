import json
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "approved/portraits"
OUTPUT.mkdir(parents=True, exist_ok=True)
STATES = ["neutre", "souriant", "surpris", "inquiet", "serieux", "perplexe", "enerve"]
record = json.loads((ROOT / "cut-portraits.json").read_text())
approved = []
falkner = next(d for d in record["designs"] if d["id"] == "hgss-design-352")
for item in falkner["portraits"]:
    image = Image.open(item["path"])
    path = OUTPUT / "hgss-design-352" / (item["state"] + ".png")
    path.parent.mkdir(exist_ok=True)
    image.save(path)
    approved.append({"designId": "hgss-design-352", "state": item["state"], "path": str(path)})
sheet = Image.open(ROOT / "sheets/hgss-design-327-layout-v2.jpg")
for state, index in zip(STATES, [0, 1, 2, 7, 3, 4, 6]):
    x, y = index % 3, index // 3
    crop = sheet.crop((round(x * sheet.width / 3), round(y * sheet.height / 3), round((x + 1) * sheet.width / 3), round((y + 1) * sheet.height / 3))).convert("RGB")
    image = ImageOps.contain(crop, (340, 384), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (340, 384), "white")
    canvas.paste(image, ((340 - image.width) // 2, (384 - image.height) // 2))
    path = OUTPUT / "hgss-design-327" / (state + ".png")
    path.parent.mkdir(exist_ok=True)
    canvas.save(path)
    approved.append({"designId": "hgss-design-327", "state": state, "path": str(path), "sourceCell": index})
print(json.dumps(approved))

