import hashlib
import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
qa = Path('/Users/karim/Library/Caches/AveluneQA/hgss-portraits-0.1.24')
package = Path('/Users/karim/Desktop/Pokemon.HeartGold.-.0.1.24.-.Expressions.avelunegame')
selected = json.loads((root / 'selected-portraits.json').read_text())
updated_dialogue_ids = set()
for plan_name in ['approved-dialogue-plan.json', 'corrected-all-dialogue-plan.json', 'dialogue-wave-2-prepared.json', 'dialogue-separator-cleanup.json']:
    updated_dialogue_ids.update(row['dialogueId'] for row in json.loads((root / plan_name).read_text()))
expected = {hashlib.sha256(Path(row['path']).read_bytes()).hexdigest(): row for row in selected}
with zipfile.ZipFile(package) as archive:
    names = set(archive.namelist())
    manifest_path = next(name for name in ['game-manifest.json', 'manifest.json'] if name in names)
    manifest = json.loads(archive.read(manifest_path))
    assets = json.loads(archive.read('project/assets/.pokemap-assets.json'))
    found = set()
    for record in assets['records']:
        if 'portrait' not in record['logicalPath'] and 'dialogue-portrait' not in record['tags']:
            continue
        digest = record['artifact']['digest'].removeprefix('sha256:')
        path = 'project/assets/.pokemap-store/' + digest + '.blob'
        if path not in names:
            raise ValueError('Missing portable portrait: ' + record['id'])
        found.add(hashlib.sha256(archive.read(path)).hexdigest())
    missing = set(expected) - found
    if missing:
        raise ValueError('Missing selected portraits: ' + str([expected[key] for key in missing]))
    if manifest['gameVersion'] != '0.1.24' or manifest['gameId'] != 'private.hgss.bourg-geon':
        raise ValueError('Unexpected exported game identity')
    def portrait_lines(value):
        if isinstance(value, dict):
            return int(value.get('kind') == 'line' and value.get('portraitStateId') is not None) + sum(portrait_lines(item) for item in value.values())
        if isinstance(value, list):
            return sum(portrait_lines(item) for item in value)
        return 0

    directives = 0
    sources = 0
    updated_sources = 0
    updated_directives = 0
    for name in names:
        if name.startswith('project/dialogues/') and name.endswith('.json'):
            count = portrait_lines(json.loads(archive.read(name)))
            if count:
                sources += 1
                directives += count
                if Path(name).stem in updated_dialogue_ids:
                    updated_sources += 1
                    updated_directives += count
    if (updated_sources, updated_directives) != (246, 538):
        raise ValueError('Unexpected updated dialogue coverage: ' + str((updated_sources, updated_directives)))
    result = {'gameId': manifest['gameId'], 'version': manifest['gameVersion'], 'sizeBytes': package.stat().st_size, 'sha256': hashlib.file_digest(package.open('rb'), 'sha256').hexdigest(), 'fileCount': len(names), 'selectedPortraitsPresent': len(expected), 'designs': len({row['designId'] for row in selected}), 'compatibility': manifest['compatibility'], 'compiledPortraitDialoguesInArchive': sources, 'compiledPortraitLinesInArchive': directives, 'updatedPortraitDialoguesInArchive': updated_sources, 'updatedPortraitLinesInArchive': updated_directives, 'manifest': manifest}
(qa / 'package-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'manifest'}))
