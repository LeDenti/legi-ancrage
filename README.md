# Légifrance ancré — prototype

*English: [README.en.md](README.en.md).*

Mémoire ancrée de chaque version de chaque article de loi française, pour que
l'article 8 du [code bonobo](../CODE-BONOBO.md) tienne en France :

> **Article 8. Une règle non publiée est inopposable.** Toute règle est
> publiée, empreinte ancrée, horodatée, avant de s'appliquer. Une règle dont
> l'empreinte est postérieure à l'acte ne s'applique pas à cet acte.

La source est le jeu de données **LEGI** que la DILA publie en open data
(<https://echanges.dila.gouv.fr/OPENDATA/LEGI/>) : un « freeze » complet, puis
une mise à jour par jour. Chaque jour, l'empreinte de chaque version d'article
livrée est calculée, les empreintes sont réduites en une racine de Merkle, et
cette seule racine (32 octets) est écrite dans le registre XRPL. Ensuite, nul
ne peut réécrire après coup ce qui a été livré ce jour-là : ni la DILA, ni moi.

**Testnet XRPL seulement.** Rien ici ne touche le mainnet.

## 1. Taille réelle de LEGI (mesurée le 12/11/2026)

Un fichier `LEGIARTI…xml` est **une version** d'un article. Chaque version
porte son propre identifiant LEGIARTI, sa date de début et sa date de fin de
vigueur ; la balise `VERSIONS` relie entre elles les versions d'un même article.

| Livraison DILA | Taille | Versions d'articles | Articles distincts | Versions de textes |
|---|---:|---:|---:|---:|
| Freeze `Freemium_legi_global_20261108-140000` | 1 260 809 118 o | **1 845 958** | **1 349 549** | 155 512 |
| Mise à jour `LEGI_20261108-210452` | 554 146 o | 219 | 75 | 87 |
| Mise à jour `LEGI_20261109-212854` | 2 889 690 o | 1 010 | 473 | 257 |
| Mise à jour `LEGI_20261110-213159` | 6 939 368 o | 1 426 | 357 | 133 |
| Mise à jour `LEGI_20261111-211545` | 1 474 817 o | 415 | 109 | 81 |
| Mise à jour `LEGI_20261112-210355` | 1 441 412 o | 671 | 396 | 105 |
| Mise à jour `LEGI_20261113-215108` | 6 463 807 o | 2 589 | 1 032 | 251 |
| Mise à jour `LEGI_20261114-210430` | 737 687 o | 360 | 110 | 114 |

Dans le freeze :

| Mesure | Valeur |
|---|---:|
| Membres du tar (fichiers et dossiers) | 5 881 106 |
| Versions dont la fin de vigueur est ouverte (`2999-01-01`) | 939 024 |
| Versions à l'état `VIGUEUR` | 685 712 |
| Versions `MODIFIE` (remplacées par une version suivante) | 463 326 |
| Versions `ABROGE` | 381 310 |
| Versions sans état renseigné | 242 757 |
| Versions sans texte (`BLOC_TEXTUEL` vide) | 1 220 |
| Plus ancienne date de début de vigueur | 0881-10-09 (coquille DILA) |
| Fichiers XML illisibles | 0 |
| Durée du calcul des empreintes (Mac, un cœur) | 341 s |

Rythme des mises à jour quotidiennes : 219, 1 010, 1 426, 415 et 671 versions
sur les cinq premiers jours après le freeze, soit **≈ 750 versions d'articles
par jour**, ≈ 270 000 par an. Les mises à jour relivrent toutes les versions
d'un article touché, pas seulement la nouvelle : les 5 jours font 3 741
fichiers pour 1 410 articles distincts (sommés jour par jour).

Le freeze contient 12 686 fichiers en double (même version, même texte, dans
deux arborescences) : ils ne comptent qu'une feuille.

Comptages détaillés par archive : [`mesures.json`](mesures.json).

## 2. Empreintes et arbre de Merkle (`empreintes.py`)

```bash
.venv/bin/python -I empreintes.py donnees/Freemium_legi_global_20261108-140000.tar.gz donnees/LEGI_20261108-210452.tar.gz
```

Pour chaque version d'article :

```
feuille = SHA-256( "legi-ancrage/v1\n" + LEGIARTI + "\n" + DATE_DEBUT + "\n" + texte_normalisé )
```

Le texte normalisé est le contenu de `BLOC_TEXTUEL/CONTENU` : chaque
frontière de balise devient une espace, Unicode NFC, suites de blancs
réduites à une espace, bords rognés. La date de début de vigueur fait partie de
l'empreinte : c'est elle, avec l'identifiant, qui nomme la version.

Le **jour de publication** est celui de la livraison DILA, lu dans le nom de
l'archive. Les feuilles d'un jour sont triées par empreinte, dédoublonnées,
puis réduites : nœud = SHA-256(gauche ‖ droite), nœud impair promu tel quel.
L'archive est lue en flux ; rien n'est extrait sur le disque.

Sorties : `feuilles/<jour>.tsv` (une ligne par feuille, 703 Mo pour le
freeze, non versionné), [`racines.jsonl`](racines.jsonl) (jour, racine,
nombre de feuilles, archives).

## 3. Ancrage sur le testnet XRPL (`ancre.py`)

```bash
.venv/bin/python -I ancre.py
```

Une transaction par jour : un `Payment` de **1 drop** avec un mémo
`MemoType = legi/racine/<jour>`, `MemoData = racine`. Le registre XRP refuse un
paiement XRP à soi-même (`temREDUNDANT`, bloqué par xrpl-py avant l'envoi) :
le drop part donc du compte « ancreur » vers un second compte testnet
« registre », créé en même temps. Ce qui fait preuve est l'émetteur, le mémo et
l'heure de clôture du ledger ; la destination n'est qu'un puits de 1 drop.

Les clés sont créées au robinet testnet à la première exécution et rangées dans
`cles/testnet.json` (hors git, mode 600). Elles ne sont jamais affichées.

Compte ancreur testnet : `rD1WDd7X4dEjaTDJ1UXPyBzUpiSiZbTGrX`.

| Jour (livraison DILA) | Feuilles | Racine de Merkle | Transaction testnet | Ledger | Clos le |
|---|---:|---|---|---:|---|
| 2026-11-08 (Freemium_legi_global_20261108-140000 + LEGI_20261108-210452) | 1 833 491 | `a6a0262d07e046780a33ffefcf43e26238473c7f124e0a4f8cc272b6227d348d` | `5E41DCCAF0B3DB7B6764DE26CC72416EDFC6AEB03A0076B58A569ED84ABFE935` | 22275374 | 2026-11-12T19:56:20Z |
| 2026-11-09 (LEGI_20261109-212854) | 1 010 | `3d96a4d5a299cadbff50b2f9dfd56593bdb347693f2e9ee1009bf2b80870872f` | `0681BD5BF6D0FAF67F3E2D651A8419E3794AAEBA6A01C0433A47A978DF85053E` | 22275034 | 2026-11-12T19:36:40Z |
| 2026-11-10 (LEGI_20261110-213159) | 1 426 | `069633d68542cf4d95f1dce05cf94ce2b203caacdeee7026ffd45a39117bc328` | `20D897BC8DA75A261B0A0D44B9E3276C365287658A7263AC0F9E0CB0FBF933E6` | 22275037 | 2026-11-12T19:36:51Z |
| 2026-11-11 (LEGI_20261111-211545) | 415 | `ae2fba477dbbd5b0f8e8e0b7ece19094316593221119ed5fe09ce8d8ff53e505` | `ACDB5958B8FCE842AA6D512792B417AFAE297F8CF4BECD5C75C9340F6848DDC0` | 22275040 | 2026-11-12T19:37:01Z |
| 2026-11-12 (LEGI_20261112-210355) | 671 | `1a9157b3cda0d50578e8fbc50907b5e354df1d067f6629719453cdffb1142075` | `94DAEFCC86670DA318D57158F30595567D26EB1917E3E00F5D6D2DCE4ABC4E87` | 22275597 | 2026-11-12T20:08:42Z |
| 2026-11-13 (LEGI_20261113-215108) | 2 589 | `184523064f0d240a403f70a6c793ca4d6fdf76d0146087583b282bffb0fb52e1` | `D857700BEE5901C1AAA46999EF648E6D5E5E294606722B95A55802467DEAB237` | 22301992 | 2026-11-13T21:00:40Z |
| 2026-11-14 (LEGI_20261114-210430) | 360 | `b80f3d883cf44a383f9c714d23bce8449e02423285b416b96c770a2e42623a07` | `0261F4851683AC8948F23B18CF22B85B1F71E20FD6548CFA42E1166DFC05277E` | 22350387 | 2026-11-15T17:28:21Z |

Chaque transaction se lit sur <https://testnet.xrpl.org/transactions/HASH>.
Le détail est dans [`ancrages.jsonl`](ancrages.jsonl).

**Pourquoi pas 7 jours :** la DILA ne garde en ligne que les mises à jour
postérieures au dernier freeze (celui du 8 novembre). Au 12 novembre au soir il
n'en existe que 5 (celle du 12 est tombée à 21 h 08 et a été ancrée dans la
minute) ; toutes sont ancrées, plus le freeze : cinq racines, cinq transactions. Le script est fait pour
tourner chaque soir après la livraison DILA (vers 21 h 30) et ajouter une racine.

## 4. Vérification (`verifie.py`)

```bash
.venv/bin/python -I verifie.py --jour 2026-11-08 --legiarti LEGIARTI000032041571 --tar donnees/Freemium_legi_global_20261108-140000.tar.gz --conserver-xml exemples
.venv/bin/python -I verifie.py --jour 2026-11-08 --legiarti LEGIARTI000032041571 --xml exemples/LEGIARTI000032041571.xml --mutation
```

Le script retrouve la feuille, relit le texte de l'article dans l'archive DILA
(ou dans un XML déjà extrait), recalcule l'empreinte, reconstruit le chemin de
Merkle depuis `feuilles/<jour>.tsv`, puis lit la transaction d'ancrage sur le
testnet, décode le mémo et compare. Code de retour 0 si la preuve passe, 1 sinon.

Quatre vérifications reproduites le 12/11/2026 contre la racine du 8 novembre
(freeze complet, 1 833 491 feuilles, 21 niveaux de preuve), lue sur le testnet
dans la transaction `5E41DCCAF0B3DB7B6764DE26CC72416EDFC6AEB03A0076B58A569ED84ABFE935` :

| Article | LEGIARTI | Vigueur | Lecture | Résultat |
|---|---|---|---|---|
| Code civil, art. 1240 (responsabilité du fait personnel) | `LEGIARTI000032041571` | 2016-10-01 → ouverte | freeze en flux (2 min 49) puis XML | **PREUVE OK**, feuille 263 973 |
| Code du travail, art. L1121-1 (libertés individuelles) | `LEGIARTI000006900785` | 2008-05-01 → ouverte | XML extrait | **PREUVE OK**, feuille 342 745 |
| Code général des impôts, art. 200 (réduction d'impôt pour dons) | `LEGIARTI000053543932` | 2026-02-21 → 2027-01-01 (abrogation différée) | freeze en flux (2 min 18) | **PREUVE OK**, feuille 1 154 818 |
| Code civil, art. 1240, **une virgule remplacée par un « x »** (`--mutation`) | `LEGIARTI000032041571` | — | XML extrait | **PREUVE ÉCHOUÉE**, code de retour 1 |

Sortie de la preuve positive sur le Code civil :

```
article    : Code civil — art. 1240 (LEGIARTI000032041571)
vigueur    : du 2016-10-01 au 2999-01-01 (VIGUEUR)
texte      : 124 caractères : « Tout fait quelconque de l'homme, qui cause à autrui un dommage, oblige celui par la faute duquel il est arrivé… »
feuille attendue : 24f086c0799074feff91281da37295b938e0ae74eb21e245875a0674a7918ba7
feuille calculée : 24f086c0799074feff91281da37295b938e0ae74eb21e245875a0674a7918ba7
preuve     : feuille 263973/1833491, 21 niveaux
racine reconstruite : a6a0262d07e046780a33ffefcf43e26238473c7f124e0a4f8cc272b6227d348d
racine sur chaîne   : a6a0262d07e046780a33ffefcf43e26238473c7f124e0a4f8cc272b6227d348d (ledger 22275374 clos le 2026-11-12T19:56:20Z; tx 5E41DCCAF0B3DB7B6764DE26CC72416EDFC6AEB03A0076B58A569ED84ABFE935)
PREUVE OK : ce texte de LEGIARTI000032041571 est bien dans la racine ancrée du 2026-11-08
```

Sortie de la preuve négative (même article, un caractère changé) :

```
MUTATION : caractère 62 « , » remplacé par « x »
texte      : 124 caractères : « Tout fait quelconque de l'homme, qui cause à autrui un dommagex oblige celui par la faute duquel il est arrivé… »
feuille attendue : 24f086c0799074feff91281da37295b938e0ae74eb21e245875a0674a7918ba7
feuille calculée : 1912cf5ea80414869f2907044fcc8bb8b5357bf21cbb05ecabe722558db4e95e
racine reconstruite : 4fe095767bd1eaaa5085176ced30c8205091d310354969b7d72d74b5d36efc57
racine sur chaîne   : a6a0262d07e046780a33ffefcf43e26238473c7f124e0a4f8cc272b6227d348d (…)
PREUVE ÉCHOUÉE : le texte ne correspond pas à la racine ancrée du 2026-11-08
```

La même mutation sur l'article 200 du CGI et sur l'article R2231-1 du Code du
travail (racine du 11 novembre, 415 feuilles) échoue de la même façon.

Les XML des trois articles sont dans `exemples/` : on peut les modifier à la
main et relancer `verifie.py --xml` pour voir la preuve tomber.

## 5. Ce que ça prouve, ce que ça ne prouve pas

**Ça prouve** : qu'un texte donné, identifié par son LEGIARTI et sa date de
début de vigueur, faisait partie de ce que la DILA a livré tel jour, et que
cette livraison n'a pas été réécrite depuis. Devant un acte daté du jour J, on
peut donc établir si la version invoquée de l'article avait été publiée avant J
(sa racine est dans un ledger clos avant J) ou seulement après. C'est
exactement la comparaison d'horodatages de l'article 8 : la règle en vigueur à
une date, opposable parce que publiée et figée avant l'acte.

**Ça ne prouve pas** :

- l'interprétation : le sens du texte, sa jurisprudence, son application à un
  cas restent affaire de juge ;
- la validité : un texte peut être annulé ou déclaré inconstitutionnel après
  coup ; l'ancrage montre ce qui a été publié, pas ce qui est juste ;
- l'exhaustivité : seul ce que la DILA livre est empreint. Un texte qu'elle
  n'aurait pas intégré, ou intégré en retard, apparaît à la date de sa
  livraison, pas à celle du Journal officiel. La date d'entrée en vigueur
  juridique reste celle de la DILA et du JO ; l'ancrage y ajoute une date de
  « connaissance figée » qui ne peut qu'être postérieure ;
- l'identité de l'émetteur : un compte testnet créé au robinet n'engage
  personne. En production il faudrait que la DILA elle-même signe, ou qu'un
  ensemble de témoins indépendants ancrent chacun la même racine.

## 6. Coût en XRP au rythme réel

| Poste | Quantité | Coût |
|---|---:|---:|
| Une transaction par jour, frais observé 10 drops | 365 tx/an | 3 650 drops = **0,00365 XRP/an** |
| Réserve du compte ancreur (mainnet) | immobilisée, récupérable | 1 XRP |
| Réserve du compte puits, s'il est à part | immobilisée, récupérable | 1 XRP |

Un drop vaut un millionième de XRP. Le coût est indépendant du volume : la
racine du freeze (1,8 million de feuilles) et celle du 11 novembre (415
feuilles) coûtent chacune 10 drops. À titre de comparaison, une transaction
par version d'article coûterait ≈ 270 000 × 10 drops = **2,7 XRP/an**, et 18,5
XRP une fois pour le freeze : encore négligeable, mais inutile puisque la
preuve de Merkle donne la même garantie par feuille.

## 7. Limites

- **La DILA reste la source.** L'ancrage ne crée pas la loi et ne la corrige
  pas ; il rend seulement non réécrivable après coup ce qui a été livré. Si la
  DILA livre une coquille (la date `0881-10-09` en est une), la coquille est
  ancrée.
- **Il faut garder les feuilles.** La chaîne ne porte que la racine. Pour
  prouver un article il faut le fichier `feuilles/<jour>.tsv` (ou le
  recalculer depuis l'archive DILA, ce qui suppose que l'archive soit encore
  disponible : la DILA efface les mises à jour à chaque nouveau freeze).
  Un dépôt public des fichiers de feuilles fait partie du dispositif.
- **Une version par fichier DILA.** L'empreinte suit la granularité de LEGI
  (texte de l'article, identifiant, date de début). Les notas, les liens et la
  structure des codes ne sont pas empreints dans ce prototype.
- **Doublons et versions futures.** Le freeze livre des versions à date de
  début future (jusqu'à `2999-01-01`) : elles sont empreintes à la date de
  livraison, ce qui est justement ce que l'article 8 demande (publiées avant
  de s'appliquer).
- **Testnet.** Le testnet est remis à zéro de temps en temps ; ces ancrages
  disparaîtront alors. Sur le mainnet, même code, même coût, mais une vraie clé
  et un vrai engagement.
- **Un seul témoin.** Un seul compte ancre ; il peut mentir par omission (ne
  pas ancrer un jour). Le remède est la pluralité des témoins, pas le code.

## 8. Reproduire

```bash
cd ~/Desktop/code-bonobo/legi-ancrage
/usr/bin/python3 -m venv .venv && .venv/bin/pip install xrpl-py
mkdir -p donnees && cd donnees && curl -O https://echanges.dila.gouv.fr/OPENDATA/LEGI/LEGI_20261111-211545.tar.gz && cd ..
.venv/bin/python -I empreintes.py donnees/*.tar.gz
.venv/bin/python -I ancre.py
.venv/bin/python -I verifie.py --jour 2026-11-11 --legiarti LEGIARTI000018535745 --tar donnees/LEGI_20261111-211545.tar.gz
```

Règles de sécurité suivies : les archives téléchargées vivent dans `donnees/`
(vide au départ, séparé des scripts) et sont lues en flux ; tout script qui les
lit tourne avec `python -I` ; les clés sont dans `cles/`, hors git, jamais
affichées ; aucun nom civil.

Fichiers : `empreintes.py`, `ancre.py`, `verifie.py`, `ancrage_quotidien.sh`, `maj_readme.py`, `launchd/`, `racines.jsonl`,
`ancrages.jsonl`, `mesures.json`, `feuilles/` (non versionné),
`exemples/` (XML des articles de démonstration), `.gitignore`.

## 9. Ancrage automatique chaque soir (launchd, Mac)

Installé le 12/11/2026 à 22 h 30 sur le modèle du « Rapport fiscal » ; premier
passage par launchd constaté à 22:30:11 (code de sortie 0, `journal/dernier_passage`
écrit). Les fichiers sources sont dans `launchd/` ; l'installation tient en deux
commandes, à refaire si le plist change :

```bash
cp ~/Desktop/code-bonobo/legi-ancrage/launchd/com.code-bonobo.legi-ancrage.plist ~/Library/LaunchAgents/
```

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.code-bonobo.legi-ancrage.plist
```

Si macOS demande un jour si « Legifrance ancre » peut accéder au dossier
Bureau, répondre oui (c'est la protection qui avait cassé le Rapport fiscal).

| Élément | Emplacement |
|---|---|
| Agent launchd (installé) | `~/Library/LaunchAgents/com.code-bonobo.legi-ancrage.plist`, copie de `launchd/` |
| Applet lancée par l'agent | `launchd/Legifrance ancre.app` (un `do shell script`, rien d'autre) |
| Script réellement exécuté | `ancrage_quotidien.sh` (ce dossier) |
| Journal des passages | `journal/ancrage-quotidien.log` (événements) et `journal/launchd.log` (sortie brute) |
| Dernier passage | `journal/dernier_passage` (horodatage, réécrit à chaque passage) |

Horaire : 21 h 30 heure du Mac, plus un passage toutes les 30 minutes. Le
passage de 21 h 30 est celui qui compte ; les autres sont le rattrapage pour
quand le Mac dormait à cette heure-là (launchd rate l'heure fixe en veille).

Chaque passage est idempotent : il lit la liste des archives chez la DILA,
traite celles qui ne sont pas dans `mesures.json` (téléchargement reprenable,
`empreintes.py`, puis `ancre.py` pour les racines manquantes, puis
`maj_readme.py` qui met à jour les deux tableaux de ce fichier), et **ne fait
rien si la livraison du jour n'est pas encore en ligne** : il réessaie au
passage suivant. Un verrou dans `journal/` empêche deux passages simultanés.
Si un nouveau freeze paraît (1,2 Go), il est téléchargé et fusionné avec la
mise à jour du même jour en un seul arbre, comme pour le 8 novembre ; `donnees/`
grossit alors d'autant. Le plist ne contient aucun secret ; les clés restent
dans `cles/`.

Test réel du 12/11/2026 à 22 h 27 : la livraison du 12 retirée de
`mesures.json`, le script lancé à la main l'a redécouverte, recalculé la même
racine, constaté que les cinq jours étaient déjà ancrés et laissé le README
identique (1,4 s). Premier passage par launchd à 22 h 30 : rien de neuf chez la
DILA, donc seul `journal/dernier_passage` a bougé, ce qui est le comportement
attendu entre deux livraisons.

Commandes utiles :

```bash
launchctl kickstart gui/$(id -u)/com.code-bonobo.legi-ancrage
```

```bash
tail -n 20 ~/Desktop/code-bonobo/legi-ancrage/journal/ancrage-quotidien.log
```

```bash
launchctl bootout gui/$(id -u)/com.code-bonobo.legi-ancrage
```
