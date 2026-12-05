import hashlib
import json
import os
import zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps

root = Path(__file__).resolve().parent
rows = json.loads((root / "selected-portraits.json").read_text())
audit = json.loads((root.parent / "audit-complet-hgss.json").read_text())
states = ["neutre", "souriant", "surpris", "inquiet", "serieux", "perplexe", "enerve"]
groups = defaultdict(list)
files = []
for row in rows:
    path = Path(row["path"])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with Image.open(path) as image:
        image.load()
        if image.size != (340, 384):
            raise ValueError("Invalid dimensions: " + str(path))
        ys, xs = np.where(np.asarray(image.convert("RGB")).min(2) < 235)
        if not len(xs) or ys.min() == 0:
            raise ValueError("Empty image or upper-edge contact: " + str(path))
    groups[row["designId"]].append((row["state"], digest))
    files.append({"designId": row["designId"], "state": row["state"], "path": "portraits/" + row["designId"] + "/" + row["state"] + ".png", "sha256": digest, "dimensions": [340, 384]})
if len(rows) != 756 or set(groups) != {item["id"] for item in audit["designs"]}:
    raise ValueError("The pack does not cover all 108 designs")
for design, values in groups.items():
    if len(values) != 7 or {value[0] for value in values} != set(states) or len({value[1] for value in values}) != 7:
        raise ValueError("Invalid expression coverage: " + design)
manifest = {"schema": "avelune.hgss.portrait_pack.v1", "scope": "HGSS complet : Johto et Kanto, événements inclus, Zone de Combat exclue", "designCount": 108, "portraitCount": 756, "states": states, "files": files, "designs": [{"id": item["id"], "label": item["label"]} for item in audit["designs"]]}
output = root / "hgss-108-designs-756-portraits-v1.zip"
staging = output.with_suffix(".building.zip")
with zipfile.ZipFile(staging, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for row, entry in zip(rows, files):
        archive.write(row["path"], entry["path"])
    archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    archive.writestr("references.json", json.dumps([{"id": item["id"], "label": item["label"], "references": item["references"]} for item in audit["designs"]], ensure_ascii=False, indent=2))
with zipfile.ZipFile(staging) as archive:
    if archive.testzip():
        raise ValueError("Invalid ZIP CRC")
    for entry in files:
        if hashlib.sha256(archive.read(entry["path"])).hexdigest() != entry["sha256"]:
            raise ValueError("Invalid archived bytes: " + entry["path"])
os.replace(staging, output)
preview_ids = ["229", "218", "34", "223", "357", "330", "328", "351", "371", "372", "366", "325"]
labels = {item["id"]: item["label"] for item in audit["designs"]}
preview = Image.new("RGB", (1330, len(preview_ids) * 205), "#e7ece7")
draw = ImageDraw.Draw(preview)
for row, number in enumerate(preview_ids):
    design = "hgss-design-" + number
    y = row * 205
    draw.text((12, y + 10), labels[design], fill="#183a2b")
    for column, state in enumerate(states):
        image = ImageOps.contain(Image.open(root / "approved/portraits" / design / (state + ".png")).convert("RGB"), (170, 155))
        x = column * 190 + 10
        preview.paste(image, (x + (170 - image.width) // 2, y + 25))
        draw.text((x + 6, y + 187), state, fill="#445c4e")
preview.save(root / "corrections-finales-apercu.jpg", quality=94)
print(json.dumps({"path": str(output), "bytes": output.stat().st_size, "pngFiles": len(files), "designs": len(groups), "dimensions": [340, 384], "crcPassed": True, "allArchivedHashesMatch": True, "failures": []}))
