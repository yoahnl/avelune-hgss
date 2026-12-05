import collections
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT.parent / "atelier-local/references/heartgold-fr"
OUTPUT = ROOT / "production/references"
AUDIT = json.loads((ROOT / "audit-complet-hgss.json").read_text())
CURRENT = json.loads((ROOT / "audit-inputs.json").read_text())
MODULE_PATH = Path("/Users/karim/Project/avelune/avelune-converter/tools/source_units/nitro_materials.py")
SPEC = importlib.util.spec_from_file_location("nitro_materials", MODULE_PATH)
NITRO = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(NITRO)

BATTLE = {
    317: (0, 5), 319: (0, 6), 345: (0, 7), 346: (0, 8),
    318: (0, 9), 316: (0, 11), 333: (1, 0), 326: (1, 1),
    347: (1, 2), 344: (1, 5), 328: (1, 11), 329: (2, 0),
    323: (5, 11), 29: (7, 2), 341: (3, 1), 227: (5, 8),
    218: (5, 7), 229: (5, 9), 220: (6, 3), 387: (7, 1),
    232: (5, 6), 146: (5, 4), 338: (6, 2), 351: (4, 4),
    378: (5, 5), 324: (2, 3), 327: (2, 4), 348: (4, 2),
    342: (3, 9), 343: (3, 11), 225: (4, 10), 33: (4, 11),
    219: (6, 7), 377: (5, 10), 34: (5, 3), 40: (5, 2),
    63: (3, 0), 211: (13, 3), 221: (14, 1), 222: (14, 0)
}
EXTRA = {
    "hgss-design-guitariste": (4, 7),
    "hgss-design-prof": (6, 1),
    "hgss-design-jeune-couple-homme": (2, 2),
    "hgss-design-jeune-couple-femme": (2, 2)
}

def normalized_hash(image):
    rgba = image.convert("RGBA")
    box = rgba.getbbox()
    if box:
        rgba = rgba.crop(box)
    pixels = bytes(v for r, g, b, a in rgba.getdata() for v in ((r >> 3, g >> 3, b >> 3, 31) if a > 127 else (0, 0, 0, 0)))
    return hashlib.sha256(struct.pack("<II", *rgba.size) + pixels).hexdigest()

