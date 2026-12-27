// copie_arweave.mjs — copie chaque racine ancrée sur Arweave (service Turbo, offre gratuite < 107 520 octets).
// Une petite fiche JSON par jour et par série (racine des livraisons, photo du jour) : racine, nombre de
// feuilles, transaction XRPL d'ancrage. Arweave garde la date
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
const SERIES = [
  { schema: "legi-ancrage/racine-du-jour/v1", type: "daily-merkle-root", ancrages: "ancrages.jsonl", racines: "racines.jsonl", copies: "arweave.jsonl" },
  { schema: "legi-ancrage/photo-du-jour/v1", type: "daily-snapshot-root", ancrages: "ancrages_photos.jsonl", racines: "photos.jsonl", copies: "arweave_photos.jsonl" },
];
const F_CLE = path.join(RACINE, "cles", "arweave-jwk.json");
const aBlanc = process.argv.includes("--a-blanc");
const log = (m) => console.error(`${new Date().toISOString().slice(0, 19).replace("T", " ")} arweave : ${m}`);
const lire = (f) => (fs.existsSync(f) ? fs.readFileSync(f, "utf8").split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l)) : []);

const a_faire = SERIES.flatMap((serie) => {
  const ancrages = new Map(lire(path.join(RACINE, serie.ancrages)).map((a) => [a.jour, a]));
  const racines = new Map(lire(path.join(RACINE, serie.racines)).map((r) => [r.jour, r]));
  const deja = new Map(lire(path.join(RACINE, serie.copies)).map((x) => [x.jour, x]));
  return [...ancrages.values()]
    .filter((a) => racines.get(a.jour)?.racine === a.racine && deja.get(a.jour)?.racine !== a.racine)
    .sort((x, y) => x.jour.localeCompare(y.jour))
    .map((a) => ({ serie, a, r: racines.get(a.jour) }));
});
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

for (const { serie, a, r } of a_faire) {
  const fiche = {
    schema: serie.schema,
    jour: a.jour,
    racine: a.racine,
    feuilles: r.feuilles,
    ...(r.archives ? { archives: r.archives } : { contradictoires: r.contradictoires, derniere_livraison: r.derniere_livraison }),
    algo: r.algo,
    ancrage: { reseau: a.reseau, compte: a.compte, tx: a.tx, ledger: a.ledger_index, clos: a.date_ledger },
    source: "https://github.com/LeDenti/legi-ancrage",
  };
  const octets = Buffer.from(JSON.stringify(fiche));
  if (octets.length > limite) throw new Error(`${a.jour} : ${octets.length} octets > offre gratuite ${limite}, arrêt (on ne paie pas)`);
  if (aBlanc) { log(`${a.jour} (${serie.type}) : ${octets.length} octets, à blanc (rien envoyé)`); continue; }
  const res = await turbo.uploadFile({
    fileStreamFactory: () => octets,
    fileSizeFactory: () => octets.length,
    dataItemOpts: { tags: [
      { name: "Content-Type", value: "application/json" },
      { name: "App-Name", value: "legi-ancrage" },
      { name: "Type", value: serie.type },
      { name: "Day", value: a.jour },
      { name: "Root", value: a.racine },
    ] },
  });
  if (String(res.winc) !== "0") throw new Error(`${a.jour} : envoi facturé (${res.winc} winc), arrêt`);
  const ligne = { jour: a.jour, racine: a.racine, id: res.id, octets: octets.length, adresse, envoye_le: new Date().toISOString().slice(0, 19) + "Z" };
  fs.appendFileSync(path.join(RACINE, serie.copies), JSON.stringify(ligne) + "\n");
  log(`${a.jour} (${serie.type}) : ${res.id} (${octets.length} octets)`);
}
