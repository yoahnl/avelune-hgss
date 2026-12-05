from collections import Counter, deque
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SHEET = Image.open(ROOT.parent / "references/internet/hgss-trainers-front-user.png").convert("RGBA")
CELLS = {"218": (5, 7), "328": (1, 11), "40": (5, 2)}
OUTPUT = ROOT / "references/corrected"
OUTPUT.mkdir(parents=True, exist_ok=True)
BOARD = Image.new("RGB", (1280, 680), "white")
DRAW = ImageDraw.Draw(BOARD)

for index, (design, (row, column)) in enumerate(CELLS.items()):
    source = SHEET.crop((1 + column * 81, 18 + row * 98, 81 + column * 81, 98 + row * 98))
    pixels = source.load()
    background = Counter(source.convert("RGB").getdata()).most_common(1)[0][0]
    queue = deque([(x, 0) for x in range(80)] + [(x, 79) for x in range(80)] + [(0, y) for y in range(80)] + [(79, y) for y in range(80)])
    seen = set()
    while queue:
        x, y = queue.popleft()
        if (x, y) in seen or x < 0 or y < 0 or x >= 80 or y >= 80:
            continue
        seen.add((x, y))
        if pixels[x, y][:3] != background:
            continue
        pixels[x, y] = (255, 255, 255, 0)
        queue.extend([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)])
    source = source.crop(source.getbbox())
    scale = min(560 // source.width, 560 // source.height)
    source = source.resize((source.width * scale, source.height * scale), Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (640, 640), "white")
    canvas.paste(source, ((640 - source.width) // 2, (640 - source.height) // 2), source)
    canvas.save(OUTPUT / ("hgss-design-" + design + "-reference.png"))
    BOARD.paste(canvas.resize((320, 320)), (index * 320, 20))
    DRAW.text((index * 320 + 10, 3), design + " row " + str(row) + " col " + str(column), fill="black")
    field = ROOT / ("references/field/hgss-design-" + design + "-reference.png")
    if field.exists():
        BOARD.paste(Image.open(field).resize((320, 320)), (index * 320, 360))

BOARD.save(OUTPUT / "corrections-review.png")
