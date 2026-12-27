#!/bin/zsh
# ancrage_quotidien.sh — passage lancé par launchd toutes les 30 min (et à 21 h 30).
# Idempotent : regarde ce que la DILA a mis en ligne, traite chaque livraison
# (freeze ou mise à jour) pas encore empreinte, ancre les racines manquantes
# sur le testnet XRPL, met à jour le README. Ne fait rien si rien de neuf.
# Aucun secret ici : les clés restent dans cles/ (lues par ancre.py seulement).
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LANG=fr_FR.UTF-8 LC_ALL=fr_FR.UTF-8
# Dossier du script (zsh : ${0:A:h}), ou LEGI_ANCRAGE_DIR s'il est fourni.
D=${LEGI_ANCRAGE_DIR:-${0:A:h}}
J=$D/journal
LOG=$J/ancrage-quotidien.log
PY=$D/.venv/bin/python
URL=https://echanges.dila.gouv.fr/OPENDATA/LEGI/
mkdir -p "$J" "$D/donnees"
log() { print -r -- "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG" }

# Un seul passage à la fois ; un verrou de plus de 4 h est un cadavre.
LOCK=$J/.verrou
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +240 2>/dev/null)" ]; then
    rmdir "$LOCK" 2>/dev/null; mkdir "$LOCK" 2>/dev/null || exit 0
  else
    exit 0
  fi
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

date '+%Y-%m-%d %H:%M:%S' > "$J/dernier_passage"
[ -x "$PY" ] || { log "ERREUR : $PY absent (créer le venv, voir README §8)"; exit 1 }

liste=$(curl -sS -m 60 "$URL") || { log "liste DILA injoignable (réessai au prochain passage)"; exit 0 }
archives=($(print -r -- "$liste" | grep -oE '(Freemium_legi_global|LEGI)_[0-9]{8}-[0-9]{6}\.tar\.gz' | sort -u))
[ ${#archives} -gt 0 ] || { log "liste DILA lue mais vide ?"; exit 0 }

# Ce qui manque après les empreintes : photo du jour, ancrages, copies Arweave. Appelé à chaque
# passage, pour réessayer ce qu'une coupure réseau a fait échouer. Ne fait rien si tout est à jour.
manque() {  # $1 = registre de référence, $2 = registre à compléter ; vrai s'il manque un jour (ou une racine)
  /usr/bin/python3 -I - "$D/$1" "$D/$2" "${3:-racine}" <<'PY'
import json, os, sys
def lire(f):
    if not os.path.exists(f): return {}
    return {x["jour"]: x for x in (json.loads(l) for l in open(f, encoding="utf-8") if l.strip())}
a, b, champ = lire(sys.argv[1]), lire(sys.argv[2]), sys.argv[3]
sys.exit(0 if any(j not in b or b[j][champ] != x[champ] for j, x in a.items()) else 1)
PY
}
rattrape() {
  if manque racines.jsonl photos.jsonl jour; then
    # Photo du jour : tout le droit consolidé après ces livraisons (saute celles déjà appliquées).
    log "photo du jour"
    "$PY" -I "$D/photo.py" appliquer "$D"/donnees/*.tar.gz >> "$LOG" 2>&1 || log "échec de photo.py"
  fi
  if manque racines.jsonl ancrages.jsonl || manque photos.jsonl ancrages_photos.jsonl; then
    log "ancrage des racines manquantes sur le testnet"
    "$PY" -I "$D/ancre.py" >> "$LOG" 2>&1 || log "échec d'ancre.py (réessai au prochain passage)"
    "$PY" -I "$D/maj_readme.py" >> "$LOG" 2>&1 || log "échec de maj_readme.py"
    log "passage terminé"
  fi
  # Arweave : copie de chaque racine ancrée (offre gratuite, publique et permanente). Ne fait rien
  # quand tout est déjà copié ; s'arrête plutôt que de payer.
  if { manque ancrages.jsonl arweave.jsonl || manque ancrages_photos.jsonl arweave_photos.jsonl } &&
     [ -f "$D/arweave/copie_arweave.mjs" ] && [ -d "$D/arweave/node_modules" ]; then
    /opt/homebrew/bin/node "$D/arweave/copie_arweave.mjs" >> "$LOG" 2>&1 || log "échec de la copie Arweave (réessai au prochain passage)"
  fi
}

# Livraisons pas encore empreintes (absentes de mesures.json).
nouvelles=()
for f in $archives; do
  grep -q "\"$f\"" "$D/mesures.json" 2>/dev/null || nouvelles+=("$f")
done
if [ ${#nouvelles} -eq 0 ]; then
  rattrape
  # Rule in force (~/legi-verifie): publish newly anchored days, and retry a publication
  # that failed. Runs on every passage; it does nothing when the site is up to date.
  if [ -x "$HOME/legi-verifie/outils/maj_quotidienne.sh" ]; then
    "$HOME/legi-verifie/outils/maj_quotidienne.sh" || log "Rule in force : échec de la publication (voir ~/legi-verifie/journal/maj.log)"
  fi
  exit 0
fi

telecharge() {  # $1 = nom d'archive ; reprend un téléchargement interrompu
  local f=$1 p="$D/donnees/$1.part"
  if [ ! -s "$D/donnees/$f" ]; then
    log "téléchargement de $f"
    curl -sS -m 14400 -C - -o "$p" "$URL$f" || { log "échec du téléchargement de $f"; return 1 }
    mv "$p" "$D/donnees/$f"
  fi
  if ! gzip -t "$D/donnees/$f" 2>>"$LOG"; then
    log "archive corrompue : $f, supprimée"; rm -f "$D/donnees/$f"; return 1
  fi
}

# On recalcule chaque jour touché avec TOUTES ses archives (un freeze et la
# mise à jour du même jour forment un seul arbre).
jours=($(for f in $nouvelles; do print -r -- "$f" | grep -oE '[0-9]{8}' | head -1; done | sort -u))
for jour in $jours; do
  du_jour=()
  for f in $archives; do
    case "$f" in *_${jour}-*) telecharge "$f" && du_jour+=("$D/donnees/$f");; esac
  done
  [ ${#du_jour} -gt 0 ] || continue
  log "empreintes du jour $jour : ${du_jour[*]:t}"
  "$PY" -I "$D/empreintes.py" "${du_jour[@]}" >> "$LOG" 2>&1 || log "échec d'empreintes.py pour $jour"
done

rattrape
# Rule in force (~/legi-verifie): publish newly anchored days, and retry a publication
# that failed. Runs on every passage; it does nothing when the site is up to date.
if [ -x "$HOME/legi-verifie/outils/maj_quotidienne.sh" ]; then
  "$HOME/legi-verifie/outils/maj_quotidienne.sh" || log "Rule in force : échec de la publication (voir ~/legi-verifie/journal/maj.log)"
fi
exit 0
