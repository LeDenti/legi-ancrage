# legi-ancrage: French consolidated law, anchored on the XRP Ledger

*Français : [README.md](README.md).*

Every version of every article of French consolidated law, fingerprinted and anchored every day on the XRP Ledger, so that anyone can later prove which text was in force on a given day, and that it has not been rewritten since.

The source is **LEGI**, the open dataset published by the French Directorate for Legal and Administrative Information (DILA): one full image ("freeze") and then one delivery per working day (<https://echanges.dila.gouv.fr/OPENDATA/LEGI/>, Licence Ouverte). Each day, every article version in the delivery is hashed, the hashes are reduced to a single Merkle root, and that root (32 bytes) is written in the memo of one XRPL transaction. After that, nobody can quietly rewrite what was delivered that day: not the publisher, not the maintainer.

This is the working demonstration of article 8 of the *Bonobo Code* ("A rule that has not been published cannot be enforced"), published on Zenodo: DOI [10.5281/zenodo.24176443](https://doi.org/10.5281/zenodo.24176443).

**Status: XRPL testnet.** It has run unattended since 12 November 2026. Nothing here touches mainnet yet.

## What has been measured

| | |
|---|---:|
| Full image of 8 November 2026 | 1,260,809,118 bytes |
| Article versions in the full image | 1,845,958 |
| Distinct articles | 1,349,549 |
| Time to fingerprint the full image (laptop) | about 6 minutes |
| Typical daily delivery | a few hundred to a few thousand versions |
| Cost per day on the ledger | one transaction (fee in drops) |

## How it works

**1. Fingerprints and Merkle tree (`empreintes.py`).** For each article version:

```
leaf = SHA-256( "legi-ancrage/v1\n" + LEGIARTI + "\n" + START_DATE + "\n" + normalised_text )
```

The normalised text is the content of `BLOC_TEXTUEL/CONTENU`: every tag boundary becomes a space, Unicode NFC, runs of whitespace collapsed, edges trimmed. The start date of the version is part of the leaf: with the identifier, it names the version. The archive is read as a stream; nothing is extracted to disk. Leaves of one delivery day are sorted, de-duplicated and reduced: node = SHA-256(left ‖ right), an odd node is promoted as is.

**2. Anchoring (`ancre.py`).** One XRPL `Payment` of 1 drop per day, with a memo `MemoType = legi/racine/<day>`, `MemoData = root`. What proves is the sender, the memo and the ledger close time; the destination is only a 1-drop sink (the ledger refuses an XRP payment to oneself). Keys are created on the testnet faucet at first run, stored in `cles/` with mode 600, never printed and never committed.

**3. Verification (`verifie.py`).** Given an article identifier, a version start date and its text, the script recomputes the leaf, rebuilds the Merkle path from that day's leaves, compares the root, then reads the memo of the anchoring transaction on the ledger. It has been run on three real articles (Civil Code art. 1240, Labour Code L1121-1, General Tax Code art. 200) and on one text altered by a single character, which was rejected.

**4. Daily run (`ancrage_quotidien.sh`).** Idempotent: looks at what DILA has published, fingerprints every delivery not yet processed, anchors the missing roots, updates the tables of the French README. Runs every 30 minutes under `launchd` on macOS (`launchd/*.plist.example`); any cron does the same.

## Anchors so far (testnet)

Anchoring account: `rahtLBbNdRHKT7FfvxcRXPkzptGUAkd8Dh` (since 3 December 2026).

**Daily snapshot (since 26 December 2026).** The daily root proves that a text was published. After each delivery day, `photo.py` also computes the root of the **whole** consolidated law (about 1.84 million versions), where each leaf carries the period in force:

```
leaf v2 = SHA-256("legi-ancrage/v2\n" + LEGIARTI + "\n" + START_DATE + "\n" + END_DATE + "\n" + STATE + "\n" + leaf_v1_hex)
```

This proves that an article was in force on a given day: `START_DATE <= day < END_DATE`. The state is informative only (an article in force can be `ABROGE_DIFF`). DILA's deletions are applied. When the same LEGIARTI exists in two places with a different text or period (399 cases on 25 December 2026, none in a code), the snapshot does not decide: state `CONTRADICTOIRE`, empty dates. Arweave copies: [`arweave_photos.jsonl`](arweave_photos.jsonl). Roots: [`photos.jsonl`](photos.jsonl); anchors: [`ancrages_photos.jsonl`](ancrages_photos.jsonl) (memo `legi/photo/<day>`). Proof of an article in the latest snapshot: `python3 -I photo.py preuve LEGIARTI...`. The snapshots of 8 November to 25 December 2026 were computed and anchored on 26 December, and carry that date.

**Arweave copy of every root (since 10 December 2026).** After anchoring, `arweave/copie_arweave.mjs` stores a small JSON record per day on Arweave (root, leaves, XRPL transaction), within the Turbo upload service's free tier (about 625 bytes; the script stops rather than pay). Their ids are in [`arweave.jsonl`](arweave.jsonl). Arweave keeps the upload date even if the testnet is wiped again.

**Testnet reset.** The XRPL testnet was wiped between 25 and 26 November 2026: the former account `rD1WDd7X4dEjaTDJ1UXPyBzUpiSiZbTGrX` and its 20 anchoring transactions (8-25 Nov) no longer exist. `ancre.py` now detects this on its own: it archives the old keys and anchors ([`ancrages-testnet-efface-2026-12-03.jsonl`](ancrages-testnet-efface-2026-12-03.jsonl), kept as history), creates fresh faucet accounts and re-anchors every root; each reset is logged in [`reinitialisations.jsonl`](reinitialisations.jsonl). New anchors carry the re-anchoring date. For the original date of the 8-23 Nov roots, the copy stored on Arweave on 24 November remains: transaction `qZRLrgFaw-RFCwJuXtmRArdCs8uOmndn7EFKpEgPJkc`. Every transaction can be read at `https://testnet.xrpl.org/transactions/<hash>`. The full list, kept up to date by the daily run, is in [`ancrages.jsonl`](ancrages.jsonl) and in the table of the French [README](README.md#3-ancrage-sur-le-testnet-xrpl-ancrepy).

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install xrpl-py
.venv/bin/python -I empreintes.py donnees/<freeze>.tar.gz donnees/<update>.tar.gz
.venv/bin/python -I ancre.py
.venv/bin/python -I verifie.py --help
```

Downloaded archives (`donnees/`, 1.2 GB) and computed leaves (`feuilles/`, 670 MB for the full image) are not in the repository: they are rebuilt from DILA's public files. Run Python with `-I` on downloaded data.

## Limits

- **Anchoring dates; it does not publish.** DILA publishes. The anchor proves that a given text existed in a given delivery on a given day.
- **The daily leaves are not published yet.** Anyone can rebuild them from DILA's archives, but a hosted proof bundle per day (Merkle paths) would make verification possible without downloading 1.2 GB. That is the first item of the roadmap.
- **Testnet only** so far. Moving to mainnet costs one transaction a day and an account reserve.

## Licence

Code: MIT, © 2026 matter-x-. LEGI data: Licence Ouverte / Open Licence (Etalab), DILA.
