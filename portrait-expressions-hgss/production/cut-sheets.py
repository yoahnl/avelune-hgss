import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parent
SHEETS = ROOT / "sheets"
OUTPUT = ROOT / "portraits"
REVIEW = ROOT / "review"
OUTPUT.mkdir(exist_ok=True)
REVIEW.mkdir(exist_ok=True)
STATES = ["neutre", "souriant", "surpris", "inquiet", "serieux", "perplexe", "enerve"]
AUDIT = json.loads((ROOT.parent / "audit-complet-hgss.json").read_text())
DOWNLOADS = json.loads((ROOT / "downloaded-sheets.json").read_text())
RECORDS = []
ISSUES = []

def cell(image, index, labels=True):
    width, height = image.size
    x = round((index % 4) * width / 4)
    y = round((index // 4) * height / 2)
    right = round(((index % 4) + 1) * width / 4)
    bottom = round(y + height / 2 * (0.895 if labels else 1))
    return image.crop((x, y, right, bottom)).convert("RGB")

def save_portrait(design_id, state, source, index, labels=True):
    image = Image.open(source)
    crop = cell(image, index, labels)
    grey = crop.convert("L")
    ink = sum(value < 235 for value in grey.get_flattened_data()) / (crop.width * crop.height)
    if ink < 0.025:
        ISSUES.append({"designId": design_id, "state": state, "issue": "blank_or_too_sparse", "inkRatio": ink})
    portrait = ImageOps.contain(crop, (340, 384), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (340, 384), "white")
    canvas.paste(portrait, ((340 - portrait.width) // 2, (384 - portrait.height) // 2))
    folder = OUTPUT / design_id
    folder.mkdir(exist_ok=True)
    path = folder / (state + ".png")
    canvas.save(path)
    return {"state": state, "path": str(path), "sourceSheet": str(source), "sourceCell": index, "inkRatio": round(ink, 4)}

for download in DOWNLOADS:
    if not download.get("downloaded"):
        continue
    design_id = download["id"]
    if design_id == "hgss-design-99":
        continue
    record = {"id": design_id, "portraits": []}
    for index, state in enumerate(STATES):
        record["portraits"].append(save_portrait(design_id, state, Path(download["path"]), index))
    RECORDS.append(record)

falkner = {"id": "hgss-design-352", "portraits": []}
choices = [
    ("neutre", 1, 4), ("souriant", 2, 0), ("surpris", 2, 2),
    ("inquiet", 1, 3), ("serieux", 2, 4), ("perplexe", 2, 5), ("enerve", 2, 6)
]
for state, version, index in choices:
    falkner["portraits"].append(save_portrait("hgss-design-352", state, SHEETS / ("hgss-design-352-v" + str(version) + ".jpg"), index, version == 2))
RECORDS.append(falkner)

labels = {d["id"]: d["label"] for d in AUDIT["designs"]}
for start in range(0, len(RECORDS), 12):
    batch = RECORDS[start:start + 12]
    board = Image.new("RGB", (3 * 512, 4 * 414), "#e7ecf4")
    draw = ImageDraw.Draw(board)
    for local, record in enumerate(batch):
        source = SHEETS / (record["id"] + ("-v2.jpg" if record["id"] == "hgss-design-352" else "-v1.jpg"))
        image = Image.open(source).convert("RGB")
        image.thumbnail((508, 378))
        x, y = (local % 3) * 512, (local // 3) * 414
        board.paste(image, (x, y + 27))
        draw.text((x + 6, y + 5), str(start + local + 1) + " " + record["id"] + " " + labels[record["id"]], fill="black")
    board.save(REVIEW / ("sheets-" + str(start // 12 + 1).zfill(2) + ".jpg"), quality=94)

for start in range(0, len(RECORDS), 8):
    batch = RECORDS[start:start + 8]
    board = Image.new("RGB", (7 * 132, 8 * 176), "#e7ecf4")
    draw = ImageDraw.Draw(board)
    for local, record in enumerate(batch):
        y = local * 176
        draw.text((6, y + 3), record["id"] + " " + labels[record["id"]], fill="black")
        for index, portrait in enumerate(record["portraits"]):
            image = Image.open(portrait["path"])
            image.thumbnail((128, 144))
            board.paste(image, (index * 132, y + 22))
            draw.text((index * 132 + 2, y + 161), portrait["state"], fill="black")
    board.save(REVIEW / ("portraits-" + str(start // 8 + 1).zfill(2) + ".jpg"), quality=94)

print(json.dumps({"designs": RECORDS, "issues": ISSUES, "designCount": len(RECORDS), "portraitCount": sum(len(r["portraits"]) for r in RECORDS)}, ensure_ascii=False))

