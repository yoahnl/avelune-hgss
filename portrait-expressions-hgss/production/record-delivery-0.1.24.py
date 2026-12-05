import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parent
qa = Path('/Users/karim/Library/Caches/AveluneQA/hgss-portraits-0.1.24')
site = root.parents[1] / 'atelier-local/suivi'


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


validation = read(qa / 'integration-validation.json')
package = read(qa / 'package-verification.json')
update = read(qa / 'player-update-validation.json')
projection = read(qa / 'export-projection-measurement.json')
assert projection['packageFiles'] <= projection['limit']
assert projection['sourceHeadUnchanged'] and projection['libraryEntriesAllLocal']
release = read(qa / 'github-release-receipt.json')
asset = next(item for item in release['assets'] if item['name'].endswith('.avelunegame'))
assert asset['size'] == package['sizeBytes']
assert asset['digest'] == 'sha256:' + package['sha256']
assert update['toVersion'] == '0.1.24' and update['savedStateRestored']
assert (package['updatedPortraitDialoguesInArchive'], package['updatedPortraitLinesInArchive']) == (246, 538)
now = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
ledger = read(root / 'production-ledger.json')
bound = {item['designId'] for item in ledger['bindings']}
selected = read(root / 'selected-portraits.json')
ledger['status'] = 'all_portraits_integrated_and_exported_0.1.24'
ledger['progress'].update(importedNewUniqueFiles=751, importedSelectedUniqueFiles=756, readyDesigns=108, completeDesigns=108, readyPortraits=756, designsUnderReview=0, remainingPortraits=0, remainingRepairRequests=0, dialogueWave2Prepared=0, dialogueWave2Applied=80, pendingSeparatorCleanup=0, pendingOrmeSmileReplacement=False, actualPortraitDialogues=package['compiledPortraitDialoguesInArchive'], actualPortraitLines=package['compiledPortraitLinesInArchive'])
ledger['delivery'] = {'version': '0.1.24', 'sha256': package['sha256'], 'bytes': package['sizeBytes'], 'releaseUrl': release['html_url'], 'downloadUrl': asset['browser_download_url'], 'boundCharacters': 54, 'boundDesigns': len(bound), 'libraryOnlyDesigns': 108 - len(bound), 'physicalDeviceVerified': False}
for design in ledger['designs']:
    design['status'] = 'integrated_seven_expressions' if design['id'] in bound else 'portrait_library_admitted'
    design['files'] = [row for row in selected if row['designId'] == design['id']]
write(root / 'production-ledger.json', ledger)
checkpoint = read(root / 'coordination-checkpoint.json')
checkpoint.update(status='integration_and_export_0.1.24_complete', requestedGameVersion='0.1.24', pendingSeparatorCleanup=None, nextDialogueManifest=None, nextOrmeSmileManifest=None, nextImportManifest=None, catalogReservedForPortraitExport=False)
write(root / 'coordination-checkpoint.json', checkpoint)
html_path = root / 'galerie-production.html'
html = html_path.read_text()
match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
gallery = json.loads(match.group(1))
gallery['progress'].update(importedNewFiles=751, importedSelectedFiles=756, dialoguesApplied=246, annotatedSpokenLines=538)
gallery['notes'] = ['Les 756 portraits sont intégrés à la bibliothèque du projet et au paquet 0.1.24.', '54 personnages existants utilisent leurs sept expressions, soit 378 associations. Les 56 autres designs sont disponibles en bibliothèque pour les futurs personnages, sans placement ajouté sur les cartes.', 'Ce lot enrichit 246 dialogues et 538 répliques ; le texte parlé est conservé. L’archive contient au total 286 dialogues et 710 répliques avec portrait, en incluant le contenu déjà présent.', 'Les nouvelles séries de Chen et du Policier et le sourire recadré d’Orme sont inclus.']
for design in gallery['designs']:
    design['status'] = 'integrated' if design['id'] in bound else 'library'
    for file in design['files']:
        file['imported'] = True
        file.pop('underReview', None)
