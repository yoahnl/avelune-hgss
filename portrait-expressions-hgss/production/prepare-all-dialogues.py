import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser()
parser.add_argument("--offset", type=int, default=0)
parser.add_argument("--limit", type=int, default=1000)
args = parser.parse_args()
ROOT = Path(__file__).resolve().parent
GAME = ROOT.parent.parent / "jeu"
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
definitions = defaultdict(list)
for entry in entries(root["index"]["reference"], "catalogMetadata"):
    value = load(entry["reference"])["payload"]["value"]
    if value.get("field") in ["dialogues", "trainers"]:
        definitions[value["field"]].append(value["definition"])
characters = {entry["key"]["id"]: load(entry["reference"])["payload"]["value"] for entry in entries(root["index"]["reference"], "character")}
ledger = json.loads((ROOT / "production-ledger.json").read_text())
designs = {binding["characterId"]: binding["designId"] for binding in ledger["bindings"]}
audit = json.loads((ROOT.parent / "audit-inputs.json").read_text())
trainer_characters = defaultdict(set)
for character in audit["characters"]:
    for use in character.get("uses", []):
        if use.get("trainerId"):
            trainer_characters[use["trainerId"]].add(character["id"])
aliases = defaultdict(set)
explicit = {
    "Albert": "hgss-albert", "Orme": "hgss-orme", "Professeur Orme": "hgss-orme",
    "Silver": "hgss-silver", "Maman": "hgss-mere", "Mère": "hgss-mere",
    "Luth": "hgss-joueur", "Célesta": "hgss-joueuse", "Professeur Chen": "hgss-professeur-chen",
    "Chen": "hgss-professeur-chen", "M. Pokémon": "hgss-gentleman-m-pokemon",
    "Fargas": "hgss-ch7-personnage-233", "Hector": "hgss-ch7-personnage-353",
    "Infirmière": "hgss-infirmiere-centre", "Guide de l’Arène": "hgss-guide-arene",
    "Pêcheur à la Canne": "hgss-ch7-personnage-347", "Danseuse": "hgss-danseuse-kimono",
    "Lance": "hgss-ch7-personnage-294"
}
for alias, character in explicit.items():
    aliases[alias].add(character)
for trainer in definitions["trainers"]:
    aliases[trainer["name"]].update(trainer_characters.get(trainer["id"], set()))
    if trainer.get("characterId") in designs:
        aliases[trainer["name"]].add(trainer["characterId"])
for character in characters.values():
    if character["id"] in designs:
        aliases[character.get("name", "").split(" — ")[0]].add(character["id"])
owners = defaultdict(set)
for character in audit["characters"]:
    for use in character.get("uses", []):
        dialogue = use.get("dialogue") or {}
        for field in ["name", "displayName"]:
            label = use.get(field, "").split(" — ")[0]
            if label:
                aliases[label].add(character["id"])
        if dialogue.get("dialogueId"):
            owners[dialogue["dialogueId"]].add(character["id"])

def emotion(text):
    text = text.lower()
    rules = [
        ("enerve", r"grrr|imbécile|idiot|tais-toi|dégage|ravaler|tu vas (payer|le regretter)|aucune pitié|ne te mêle|hors de (ma|mon)"),
        ("surpris", r"\bhein\b|\bquoi[ !?]|incroyable|impossible|pas possible|ça alors|waouh|ouah"),
        ("inquiet", r"inqui[eè]t|\bpeur\b|danger|malade|souci|problème|disparu|blessé|triste|désolé|pauvre"),
        ("souriant", r"merci|bravo|félicit|bienvenue|heureux|contente?|\bravi\b|formidable|\bsuper\b|génial|excellent|amuse|bonjour|salut|coucou|ha ha|haha|hé hé"),
        ("serieux", r"combat|\bdéfi\b|vaincre|entra[iî]ne|puissance|\bforce\b|badge|mission|team rocket|victoire|prépare|important|attention")
    ]
    for state, pattern in rules:
        if re.search(pattern, text):
            return state
    return "perplexe" if "?" in text else "neutre"

def speech(line, include_plain=False):
    if line.strip() in {"---", "==="}:
        return None
    if line.lstrip().startswith(("->", "<<", "//", "#")):
        return None
    match = re.match(r"^([ \t]*)([^<>#:\n]{1,70}):\s*(.*)", line)
    if match or not include_plain or not line.strip():
        return match
    return re.match(r"^([ \t]*)()(.*)", line)

plans = []
unknown = Counter()
for definition in definitions["dialogues"][args.offset:args.offset + args.limit]:
    path = GAME / definition["relativePath"]
    if not path.exists():
        continue
    source = path.read_text()
    body = False
    speakers = set()
    for line in source.splitlines():
        if line.strip() == "---":
            body = True
        elif line.strip() == "===":
            body = False
        elif body and (match := speech(line)):
            speakers.add(match.group(2).strip())
    output = []
    additions = []
    owner = owners.get(definition["id"], set())
    has_known_speaker = any(speaker in aliases for speaker in speakers)
    body = False
    previous = ""
    last_spoken = None
    for line in source.splitlines(keepends=True):
        if line.strip() == "---":
            body = True
            last_spoken = None
        elif line.strip() == "===":
            body = False
        match = speech(line, include_plain=len(owner) == 1) if body else None
        if match and not previous.lstrip().startswith("<<portrait "):
            speaker = match.group(2).strip()
            candidates = aliases.get(speaker, set())
            character = explicit.get(speaker)
            if not character and len({designs.get(value) for value in candidates}) == 1 and candidates:
                character = sorted(candidates)[0]
            if not character and len(owner) == 1 and (len(speakers) <= 1 or not has_known_speaker or not speaker):
                character = next(iter(owner))
            if character in designs:
                state = emotion(match.group(3))
                if state == "neutre" and last_spoken and last_spoken[0] == character and not re.search(r"[.!?…][\"»’']?\s*$", last_spoken[2]):
                    state = last_spoken[1]
                output.append(match.group(1) + "<<portrait " + character + " " + state + ">>\n")
                additions.append({"speaker": speaker, "characterId": character, "state": state, "text": match.group(3)})
                last_spoken = (character, state, match.group(3))
            else:
                unknown[speaker] += 1
        output.append(line)
        if line.strip():
            previous = line
    if not additions:
        continue
    after = "".join(output)
    strip = lambda text: re.sub(r"^[ \t]*<<portrait [^\n]+>>\n", "", text, flags=re.M)
    if strip(after) != strip(source):
        raise ValueError("Dialogue source text changed: " + definition["id"])
    plans.append({"dialogueId": definition["id"], "path": str(path), "beforeSha256": hashlib.sha256(source.encode()).hexdigest(), "beforeSource": source, "source": after, "states": [item["state"] for item in additions], "additions": additions})
print(json.dumps({"plans": plans, "unknownSpeakers": unknown, "catalogRevision": head}, ensure_ascii=False))
