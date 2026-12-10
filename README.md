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
| Mise à jour `LEGI_20261115-205552` | 1 814 064 o | 423 | 99 | 120 |
| Mise à jour `LEGI_20261116-104909` | 3 161 o | 3 | 3 | 1 |
| Mise à jour `LEGI_20261116-212357` | 5 572 267 o | 1 871 | 835 | 239 |
| Mise à jour `LEGI_20261117-212708` | 7 273 248 o | 2 387 | 548 | 141 |
| Mise à jour `LEGI_20261118-214555` | 4 260 228 o | 1 330 | 436 | 160 |
| Mise à jour `LEGI_20261119-214726` | 4 551 603 o | 2 015 | 862 | 238 |
| Mise à jour `LEGI_20261120-222218` | 14 663 849 o | 4 831 | 1 007 | 259 |
| Mise à jour `LEGI_20261121-212437` | 1 603 517 o | 485 | 133 | 107 |
| Mise à jour `LEGI_20261122-205652` | 609 176 o | 276 | 114 | 139 |
| Mise à jour `LEGI_20261123-101912` | 9 736 o | 4 | 4 | 2 |
| Mise à jour `LEGI_20261123-213608` | 5 445 751 o | 2 091 | 891 | 231 |
| Mise à jour `LEGI_20261124-221545` | 13 601 648 o | 4 776 | 865 | 321 |
| Mise à jour `LEGI_20261125-221117` | 7 246 845 o | 2 095 | 743 | 281 |
| Mise à jour `LEGI_20261126-215653` | 3 452 444 o | 1 849 | 909 | 325 |
| Mise à jour `LEGI_20261127-214834` | 11 975 640 o | 3 978 | 1 060 | 458 |
| Mise à jour `LEGI_20261128-212330` | 1 748 862 o | 484 | 142 | 141 |
| Mise à jour `LEGI_20261129-205037` | 522 509 o | 173 | 55 | 70 |
| Mise à jour `LEGI_20261130-101410` | 3 156 o | 3 | 3 | 1 |
| Mise à jour `LEGI_20261130-213442` | 2 914 199 o | 1 591 | 826 | 225 |
| Mise à jour `LEGI_20261201-220211` | 16 838 610 o | 4 313 | 896 | 211 |
| Mise à jour `LEGI_20261202-212925` | 2 492 258 o | 894 | 350 | 166 |
| Mise à jour `LEGI_20261203-215001` | 5 986 093 o | 1 786 | 501 | 209 |
| Mise à jour `LEGI_20261204-215915` | 12 430 106 o | 3 630 | 793 | 207 |
| Mise à jour `LEGI_20261205-212714` | 1 798 587 o | 453 | 134 | 125 |
| Mise à jour `LEGI_20261206-205548` | 728 968 o | 223 | 94 | 75 |
| Mise à jour `LEGI_20261207-212957` | 19 168 655 o | 4 462 | 955 | 238 |
| Mise à jour `LEGI_20261208-215442` | 21 029 514 o | 5 073 | 796 | 230 |
| Mise à jour `LEGI_20261209-215857` | 8 785 549 o | 3 286 | 1 618 | 331 |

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

Compte ancreur testnet : `rahtLBbNdRHKT7FfvxcRXPkzptGUAkd8Dh` (depuis le 03/12/2026).

