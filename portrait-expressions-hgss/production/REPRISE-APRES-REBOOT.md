# Portraits HGSS — Chen et Policier en revue, intégration en attente

État courant : 28 novembre 2026. Yoahn a demandé de reprendre Chen et le Policier. Les anciennes versions de ces deux designs sont bloquées à l’import. Leurs 14 nouveaux portraits sont préparés dans reviews/chen-police-v12 et attendent son retour visuel. Les 106 autres designs restent retenus. Le ZIP précédent conserve les 756 images de la version antérieure ; ne pas le présenter comme intégrant cette révision.

chen-police-user-review-hold.json et chen-police-v12-review-portraits.json décrivent cette révision. Les comparatifs sont reviews/chen-police-v12/comparaison.jpg et reviews/chen-police-v12/sept-expressions.jpg. Aucun ancien PNG sélectionné n’a été écrasé. Les nouveaux PNG mesurent 340 × 384 et couvrent les sept états de chacun des deux personnages. Coût de cette révision : 0 crédit ; solde vérifié inchangé à 380. Après le retour de Yoahn, remplacer uniquement les séries acceptées, mettre à jour les manifestes, reconstruire le pack et rétablir leurs imports.

La référence de combat antérieure du Policier était fausse. La source HGSS correcte et l’artwork officiel utilisé pour le visage de Chen sont enregistrés dans reference-identity-corrections.json. Chen reprend les sourcils noirs épais, les yeux et la coiffure de l’artwork RFVF, avec la tenue du sprite HGSS. Le Policier conserve le vrai uniforme HGSS, la casquette à visière noire et l’étoile dorée.

Le périmètre est Johto et Kanto complets, événements inclus, sans la Zone de Combat. Les états sont neutre, souriant, surpris, inquiet, serieux, perplexe et enerve.

## Coordination obligatoire

La session des cartes 01a21cee-c56f-78d1-af44-02590acf6ed8 maintient explicitement son créneau sans écriture dans jeu/. Son dernier message annonce une nouvelle tentative d’import avec les caches du chargeur canonique et demande d’attendre son signal de libération. Aucune écriture dans jeu/ pendant la dernière passe de production des images. Ne pas importer les portraits ni modifier les dialogues avant sa notification de fin.

Le suivi courant est production-ledger.json et coordination-checkpoint.json. pause-checkpoint.json est historique et ne décrit plus le travail restant.

## Livraison des images

- selected-portraits.json : sélection complète et canonique pour les 756 PNG locaux.
- galerie-production.html : galerie filtrable des 108 designs, sept expressions par design.
- hgss-108-designs-756-portraits-v1.zip : pack complet, manifeste des empreintes et références inclus.
- corrections-finales-apercu.jpg : aperçu des onze designs corrigés et de l’Habitante récupérée.
- corrected-eleven-portraits.json : les 77 portraits des onze corrections demandées.
- retry-portraits.json : 736 nouveaux portraits sélectionnés dans cette production.
- approved-portraits.json : les 14 portraits de l’étape initiale.
- reused-portraits.json : six copies historiques d’Orme. Le sourire de cette copie historique est invalide ; utiliser celui de recut-existing-portraits.json, qui est déjà substitué dans selected-portraits.json.
- approved/portraits et approved/reused contiennent les fichiers retenus. Les anciennes images de production/portraits et superseded sont des essais exclus.

Les onze corrections sont terminées : Motard 229, Pillard 218, Policier 34, Ariane 223, Jasmine 357, Guide 330, Pokéfan 328, Kinésiste 351, Erika 371, Jeannine 372 et Chen 366. L’Habitante 325 a également été récupérée gratuitement pour compléter les 108 designs.

Ariane et le Pillard utilisent finalement sept portraits individuels sans cadre, générés avec les références d’origine et un visage de travail. Leur groupe de sources est décrit dans retry-batch-ariane-individual.json et retry-batch-pillard-individual.json ; les manifests de découpe sont cut-ariane-individual.json et cut-pillard-individual.json.