html = html[:match.start(1)] + json.dumps(gallery, ensure_ascii=False) + html[match.end(1):]
html = html.replace('156 dialogues</strong><span>première vague appliquée', '246 dialogues</strong><span>538 répliques avec portrait')
html = html.replace('ready:"Prêt · import en attente",', 'ready:"Prêt · import en attente",library:"Bibliothèque · futur personnage",')
html = html.replace('<option value="repair">', '<option value="library">Bibliothèque des futurs personnages</option><option value="repair">')
html_path.write_text(html)
pack_path = root / 'hgss-108-designs-756-portraits-v1.zip'
write(root / 'pack-build-receipt.json', {'path': str(pack_path), 'bytes': pack_path.stat().st_size, 'sha256': hashlib.file_digest(pack_path.open('rb'), 'sha256').hexdigest(), 'pngFiles': 756, 'designs': 108, 'chenPoliceRevision': 'accepted-v12', 'crcPassed': True, 'allArchivedHashesMatch': True})

for name in ['export-receipt.json', 'github-release-receipt.json', 'package-verification.json']:
    shutil.copy2(qa / name, site / name)
download = read(site / 'data/download.json')
download.update(status='available', available=True, title='Pokémon HeartGold 0.1.24 — Expressions des personnages', version='0.1.24', url=asset['browser_download_url'], filename=asset['name'], sizeBytes=package['sizeBytes'], sha256=package['sha256'], reason=None, scope='Préversion de test avec les portraits expressifs et l’instantané du projet figé le 28 novembre 2026 avant la vague suivante de cartes Johto.', instructions=['Télécharger le paquet 0.1.24.', 'Ouvrir le fichier dans une version compatible d’Avelune Player.'], exportedAt=now, releaseUrl=release['html_url'], contentNotice='Cette version contient les 108 designs de portraits HGSS (756 PNG), dont les nouvelles séries de Chen et du Policier. Les 54 personnages existants disposent de sept expressions ; les autres designs sont en bibliothèque pour la suite. Ce lot enrichit 246 dialogues et 538 répliques avec portrait. L’archive compte au total 286 dialogues et 710 répliques illustrées, avec le contenu déjà présent. Le paquet contient les 131 cartes de l’instantané figé avant l’intégration de la vague suivante de cartes Johto. Les 44 cartes de cette nouvelle vague sont exclues de la 0.1.24, même si leur intégration progresse ensuite dans le projet éditable.', requiredCapabilities=package['compatibility']['requiredCapabilities'], playerRequirement='Utiliser Avelune Player avec les capacités du paquet, notamment map3d.dialogue-portraits@1 et catalog.partitioned@2. Installation, chargement et lecture d’une sauvegarde de test après mise à jour depuis 0.1.22-dev.alpha contrôlés par les services Player sur macOS ; essai interactif sur appareil physique non réalisé.')
write(site / 'data/download.json', download)
description = 'Bibliothèque complète hors Zone de Combat : 108 designs, sept expressions et 756 PNG, dont énervé. Les 54 personnages présents ont 378 associations validées par le résolveur du moteur. Ce lot enrichit 246 dialogues et 538 répliques avec portrait, sans changement du texte parlé. L’archive compte au total 286 dialogues et 710 répliques illustrées, avec le contenu déjà présent. Chen et le Policier utilisent les versions corrigées acceptées par Yoahn ; le sourire d’Orme est recadré. Le paquet 0.1.24 contient les 756 images et les 538 lignes compilées ; son empreinte locale correspond à GitHub. La mise à jour depuis 0.1.22-dev.alpha conserve une sauvegarde valide et recharge sa carte via les services Player. Après un crash du harnais Flutter survenu après activation, la reprise et les portraits ont été revérifiés avec succès dans un processus neuf. Les aperçus de dialogue isolés passent en téléphone et paysage ; parcours interactif natif, appareil physique et acceptation artistique globale restent distincts. La 0.1.24 précède l’intégration des 44 cartes de la vague Johto suivante et n’en contient aucune.'
proof = {'version': '0.1.24', 'date': now, 'scope': 'HGSS Johto et Kanto, événements inclus, Zone de Combat exclue', 'designs': 108, 'portraits': 756, 'expressions': ledger['expressions'], 'boundCharacters': 54, 'boundDesigns': len(bound), 'portraitBindings': 378, 'libraryOnlyDesigns': 108 - len(bound), 'updatedPortraitDialogues': 246, 'updatedPortraitLines': 538, 'compiledPortraitDialogues': package['compiledPortraitDialoguesInArchive'], 'compiledPortraitLines': package['compiledPortraitLinesInArchive'], 'spokenTextPreserved': True, 'packageSha256': package['sha256'], 'sizeBytes': package['sizeBytes'], 'githubDigest': asset['digest'], 'releaseUrl': release['html_url'], 'updateFrom': update['fromVersion'], 'saveChecksumPreserved': update['saveChecksumPreserved'], 'savedStateRestored': update['savedStateRestored'], 'widgetViewports': ['390x844', '1280x720'], 'widgetCases': 8, 'nativeInteractiveSessionVerified': False, 'physicalDeviceVerified': False, 'transitionHarnessCrashedAfterActivation': update.get('transitionHarnessCrashedAfterActivation', False), 'resumeVerifiedInFreshProcess': update.get('verificationAfterFreshProcess', False), 'newMapWaveIncluded': False, 'snapshotMapCount': 131, 'packageContentFiles': projection['packageFiles'], 'catalogBytes': projection['catalogBytes'], 'exportLimitsUnchanged': True, 'editorSourcePreserved': True, 'description': description}
write(site / 'preuves/portraits-expressions-0.1.24.json', proof)
journal = read(site / 'data/journal.json')
journal['updatedAt'] = now
journal['entries'].insert(0, {'date': '2026-11-28', 'title': 'Version 0.1.24 · portraits et expressions', 'status': 'Intégré · paquet exporté et vérifié · essai appareil en attente', 'description': description, 'evidence': [{'path': 'suivi/preuves/portraits-expressions-0.1.24.json', 'label': '756 portraits, 538 lignes compilées, empreinte et mise à jour Player'}]})
journal['decisions'].insert(0, {'title': 'Expressions HGSS · périmètre et intégration', 'description': 'Johto et Kanto complets, événements inclus et Zone de Combat exclue. Sept expressions par design, dont énervé. Réutilisation d’un même portrait pour les PNJ partageant le même design. Les 56 designs sans personnage présent restent disponibles en bibliothèque ; aucun placement de PNJ ajouté.'})
for character, state, width, caption in [('hgss-professeur-chen', 'neutre', 390, 'Chen · aperçu de dialogue au format téléphone'), ('hgss-policier', 'enerve', 1280, 'Policier énervé · aperçu de dialogue en paysage')]:
    filename = f'{character}-{state}-{width}.png'
    target = site / 'assets/captures/portraits' / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(qa / filename, target)
    journal['captures'].insert(0, {'path': 'assets/captures/portraits/' + filename, 'caption': caption, 'note': 'Rendu isolé du composant de dialogue Player avec le portrait résolu depuis le jeu. Fond de contrôle uni ; ce n’est pas une capture de partie ni une validation sur appareil.'})
write(site / 'data/journal.json', journal)
editorial = read(site / 'data/editorial.json')
editorial['updatedAt'] = now
editorial['scopeNotes'].insert(0, '28 novembre — Export 0.1.24 avec 756 portraits et 538 répliques illustrées dans 246 dialogues. Ce paquet prend un nouvel instantané du projet, après les retouches précédemment décrites comme postérieures au téléchargement 0.1.22. L’instantané contient 131 cartes ; les 44 cartes de la vague Johto suivante restent exclues de ce paquet. Les preuves ne certifient pas un parcours interactif sur appareil.')
write(site / 'data/editorial.json', editorial)
print(json.dumps({'version': '0.1.24', 'portraits': 756, 'dialogues': 246, 'lines': 538, 'release': release['html_url'], 'sha256': package['sha256']}))
