// copie_arweave.mjs — copie chaque racine ancrée sur Arweave (service Turbo, offre gratuite < 107 520 octets).
// Une petite fiche JSON par jour : racine, nombre de feuilles, transaction XRPL d'ancrage. Arweave garde la date
// d'envoi pour toujours, même si le testnet XRPL est remis à zéro (comme le 26/11/2026).
// Usage : node copie_arweave.mjs [--a-blanc]   (sans --a-blanc : envoi réel, public et permanent)
// Clé : ../cles/arweave-jwk.json (hors git, créée au premier passage, jamais affichée). Rien n'est payé :
// si une fiche dépasse l'offre gratuite, le script s'arrête.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import Arweave from "arweave";
import { TurboFactory } from "@ardrive/turbo-sdk";

const ICI = path.dirname(fileURLToPath(import.meta.url));
const RACINE = path.join(ICI, "..");
const F_ANCRAGES = path.join(RACINE, "ancrages.jsonl");
const F_RACINES = path.join(RACINE, "racines.jsonl");
const F_ARWEAVE = path.join(RACINE, "arweave.jsonl");
const F_CLE = path.join(RACINE, "cles", "arweave-jwk.json");
const aBlanc = process.argv.includes("--a-blanc");
const log = (m) => console.error(`${new Date().toISOString().slice(0, 19).replace("T", " ")} arweave : ${m}`);
const lire = (f) => (fs.existsSync(f) ? fs.readFileSync(f, "utf8").split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l)) : []);

const ancrages = new Map(lire(F_ANCRAGES).map((a) => [a.jour, a]));
const racines = new Map(lire(F_RACINES).map((r) => [r.jour, r]));
const deja = new Map(lire(F_ARWEAVE).map((x) => [x.jour, x]));
const a_faire = [...ancrages.values()]
  .filter((a) => racines.get(a.jour)?.racine === a.racine)
  .filter((a) => deja.get(a.jour)?.racine !== a.racine)
  .sort((x, y) => x.jour.localeCompare(y.jour));
if (!a_faire.length) process.exit(0); // silencieux : le passage tourne toutes les 30 min

if (!fs.existsSync(F_CLE)) {
  fs.mkdirSync(path.dirname(F_CLE), { recursive: true, mode: 0o700 });
  const jwk = await Arweave.init({}).crypto.generateJWK();
  fs.writeFileSync(F_CLE, JSON.stringify(jwk), { mode: 0o600 });
  log("clé Arweave créée (cles/arweave-jwk.json)");
}
const jwk = JSON.parse(fs.readFileSync(F_CLE, "utf8"));
const adresse = await Arweave.init({}).wallets.jwkToAddress(jwk);
const turbo = TurboFactory.authenticated({ privateKey: jwk });
const info = await (await fetch("https://upload.ardrive.io/v1/info")).json();
const limite = info.freeUploadLimitBytes;

for (const a of a_faire) {
  const r = racines.get(a.jour);
  const fiche = {
    schema: "legi-ancrage/racine-du-jour/v1",
    jour: a.jour,
    racine: a.racine,
    feuilles: r.feuilles,
    archives: r.archives,
    algo: r.algo,
    ancrage: { reseau: a.reseau, compte: a.compte, tx: a.tx, ledger: a.ledger_index, clos: a.date_ledger },
    source: "https://github.com/LeDenti/legi-ancrage",
  };
  const octets = Buffer.from(JSON.stringify(fiche));
  if (octets.length > limite) throw new Error(`${a.jour} : ${octets.length} octets > offre gratuite ${limite}, arrêt (on ne paie pas)`);
  if (aBlanc) { log(`${a.jour} : ${octets.length} octets, à blanc (rien envoyé)`); continue; }
  const res = await turbo.uploadFile({
    fileStreamFactory: () => octets,
    fileSizeFactory: () => octets.length,
    dataItemOpts: { tags: [
      { name: "Content-Type", value: "application/json" },
      { name: "App-Name", value: "legi-ancrage" },
      { name: "Type", value: "daily-merkle-root" },
      { name: "Day", value: a.jour },
      { name: "Root", value: a.racine },
    ] },
  });
  if (String(res.winc) !== "0") throw new Error(`${a.jour} : envoi facturé (${res.winc} winc), arrêt`);
  const ligne = { jour: a.jour, racine: a.racine, id: res.id, octets: octets.length, adresse, envoye_le: new Date().toISOString().slice(0, 19) + "Z" };
  fs.appendFileSync(F_ARWEAVE, JSON.stringify(ligne) + "\n");
  log(`${a.jour} : ${res.id} (${octets.length} octets)`);
}