def decode(meta):
    raw = (REF / meta["binaryFile"]).read_bytes()
    start = struct.unpack_from("<I", raw, 16)[0]
    block = raw[start:]
    h = struct.unpack_from("<IHH3IHH4IHH2I", block, 8)
    palette_entry = NITRO.dictionary(block, h[14], 4)[0][0]
    palette_at = h[15] + (struct.unpack_from("<H", palette_entry)[0] << 3)
    palette_size = h[12] << 3
    palette = struct.unpack_from("<" + "H" * (palette_size // 2), block, palette_at)
    frames = []
    for entry, name in NITRO.dictionary(block, h[2], 8):
        offset, params, extra = struct.unpack("<HHI", entry)
        width, height = 8 << ((params >> 4) & 7), 8 << ((params >> 7) & 7)
        if ((params >> 10) & 7) != 3:
            raise ValueError("Unexpected texture format")
        data = block[h[4] + (offset << 3):h[4] + (offset << 3) + width * height // 2]
        pixels = []
        for i in range(width * height):
            index = (data[i // 2] >> (4 * (i % 2))) & 15
            colour = palette[index]
            r, g, b = (colour & 31), ((colour >> 5) & 31), ((colour >> 10) & 31)
            pixels.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 0 if index == 0 and params & 8192 else 255))
        image = Image.new("RGBA", (width, height))
        image.putdata(pixels)
        frames.append((name, image))
    return frames

def reference_canvas(image, size=640):
    image = image.convert("RGBA")
    box = image.getbbox()
    if box:
        image = image.crop(box)
    factor = max(1, min((size - 80) // image.width, (size - 80) // image.height))
    image = image.resize((image.width * factor, image.height * factor), Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (size, size), "white")
    canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2), image)
    return canvas

def clean_background(image):
    image = image.convert("RGBA")
    pixels = image.load()
    colour = collections.Counter(image.convert("RGB").getdata()).most_common(1)[0][0]
    queue = collections.deque([(x, 0) for x in range(image.width)] + [(x, image.height - 1) for x in range(image.width)] + [(0, y) for y in range(image.height)] + [(image.width - 1, y) for y in range(image.height)])
    seen = set()
    while queue:
        x, y = queue.popleft()
        if (x, y) in seen or x < 0 or y < 0 or x >= image.width or y >= image.height:
            continue
        seen.add((x, y))
        if pixels[x, y][:3] != colour:
            continue
        pixels[x, y] = (255, 255, 255, 0)
        queue.extend([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)])
    return image

for name in ["field", "battle", "vs"]:
    (OUTPUT / name).mkdir(parents=True, exist_ok=True)

sheet = Image.open(ROOT / "references/internet/hgss-trainers-front-user.png")
hashes = collections.defaultdict(list)
records = []
for design in AUDIT["designs"]:
    record = {"id": design["id"], "label": design["label"], "references": []}
    sprite_id = design.get("spriteIds", [None])[0]
    if design["kind"] == "field_design":
        meta = json.loads((REF / ("ressources/overworld_resource/a-0-8-1-" + str(design["textureMember"]) + ".json")).read_text())
        frames = decode(meta)
        frame = next((im for name, im in frames if name.endswith(".5")), frames[0][1])
        for name, im in frames:
            hashes[normalized_hash(im)].append({"designId": design["id"], "textureName": name})
        field_path = OUTPUT / "field" / (design["id"] + "-source.png")
        frame.save(field_path)
        field_reference = OUTPUT / "field" / (design["id"] + "-reference.png")
        reference_canvas(frame).save(field_reference)
        record["fieldSource"] = str(field_path)
        record["references"].append({"kind": "field", "path": str(field_reference), "nativeDimensions": list(frame.size)})
    battle_cell = BATTLE.get(sprite_id) if sprite_id is not None else EXTRA.get(design["id"])
    if battle_cell:
        row, column = battle_cell
        source = sheet.crop((1 + column * 81, 18 + row * 98, 81 + column * 81, 98 + row * 98))
        if design["id"].startswith("hgss-design-jeune-couple"):
            source = source.crop((16, 3, 36, 40)) if design["id"].endswith("homme") else source.crop((34, 12, 57, 46))
        clean = clean_background(source)
        path = OUTPUT / "battle" / (design["id"] + "-reference.png")
        reference_canvas(clean).save(path)
        record["references"].insert(0, {"kind": "battle", "path": str(path), "nativeDimensions": list(source.size), "sourceCell": [row, column]})
    for ref in design["references"]:
        if ref["kind"] == "official_artwork_mirror":
            artwork_path = ROOT / ref["localPath"]
            if sprite_id in [221, 222]:
                artwork = Image.open(artwork_path)
                artwork = artwork.crop((0, 0, 390, artwork.height)) if sprite_id == 221 else artwork.crop((410, 0, artwork.width, artwork.height))
                artwork_path = OUTPUT / "battle" / (design["id"] + "-artwork.png")
                artwork.save(artwork_path)
            record["references"].insert(0, {"kind": "artwork", "path": str(artwork_path)})
        if ref["kind"] == "official_game_vs_portrait":
            image = Image.open(ROOT / ref["localPath"])
            path = OUTPUT / "vs" / (design["id"] + "-reference.png")
            reference_canvas(clean_background(image)).save(path)
            record["references"].insert(0, {"kind": "vs", "path": str(path), "nativeDimensions": list(image.size)})
    records.append(record)

matches = []
for character in CURRENT["characters"]:
    atlas = Image.open(ROOT.parent / "jeu" / character["resolvedSprite"]["path"])
    rect = character["southIdle"]["frames"][0]["source"]
    frame = atlas.crop((rect["x"], rect["y"], rect["x"] + rect["width"], rect["y"] + rect["height"]))
    matches.append({"characterId": character["id"], "matches": hashes.get(normalized_hash(frame), [])})
board = Image.new("RGB", (8 * 180, ((len(records) + 7) // 8) * 204), "#edf0f6")
draw = ImageDraw.Draw(board)
for i, record in enumerate(records):
    field = next((ref for ref in record["references"] if ref["kind"] == "field"), record["references"][0])
    image = Image.open(field["path"]).convert("RGB")
    image.thumbnail((172, 168))
    x, y = (i % 8) * 180, (i // 8) * 204
    board.paste(image, (x + (180 - image.width) // 2, y))
    draw.text((x + 5, y + 171), str(i + 1) + " " + record["id"].replace("hgss-design-", ""), fill="black")
    draw.text((x + 5, y + 185), record["label"][:24], fill="black")
board.save(OUTPUT / "design-reference-board.png")
battle_records = [(record, next((ref for ref in record["references"] if ref["kind"] == "battle"), None)) for record in records]
battle_records = [(record, ref) for record, ref in battle_records if ref]
battle_board = Image.new("RGB", (7 * 180, ((len(battle_records) + 6) // 7) * 204), "#edf0f6")
battle_draw = ImageDraw.Draw(battle_board)
for i, (record, ref) in enumerate(battle_records):
    image = Image.open(ref["path"]).convert("RGB")
    image.thumbnail((172, 168))
    x, y = (i % 7) * 180, (i // 7) * 204
    battle_board.paste(image, (x + (180 - image.width) // 2, y))
    battle_draw.text((x + 5, y + 171), record["id"].replace("hgss-design-", ""), fill="black")
    battle_draw.text((x + 5, y + 185), record["label"][:24], fill="black")
battle_board.save(OUTPUT / "battle-reference-board.png")
print(json.dumps({"records": records, "characterMatches": matches, "boardPath": str(OUTPUT / "design-reference-board.png")}, ensure_ascii=False))

