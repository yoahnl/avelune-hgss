import hashlib
import json
import re
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent


def read(name):
    return json.loads((root / name).read_text())


def write(name, value):
    (root / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


review = read("chen-police-v12-review-portraits.json")
accepted = {}
for item in review["files"]:
    source = Path(item["path"])
    target = root / "approved/portraits" / item["designId"] / (item["state"] + ".png")
    if hashlib.sha256(source.read_bytes()).hexdigest() != item["sha256"]:
        raise ValueError(str(source))
    archive = root / "superseded/chen-police-before-v12" / item["designId"] / target.name
    if target.read_bytes() != source.read_bytes():
        archive.parent.mkdir(parents=True, exist_ok=True)
        if not archive.exists():
            shutil.copy2(target, archive)
        shutil.copy2(source, target)
    row = dict(item, path=str(target), status="accepted_for_game_integration", reviewPath=str(source))
    accepted[item["designId"], item["state"]] = row
    item["status"] = "accepted_for_game_integration"

for name in ["selected-portraits.json", "retry-portraits.json", "corrected-eleven-portraits.json"]:
    rows = read(name)
    rows = [accepted.get((row["designId"], row["state"]), row) for row in rows]
    write(name, rows)

rows = read("import-final-bound-v1-prepared.json")
rows = [row for row in rows if row["designId"] not in {"hgss-design-34", "hgss-design-366"}]
rows.extend(accepted.values())
assert len(rows) == 42
write("import-final-bound-v1-prepared.json", rows)

sheets = read("selected-retry-sheets.json")
for sheet in sheets:
    if sheet["id"] in {"hgss-design-34", "hgss-design-366"}:
        sheet.update(model="picsart-flux-2-klein", status="accepted_for_game_integration", sourcePath=str(root / "reviews/chen-police-v12/sept-expressions.jpg"), acceptedManifest="chen-police-v12-review-portraits.json")
write("selected-retry-sheets.json", sheets)
write("chen-police-v12-review-portraits.json", review)

ledger = read("production-ledger.json")
ledger["status"] = "all_designs_accepted_integration_pending_map_handover"
ledger["progress"].update(completeDesigns=108, readyDesigns=108, designsUnderReview=0, readyPortraits=756, revisedPortraitsAwaitingReview=0, remainingRepairRequests=0)
ledger["retryProduction"].update(completeDesigns=108, allDesignsReady=True, status="complete")
ledger["chenPoliceAcceptance"] = {"userRequest": "Bah écoute, let's go, intégrer tout ça dans le jeu.", "manifest": "chen-police-v12-review-portraits.json", "portraits": 14, "additionalCredits": 0}
for design in ledger["designs"]:
    if design["id"] in {"hgss-design-34", "hgss-design-366"}:
        design["status"] = "accepted_for_game_integration"
        design["files"] = [row for row in accepted.values() if row["designId"] == design["id"]]
write("production-ledger.json", ledger)

hold = read("chen-police-user-review-hold.json")
hold.update(status="resolved_user_accepted_v12", gameImportsHeld=False, newDirectionApprovalPending=False, acceptance=ledger["chenPoliceAcceptance"])
write("chen-police-user-review-hold.json", hold)

checkpoint = read("coordination-checkpoint.json")
checkpoint.update(status="all_designs_accepted_catalog_reserved_for_maps", imageDesignsReady=108, nextImportFiles=42, heldDesignIds=[], revisedPortraitsAccepted=14, requestedGameVersion="0.1.24")
write("coordination-checkpoint.json", checkpoint)

path = root / "galerie-production.html"
html = path.read_text()
match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
gallery = json.loads(match.group(1))
gallery["progress"].update(readyDesigns=108, designsUnderReview=0, retainedPortraits=756, candidatePortraits=0)
gallery["notes"] = ["Les 108 designs et leurs 756 portraits sont retenus pour l’intégration dans la version 0.1.24.", "Chen et le Policier utilisent les nouvelles séries de sept expressions acceptées par Yoahn.", "Le catalogue reste réservé à la session des cartes jusqu’au passage de relais explicite."]
for design in gallery["designs"]:
    if design["id"] in {"hgss-design-34", "hgss-design-366"}:
        design["status"] = "ready"
        for row in design["files"]:
            row.pop("underReview", None)
html = html[:match.start(1)] + json.dumps(gallery, ensure_ascii=False) + html[match.end(1):]
html = html.replace("Chen et Policier · nouvelles versions en revue", "108 designs retenus · intégration 0.1.24")
html = html.replace("106 / 108", "108 / 108").replace("742 / 756", "756 / 756")
path.write_text(html)
print(json.dumps({"acceptedDesigns": 2, "acceptedPortraits": len(accepted), "selectedPortraits": len(read("selected-portraits.json")), "remainingBoundImports": len(rows)}))