La planche combinée combined-final-corrections-v6.jpg mélangeait les identités et a été rejetée. Aucune de ses images ne fait partie de la sélection. Les planches gratuites ont parfois des titres incorrects et des états inversés : les cellules retenues sont affectées selon leur expression réelle dans selected-retry-sheets.json. Le Pokéfan comporte quatre rangées ; ses limites explicites sont conservées dans ce manifeste. Les titres et cadres ont été retirés des images destinées au jeu.

## Crédit

Solde vérifié après la passe : 380 crédits. Dépense totale Picsart : 120 crédits. Cette dernière passe a consommé les 11 crédits annoncés et autorisés par Yoahn, puis des reprises à 0 crédit. La proposition d’un plafond à 125 n’a plus besoin d’être validée pour cette production terminée. Ne pas en déduire un budget pour de nouvelles variantes.

correction-batch-consent.json conserve la demande de Yoahn et le devis de 11 crédits. correction-pass-completion.json récapitule la livraison. generation-quality-rejections.json conserve les essais refusés ou écartés.

## Intégration restante

Avant toute mutation, attendre la libération du catalogue par la session des cartes. Lire ensuite les README et AGENTS applicables, vérifier main et préserver les travaux concurrents. Ne jamais éditer directement les JSON du projet : utiliser les aides d’authoring canoniques et leurs vérifications de révision.

Les vagues 1 à 4 ont importé 302 nouveaux PNG uniques ; avec les 14 initiaux, cela fait 316 nouveaux fichiers importés. La vague 4 a terminé ses 91 opérations avec un code de sortie 0. Son journal individuel n’archive que les 36 premières opérations, car la dernière sortie PTY a été tronquée ; import-wave-4-completion.json atteste sa fin. Vérifier les liens et octets dans le catalogue stable sans réimporter ces fichiers.

Les fichiers prêts pour les personnages déjà liés sont :
- import-final-bound-v1-prepared.json : 28 PNG pour quatre designs, à importer avec asset-version v1. Les 14 anciens portraits de Chen et du Policier ont été retirés de ce manifeste et conservés dans import-held-for-user-review.json.
- import-orme-smile-v2-prepared.json : un sourire redécoupé, à importer avec asset-version v2.
- Les designs restants sont également prêts dans le pack pour les futures définitions du HGSS complet. Relire les personnages ajoutés par les cartes pour établir leurs liens plutôt que de créer des PNJ de carte.

La première vague de 156 dialogues a été appliquée : 60 avant redémarrage et 96 après. Le délai de 1200 ms entre mutations respecte la limite de 60 opérations par minute.
- dialogue-separator-cleanup.json prépare le retrait de 30 indications inutiles placées devant des séparateurs. Le texte prononcé ne change pas.
- corrected-all-dialogue-plan.json couvre les 236 sources préparées et 496 nouvelles vraies répliques annotées.
- dialogue-wave-2-prepared.json contient les 80 dialogues restants et 191 nouvelles répliques annotées.
- all-dialogue-plan.json et dialogue-wave-1.json restent des preuves historiques contenant l’ancien défaut ; ne pas les utiliser à la place des sources corrigées.

## Vérifications

Les 756 PNG se décodent, mesurent 340 × 384, couvrent exactement les sept états pour chacun des 108 designs et ne présentent ni fichier vide ni contact du dessin avec le bord supérieur. Les sept fichiers de chaque design ont des empreintes distinctes. La dernière sélection a été examinée en planche de contact.

build-complete-pack.py vérifie l’inventaire, le décodage, les dimensions et les états, construit atomiquement le ZIP puis contrôle son CRC et toutes ses empreintes internes. Le reçu final est pack-build-receipt.json.

La galerie référence 108 designs et 756 fichiers existants ; son JavaScript compile. Les 11 tests de régression du moteur et le test des 236 sources de dialogue corrigées ont passé dans l’étape précédente. Cela ne remplace pas la vérification finale du catalogue ni une revue dans Studio.

Pas encore de nouvelle validation native de la série complète, pas de nouvel export Player, aucun commit, push ou publication. Aucun processus d’import de cette session n’est actif.

Le Python existant est /Users/karim/Library/Caches/AveluneQA/caves-hgss-python/bin/python. Les artefacts QA sont dans /Users/karim/Library/Caches/AveluneQA/hgss-portrait-sheets.

