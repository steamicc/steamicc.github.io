# Site vitrine STeaMi

Site vitrine purement statique de la carte éducative **STeaMi**, hébergé sur GitHub Pages d'organisation (`https://steamicc.github.io/` → `https://steami.cc`).

- **Zéro dépendance externe**, **zéro cookie / traceur**, interactivité légère en JavaScript natif (~2,5 Ko, dégradation gracieuse sans JS).
- **Un seul fichier de contenu** ([`data/contenu.json`](data/contenu.json)) pour modifier tous les textes, liens, spécifications et projets, même directement depuis l'interface web de GitHub.
- **Déploiement automatique** à chaque push sur `main` via GitHub Actions.

## Structure du dépôt

```text
data/contenu.json          ← Tous les textes, liens, spécifications et listes (à modifier en priorité)
assets/css/style.css       ← Couleurs (:root), polices (@font-face), mise en page et transitions
assets/fonts/              ← Polices auto-hébergées WOFF2 (Space Grotesk et Figtree, SIL OFL 1.1)
assets/js/main.js          ← Interactivité légère (scrollspy, animations d'apparition, retour en haut, menu mobile)
assets/img/                ← Photos de la carte et logos locaux (plateformes, partenaires, financeurs)
scripts/build.py           ← Générateur statique (Python 3 stdlib uniquement)
scripts/test_build.py      ← Tests de validation (structure JSON, images existantes, génération)
CNAME                      ← Domaine personnalisé (steami.cc)
.github/workflows/         ← Vérification sur PR + déploiement GitHub Pages sur main
```

## Modifier le site facilement

### Changer un texte, un lien, une spécification ou ajouter un projet

1. Ouvrir [`data/contenu.json`](data/contenu.json) (directement sur GitHub avec le bouton crayon, ou en local).
2. Modifier la section souhaitée (`hero`, `la_carte`, `fonctionnalites`, `programmation`, `specifications`, `projets`, `tester`, `pied_de_page`, `confidentialite`).
3. Enregistrer dans une Pull Request (la CI valide le JSON et vérifie qu'aucune image ne manque), puis fusionner sur `main` : GitHub Pages publie la nouvelle version en moins d'une minute.

### Remplacer une image ou un logo

Déposer ou remplacer le fichier dans `assets/img/` (`assets/img/partenaires/`, `assets/img/plateformes/`, `assets/img/financeurs/`) et référencer son chemin relatif dans `data/contenu.json`.

### Modifier les couleurs

Toutes les couleurs principales (`--jaune`, `--vert`, `--rose`, `--corail`, `--fond`, `--texte`) sont regroupées au début de [`assets/css/style.css`](assets/css/style.css).

## Prévisualiser en local

Aucun outil à installer en dehors de Python 3 :

```bash
python3 -m unittest discover -s scripts -v
python3 scripts/build.py
python3 -m http.server -d dist 8000
```

Ouvrir ensuite `http://localhost:8000` dans un navigateur.

## Basculer le domaine `steami.cc` depuis Wix vers GitHub Pages

Le fichier [`CNAME`](CNAME) est déjà prêt (`steami.cc`). Tant que la zone DNS pointe vers Wix, le site peut être prévisualisé sur `https://steamicc.github.io/`.

Pour effectuer la bascule :

1. Chez le registrar DNS de `steami.cc`, remplacer les enregistrements Wix par ceux de GitHub Pages :
   - **4 enregistrements `A`** pour `@` (`steami.cc`) :
     - `185.199.108.153`
     - `185.199.109.153`
     - `185.199.110.153`
     - `185.199.111.153`
   - **4 enregistrements `AAAA`** (IPv6, recommandés) pour `@` (`steami.cc`) :
     - `2606:50c0:8000::153`
     - `2606:50c0:8001::153`
     - `2606:50c0:8002::153`
     - `2606:50c0:8003::153`
   - **1 enregistrement `CNAME`** pour `www` → `steamicc.github.io.`
2. Dans **Settings → Pages → Custom domain** du dépôt `steamicc/steamicc.github.io`, saisir `steami.cc` et enregistrer.
3. Une fois le certificat Let's Encrypt émis, cocher **Enforce HTTPS**.

## Financement

Le développement de ce projet a été financé dans le cadre du projet I-NOVMICRO #2.

> Opération soutenue par l'État dans le cadre de l'AMI Compétences et Métiers d'Avenir du Programme France 2030, opéré par la Caisse des Dépôts, avec le soutien de la Région Sud.

<p>
  <img src="assets/img/financeurs/france-2030.png" alt="France 2030" height="60">
  <img src="assets/img/financeurs/banque-des-territoires-caisse-des-depots.png" alt="Banque des Territoires — Caisse des Dépôts" height="60">
  <img src="assets/img/financeurs/region-sud.png" alt="Région Sud" height="60">
  <img src="assets/img/financeurs/campus-excellence-industrie-du-futur.png" alt="Campus d'Excellence Industrie du Futur" height="60">
</p>

## Licence

[GPL-3.0-or-later](LICENSE). Les polices Figtree et Space Grotesk gardent la licence SIL OFL ; les logos restent la propriété de leurs titulaires.