**Copie Arweave de chaque racine (depuis le 10/12/2026).** Après l'ancrage, `arweave/copie_arweave.mjs` dépose sur Arweave une petite fiche JSON par jour (racine, feuilles, transaction XRPL), dans l'offre gratuite du service Turbo (environ 625 octets ; le script s'arrête plutôt que de payer). Les identifiants sont dans [`arweave.jsonl`](arweave.jsonl). Arweave garde la date d'envoi même si le testnet est de nouveau effacé.

**Remise à zéro du testnet (constatée le 03/12/2026).** Le testnet XRPL a été effacé entre le 25/11 au soir et le 26/11 : l'ancien compte `rD1WDd7X4dEjaTDJ1UXPyBzUpiSiZbTGrX` et ses 20 transactions d'ancrage (08→25/11) n'existent plus. `ancre.py` détecte désormais ce cas tout seul : il archive les anciennes clés et les anciens ancrages ([`ancrages-testnet-efface-2026-12-03.jsonl`](ancrages-testnet-efface-2026-12-03.jsonl), gardés comme historique), crée des comptes neufs au robinet et ré-ancre toutes les racines ; chaque remise à zéro est notée dans [`reinitialisations.jsonl`](reinitialisations.jsonl). Les nouveaux ancrages portent la date du ré-ancrage. Pour la date d'origine des racines du 08 au 23/11, il reste la copie déposée sur Arweave le 24/11 : transaction `qZRLrgFaw-RFCwJuXtmRArdCs8uOmndn7EFKpEgPJkc`.

| Jour (livraison DILA) | Feuilles | Racine de Merkle | Transaction testnet | Ledger | Clos le |
|---|---:|---|---|---:|---|
| 2026-11-08 (Freemium_legi_global_20261108-140000 + LEGI_20261108-210452) | 1 833 491 | `a6a0262d07e046780a33ffefcf43e26238473c7f124e0a4f8cc272b6227d348d` | `6B7E97472248205D3BAB39C98FC7AF2F6842A989DC860E3724A92972010C3DC5` | 189501 | 2026-12-03T09:12:42Z |
| 2026-11-09 (LEGI_20261109-212854) | 1 010 | `3d96a4d5a299cadbff50b2f9dfd56593bdb347693f2e9ee1009bf2b80870872f` | `96716D083B0CAA9A2819AE2BE6586B3FBC8A72469393158711F73764279C6F31` | 189504 | 2026-12-03T09:12:52Z |
| 2026-11-10 (LEGI_20261110-213159) | 1 426 | `069633d68542cf4d95f1dce05cf94ce2b203caacdeee7026ffd45a39117bc328` | `E9C5AD7F9099664628DF147C28C325735E3D6AA92ED9D5BD51A22E815869CE6E` | 189508 | 2026-12-03T09:13:10Z |
| 2026-11-11 (LEGI_20261111-211545) | 415 | `ae2fba477dbbd5b0f8e8e0b7ece19094316593221119ed5fe09ce8d8ff53e505` | `13914A42F91D986B3E53BD64F2483B374AFC9026248DABA05E8E1700F835E4E6` | 189511 | 2026-12-03T09:13:20Z |
| 2026-11-12 (LEGI_20261112-210355) | 671 | `1a9157b3cda0d50578e8fbc50907b5e354df1d067f6629719453cdffb1142075` | `5A2B14464C80BB1AEBE2EFD51274EDCAC2AEF75C029E38E651E580CB5F30F261` | 189517 | 2026-12-03T09:13:40Z |
| 2026-11-13 (LEGI_20261113-215108) | 2 589 | `184523064f0d240a403f70a6c793ca4d6fdf76d0146087583b282bffb0fb52e1` | `33C7ACE92CEF6714AB1C5FF420C55070E2C23F55E9E9141C3D52A9B3091A9B64` | 189520 | 2026-12-03T09:13:51Z |
| 2026-11-14 (LEGI_20261114-210430) | 360 | `b80f3d883cf44a383f9c714d23bce8449e02423285b416b96c770a2e42623a07` | `383C8310EE460A786C24EDE685EB824BCF575DFEF78DC1BDDF35259138F195D3` | 189523 | 2026-12-03T09:14:01Z |
| 2026-11-15 (LEGI_20261115-205552) | 423 | `21452b3b7404d352fffb5841a1fbcfd3154db09bd63c3fea9d49039a1c133905` | `98D7B60F64CA5EEB6E275C8505BCD6681CA96F09085B41B2B4B664AF37CF41FA` | 189526 | 2026-12-03T09:14:10Z |
| 2026-11-16 (LEGI_20261116-104909 + LEGI_20261116-212357) | 1 871 | `ded1bf05a6e10ae5712f27709df193ee04939db0e25f454acc51aaa9fddd30b9` | `F6620A2AA23E205870ED8F0AE5A6DFEEA135A56D9AB3EBF7ED17AC0284D67601` | 189529 | 2026-12-03T09:14:20Z |
| 2026-11-17 (LEGI_20261117-212708) | 2 387 | `527bb9e7c0ae45820042a557638bfc1d000885bafd03c6e0ad3072cc72b0bbc3` | `1335108D0D015893E72E3DD49B249A92AF7258B4C3E352EF99CC3780CF6D43FE` | 189532 | 2026-12-03T09:14:30Z |
| 2026-11-18 (LEGI_20261118-214555) | 1 330 | `14e1710ed3338ad88cfa3dd3d733d2e0f586ce4d3f25537329cc9b92c382d924` | `CDF56ED4A4727B654AD9BA53CF6D74F224C38B3EB959B340153D2446013C9FDA` | 189535 | 2026-12-03T09:14:40Z |
| 2026-11-19 (LEGI_20261119-214726) | 2 015 | `a85e68a10dc0f28e1cd8b3fc5401768968f4f00713835318c9037fe42520882d` | `B86E631D92D580DB51B905576A34DEB01369BD8721CF787C88A43AF13A37DD7B` | 189538 | 2026-12-03T09:14:50Z |
| 2026-11-20 (LEGI_20261120-222218) | 4 831 | `aee2ed4ee2b32738452508f81f4028c8ff75108854eacdb4ebfd2eeb65fcd7fa` | `B752BE89DCD02A2A7AD0ED68A165E44762D82DEBF137C09E6C112DAC00865EC1` | 189541 | 2026-12-03T09:15:00Z |
| 2026-11-21 (LEGI_20261121-212437) | 485 | `1589d0b329281ce1253b0c6f97bf62c8fc2e0c74a48bbcf91fec826d1704aae8` | `02CF8E0B874871ABB36C379FD548A414C9C5CEDD6F1F910362EABD0A3D4ADD5F` | 189544 | 2026-12-03T09:15:10Z |
| 2026-11-22 (LEGI_20261122-205652) | 276 | `3a28783bc795f2b5cad1c36b3d6eada02420b59574895173a70cbd770f6192dd` | `A8DEFCA70E5BABEBCD4BF46B3926ABE215895E8F8072A7C66291FF8F41EEC7B9` | 189547 | 2026-12-03T09:15:20Z |
| 2026-11-23 (LEGI_20261123-101912 + LEGI_20261123-213608) | 2 091 | `1bf933dc2605e8033e07778e5605c39a12899e02aabcebbd31677a74304138cb` | `3D889C5D97C15F87D909BAAF2FAEB04E6A1209286C1F6D58CD61F7DA734A5B71` | 189550 | 2026-12-03T09:15:30Z |
| 2026-11-24 (LEGI_20261124-221545) | 4 776 | `8ff069a972d9d334b39a114805f1059fc3abd5cc2e749952982ca97ebdf7da3f` | `AAD34CF4D3A66620CCCA02C6A8361ADB58C1EC13A4D4416F4D5D4227BA708401` | 189553 | 2026-12-03T09:15:40Z |
| 2026-11-25 (LEGI_20261125-221117) | 2 095 | `42be7503bb3f70044e67c5cd6a1dd8385768e22a552bcaa25fdb2e2f1809e274` | `ADD51DD1F7C83F998321A2124D17301650561294D1FF776EDF1A7234B7D84B07` | 189556 | 2026-12-03T09:15:50Z |
| 2026-11-26 (LEGI_20261126-215653) | 1 849 | `d0c77ffd51918c20f4bb206dbdb8aa4284d93516cccde7963a5ed370a3143c07` | `8499C9C4DE43619728CE4875BCE80E5D5E40E9B0A0D09C1F3D0BA319AF421343` | 189559 | 2026-12-03T09:16:00Z |
| 2026-11-27 (LEGI_20261127-214834) | 3 978 | `335337d3286c9e8e62545f3dd599e052c0a8d7f9a3baa3898594ce36515b0c3a` | `6F2200AD374753F80EDBA2C6600AA8F2CE1CB8D533C6271059D710A3D8FC8231` | 189562 | 2026-12-03T09:16:10Z |
| 2026-11-28 (LEGI_20261128-212330) | 484 | `4ae8e43a760a64eac6b14b794e6be9acc94a8ec551d24027ebcb56ee43abb5e3` | `E3C95609E650DBFDB5DF013C757E8A8E2A49A7FA55D74FA4FDF6D39F5B0B8800` | 189565 | 2026-12-03T09:16:20Z |
| 2026-11-29 (LEGI_20261129-205037) | 173 | `db8edd33d195142c8fc5ac3a4bc357748d932a1a7f182b25f500753c29441e98` | `3157CC8B20A5480139490A8B847720D85320966C39E375549E9DABEFC395B671` | 189568 | 2026-12-03T09:16:30Z |
| 2026-11-30 (LEGI_20261130-101410 + LEGI_20261130-213442) | 1 591 | `68b4599650344a5cce274c6414aa6ed94517f49d8ce7f549c0b3b33f33564735` | `C7FA9F0FC8AB0711BFC9A0920EBB5BF383BA473398F37120CE5D17E877E0C81F` | 189571 | 2026-12-03T09:16:40Z |
| 2026-12-01 (LEGI_20261201-220211) | 4 313 | `a411b2990cd5dc8f8af8d118bc860ccbdd6108bb3c95f105ed945ed57924f0ed` | `2000D64B2EB8E2AF92D6DF18B524931688017327CE15CF3F1B645798C677C9D4` | 189574 | 2026-12-03T09:16:50Z |
| 2026-12-02 (LEGI_20261202-212925) | 894 | `0d37cc4d278f1422d1b4b40e55740b6a21247094514be027efa9cca837383343` | `984BC0694B46AE5EFA08F048E7A34EDFA2C1026A2A0E427925EDD030A21AA46D` | 189577 | 2026-12-03T09:17:00Z |
| 2026-12-03 (LEGI_20261203-215001) | 1 786 | `4f5999a5b77059fee349bb8765c3b810c567caf59dc777245e0293174e41899c` | `AD547F607340625AFE6D55E4A7CD8E1A75D9CCBE3B97E1AD04374CA4415A96FD` | 204740 | 2026-12-03T23:30:51Z |
| 2026-12-04 (LEGI_20261204-215915) | 3 630 | `a56913d8f2d6e60e401cf6350af284b1483e058778084eb495fa78f8bf84dea1` | `00854D05EE0E08EC29C83917B13E845B7F53BC48652FB64A26C7BE7F02A2430B` | 228804 | 2026-12-04T21:30:20Z |
| 2026-12-05 (LEGI_20261205-212714) | 453 | `ab25d035cbc87e559f4d03adfcdf4b94d64de61bc6d655971b80381574836e60` | `EB696665F065D903F4DF9D4BCF3586B9DA0B3444F18F646DA5E551A4E4D62DFC` | 253632 | 2026-12-05T20:30:21Z |
| 2026-12-06 (LEGI_20261206-205548) | 223 | `df6db5932355d4b752f6a12c9d63dd0b2681016cf8950c887f5276c3871c4e7c` | `2EDF9B491A5AB341E6DF3F70E5A8AA873EFCAB2864545678577D8DD26542FB43` | 279407 | 2026-12-06T20:30:21Z |
| 2026-12-07 (LEGI_20261207-212957) | 4 462 | `0fab0ba49bf981af3cb79ba6c27749cf23dac67aee7de28a50322b5e6681b16d` | `167AF9BF850D57AC06161C020F44C85647B2796CCADBDF011AC87B136E38F326` | 305632 | 2026-12-07T21:00:30Z |
| 2026-12-08 (LEGI_20261208-215442) | 5 073 | `04af2f95590d031692f28dc6245177abcd3d5cb7eabf0c082a20b7c5d26eddb0` | `9FCB3F3EE3D0DF8A390CBEBF6D7E3198E9FAF14990B39135A98A7364F0E8565A` | 331335 | 2026-12-08T21:00:21Z |
| 2026-12-09 (LEGI_20261209-215857) | 3 286 | `9c9d6e002761748130742cfc4fa36ffe0b1ba3811783be2298e2de61ae9e8097` | `F09D0011F153FD88AC11844A8D75D491109175CA102746E3E61BDBB297E6E758` | 357224 | 2026-12-09T21:30:50Z |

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
