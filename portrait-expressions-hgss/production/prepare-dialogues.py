import hashlib
import json
from pathlib import Path
import re

GAME = Path("/Users/karim/Project/avelune/avelune-hgss/jeu")
CATALOG = GAME / "catalog"
CACHE = {}

def load(reference):
    key = reference["sha256"]
    if key not in CACHE:
        CACHE[key] = json.loads((CATALOG / "objects" / (key + ".json")).read_text())
    return CACHE[key]

def entries(reference, kind):
    node = load(reference)
    if node["type"] == "leaf":
        yield from (entry for entry in node["entries"] if entry["key"]["kind"] == kind)
    else:
        for child in node["children"]:
            if child["first"]["kind"] <= kind <= child["last"]["kind"]:
                yield from entries(child["reference"], kind)

head = json.loads((CATALOG / "HEAD.json").read_text())
root = load(head["root"])
definitions = []
for entry in entries(root["index"]["reference"], "catalogMetadata"):
    if '"dialogues"' in entry["key"]["id"]:
        definitions.append(load(entry["reference"])["payload"]["value"]["definition"])

ALBERT = {
    "badge-effets.yarn": ["neutre", "neutre", "serieux", "souriant"],
    "victoire-20.yarn": ["surpris", "inquiet", "serieux", "serieux", "souriant", "souriant"],
    "defi-20.yarn": ["serieux", "serieux", "enerve", "enerve", "serieux"],
    "ct-explication-20.yarn": ["neutre", "neutre", "serieux", "neutre", "souriant", "neutre", "souriant", "perplexe"],
    "apres-20.yarn": ["neutre", "neutre", "perplexe", "serieux", "souriant"]
}
OTHERS = {
    "revisite-dresseur-206-0.yarn": ("Gerry", "hgss-habitante-maison-ouest", ["souriant"]),
    "revisite-dresseur-206-1.yarn": ("Gerry", "hgss-habitante-maison-ouest", ["surpris"]),
    "revisite-dresseur-206-2.yarn": ("Gerry", "hgss-habitante-maison-ouest", ["serieux"]),
    "revisite-dresseur-363-0.yarn": ("Emma", "hgss-habitante-maison-ouest", ["souriant", "souriant"]),
    "revisite-dresseur-363-1.yarn": ("Emma", "hgss-habitante-maison-ouest", ["perplexe"]),
    "revisite-dresseur-363-2.yarn": ("Emma", "hgss-habitante-maison-ouest", ["perplexe", "surpris"]),
    "73-11.yarn": ("Promeneuse — toitures", "hgss-promeneuse-mauville", ["souriant", "neutre", "neutre", "souriant"]),
    "parole-169-5-6.yarn": ("Voyageur", "hgss-habitante-maison-ouest", ["perplexe", "perplexe"])
}
plans = []
for definition in definitions:
    path = GAME / definition["relativePath"]
    if not path.is_file():
        continue
    source = path.read_text()
    if re.search(r"^Albert:", source, re.M):
        selected = ("Albert", "hgss-albert", ALBERT[path.name])
    elif path.name in OTHERS:
        selected = OTHERS[path.name]
    else:
        continue
    speaker, character, states = selected
    lines = source.splitlines(keepends=True)
    output = []
    index = 0
    for line in lines:
        if line.startswith(speaker + ":"):
            state = states[index]
            output.append("<<portrait " + character + " " + state + ">>\n")
            index += 1
        output.append(line)
    if index != len(states):
        raise ValueError("Unexpected dialogue line count: " + definition["id"])
    after = "".join(output)
    stripped = re.sub(r"^<<portrait [^\n]+>>\n", "", after, flags=re.M)
    if stripped != source:
        raise ValueError("Dialogue text changed")
    plans.append({
        "dialogueId": definition["id"], "path": str(path), "characterId": character,
        "beforeSha256": hashlib.sha256(source.encode()).hexdigest(),
        "beforeSource": source, "source": after, "states": states
    })
print(json.dumps(plans, ensure_ascii=False))

