#!/usr/bin/env python3
"""Générateur statique du site steami.cc (Python 3 uniquement, sans dépendances).

Lit data/contenu.json et produit le site prêt à déployer dans dist/ :
  - dist/index.html
  - dist/confidentialite/index.html
  - dist/assets/...
  - dist/CNAME
  - dist/.nojekyll
"""

from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_CONTENU = RACINE / "data" / "contenu.json"
DOSSIER_ASSETS = RACINE / "assets"
FICHIER_CNAME = RACINE / "CNAME"
DOSSIER_DIST = RACINE / "dist"

ACCENTS_VALIDES = {"jaune", "vert", "rose", "corail"}

ICONES_SVG: dict[str, str] = {
    "capteurs": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="2"/>'
        '<path d="M16.24 7.76a6 6 0 0 1 0 8.49m-8.48-.01a6 6 0 0 1 0-8.49"/>'
        '<path d="M19.07 4.93a10 10 0 0 1 0 14.14m-14.14 0a10 10 0 0 1 0-14.14"/>'
        "</svg>"
    ),
    "ecran": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M8 14s1.5 2 4 2 4-2 4-2"/>'
        '<line x1="9" y1="9" x2="9.01" y2="9"/>'
        '<line x1="15" y1="9" x2="15.01" y2="9"/>'
        "</svg>"
    ),
    "connecteurs": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M12 22v-5"/>'
        '<path d="M9 8V2"/>'
        '<path d="M15 8V2"/>'
        '<path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>'
        "</svg>"
    ),
    "bluetooth": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<polyline points="6.5 6.5 17.5 17.5 12 23 12 1 17.5 6.5 6.5 17.5"/>'
        "</svg>"
    ),
    "usb": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<polyline points="16 18 22 12 16 6"/>'
        '<polyline points="8 6 2 12 8 18"/>'
        "</svg>"
    ),
    "batterie": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="2" y="7" width="16" height="10" rx="2" ry="2"/>'
        '<line x1="22" y1="11" x2="22" y2="13"/>'
        '<path d="M10 9l-2 3h4l-2 3"/>'
        "</svg>"
    ),
    "boutons": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="2" y="6" width="20" height="12" rx="4"/>'
        '<path d="M6 12h4"/>'
        '<path d="M8 10v4"/>'
        '<circle cx="15" cy="13" r="1"/>'
        '<circle cx="17" cy="11" r="1"/>'
        "</svg>"
    ),
    "son": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>'
        '<path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>'
        '<path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>'
        "</svg>"
    ),
}


def e(texte: str) -> str:
    """Échappe le texte pour une insertion sûre en HTML."""
    return html.escape(str(texte), quote=True)


def attributs_lien(url: str) -> str:
    """Ajoute target=_blank et rel=noopener noreferrer aux liens externes."""
    if url.startswith(("http://", "https://")):
        return f'href="{e(url)}" target="_blank" rel="noopener noreferrer"'
    return f'href="{e(url)}"'


def valider_contenu(data: dict, racine: Path = RACINE) -> list[str]:
    """Vérifie la structure de contenu.json et l'existence des fichiers référencés."""
    erreurs: list[str] = []
    sections_requises = [
        "site",
        "navigation",
        "hero",
        "la_carte",
        "fonctionnalites",
        "programmation",
        "specifications",
        "projets",
        "tester",
        "pied_de_page",
        "confidentialite",
    ]
    for cle in sections_requises:
        if cle not in data:
            erreurs.append(f"Section manquante dans data/contenu.json : {cle}")
    if erreurs:
        return erreurs

    images_a_verifier = [
        data["site"]["logo"],
        data["site"]["favicon"],
        data["site"]["image_partage"],
        data["hero"]["image"],
        *[p["image"] for p in data["la_carte"]["photos"]],
        *[env["logo"] for env in data["programmation"]["environnements"]],
        *[p["logo"] for p in data["projets"]["liste"]],
        *[f["logo"] for f in data["pied_de_page"]["financeurs"]],
    ]
    for rel in images_a_verifier:
        if not (racine / rel).is_file():
            erreurs.append(f"Image introuvable : {rel}")

    for pastille in data["hero"]["pastilles"]:
        if pastille["accent"] not in ACCENTS_VALIDES:
            erreurs.append(f"Accent invalide dans hero.pastilles : {pastille['accent']}")

    for carte in data["fonctionnalites"]["cartes"]:
        if carte["icone"] not in ICONES_SVG:
            erreurs.append(f"Icône inconnue dans fonctionnalites.cartes : {carte['icone']}")
        if carte["accent"] not in ACCENTS_VALIDES:
            erreurs.append(f"Accent invalide dans fonctionnalites.cartes : {carte['accent']}")

    return erreurs


def rendre_entete(data: dict, prefixe: str) -> str:
    site = data["site"]
    nav = data["navigation"]
    accueil = f"{prefixe}index.html" if prefixe else "./"

    liens_html = []
    liens_mobile = []
    for item in nav["liens"]:
        cible = item["lien"]
        if cible.startswith("#") and prefixe:
            cible = f"{prefixe}{cible}"
        liens_html.append(f'          <li><a {attributs_lien(cible)}>{e(item["libelle"])}</a></li>')
        liens_mobile.append(f'          <a {attributs_lien(cible)}>{e(item["libelle"])}</a>')

    action = nav["action"]
    liens_mobile.append(
        f'          <a class="bouton bouton-accent bouton-petit" {attributs_lien(action["lien"])}>'
        f'{e(action["libelle"])}</a>'
    )

    return f"""  <header class="entete">
    <div class="conteneur entete-interieur">
      <a class="marque" href="{e(accueil)}">
        <img src="{e(prefixe + site['logo'])}" alt="Logo {e(site['nom'])}" width="38" height="38">
        <span>{e(site['nom'])}</span>
      </a>
      <nav class="nav-bureau" aria-label="Navigation principale">
        <ul class="nav-liens">
{chr(10).join(liens_html)}
        </ul>
        <a class="bouton bouton-accent bouton-petit" {attributs_lien(action['lien'])}>{e(action['libelle'])}</a>
      </nav>
      <details class="menu-mobile">
        <summary aria-label="Ouvrir le menu">Menu</summary>
        <div class="menu-mobile-panneau">
{chr(10).join(liens_mobile)}
        </div>
      </details>
    </div>
  </header>"""


def rendre_pied_de_page(data: dict, prefixe: str) -> str:
    site = data["site"]
    pied = data["pied_de_page"]
    lien_conf = f"{prefixe}confidentialite/"

    liens_doc = "\n".join(
        f'          <li><a {attributs_lien(item["lien"])}>{e(item["libelle"])}</a></li>'
        for item in pied["liens"]
    )
    financeurs = "\n".join(
        f'        <img src="{e(prefixe + f["logo"])}" alt="{e(f["alt"])}" loading="lazy">'
        for f in pied["financeurs"]
    )

    return f"""  <footer class="pied-de-page" id="contact">
    <div class="conteneur">
      <div class="pied-grille">
        <div>
          <div class="pied-marque">
            <img src="{e(prefixe + site['logo'])}" alt="Logo {e(site['nom'])}" width="36" height="36" loading="lazy">
            <span>{e(site['nom'])}</span>
          </div>
          <p class="pied-slogan">{e(site['slogan'])}</p>
          <p class="pied-financement">{e(pied['financement'])}</p>
        </div>
        <div class="pied-colonne">
          <h3>{e(pied['contact_titre'])}</h3>
          <p>{e(pied['contact_intro'])}</p>
          <p><a href="mailto:{e(pied['email'])}">{e(pied['email'])}</a></p>
        </div>
        <div class="pied-colonne">
          <h3>{e(pied['documentation_titre'])}</h3>
          <ul class="pied-liste">
{liens_doc}
          </ul>
        </div>
      </div>
      <div class="financeurs-bandeau" aria-label="Partenaires et financeurs">
{financeurs}
      </div>
      <div class="pied-bas">
        <span>{e(pied['copyright'])}</span>
        <a href="{e(lien_conf)}">{e(data['confidentialite']['titre'])}</a>
      </div>
    </div>
  </footer>"""


def rendre_layout(
    data: dict,
    *,
    titre: str,
    description: str,
    url_canonique: str,
    contenu_main: str,
    prefixe: str = "",
) -> str:
    site = data["site"]
    og_image = f"{site['url'].rstrip('/')}/{site['image_partage']}"
    verif = (
        f'\n  <meta name="google-site-verification" content="{e(site["google_site_verification"])}">'
        if site.get("google_site_verification")
        else ""
    )

    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(titre)}</title>
  <meta name="description" content="{e(description)}">
  <link rel="canonical" href="{e(url_canonique)}">
  <link rel="icon" href="{e(prefixe + site['favicon'])}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="fr_FR">
  <meta property="og:site_name" content="{e(site['nom'])}">
  <meta property="og:title" content="{e(titre)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(url_canonique)}">
  <meta property="og:image" content="{e(og_image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(titre)}">
  <meta name="twitter:description" content="{e(description)}">
  <meta name="twitter:image" content="{e(og_image)}">{verif}
  <link rel="stylesheet" href="{e(prefixe)}assets/css/style.css">
</head>
<body>
  <a class="lien-evitement" href="#contenu">Aller au contenu principal</a>
{rendre_entete(data, prefixe)}
  <main id="contenu">
{contenu_main}
  </main>
{rendre_pied_de_page(data, prefixe)}
</body>
</html>
"""


def rendre_accueil(data: dict) -> str:
    hero = data["hero"]
    la_carte = data["la_carte"]
    fonc = data["fonctionnalites"]
    prog = data["programmation"]
    specs = data["specifications"]
    projets = data["projets"]
    tester = data["tester"]

    pastilles = "\n".join(
        f'          <li class="pastille pastille-{e(p["accent"])}">{e(p["texte"])}</li>'
        for p in hero["pastilles"]
    )
    actions = "\n".join(
        f'          <a class="bouton bouton-{e(a["style"])}" {attributs_lien(a["lien"])}>{e(a["libelle"])}</a>'
        for a in hero["actions"]
    )
    paragraphes_carte = "\n".join(f"          <p>{e(p)}</p>" for p in la_carte["paragraphes"])
    photos_carte = "\n".join(
        f"""          <figure class="photo-figure">
            <img src="{e(ph['image'])}" alt="{e(ph['alt'])}" loading="lazy">
            <figcaption>{e(ph['legende'])}</figcaption>
          </figure>"""
        for ph in la_carte["photos"]
    )
    cartes_fonc = "\n".join(
        f"""        <article class="carte-fonctionnalite">
          <div class="icone-badge accent-{e(c['accent'])}">
            {ICONES_SVG[c['icone']]}
          </div>
          <h3>{e(c['titre'])}</h3>
          <p class="sous-titre">{e(c['sous_titre'])}</p>
          <p>{e(c['texte'])}</p>
        </article>"""
        for c in fonc["cartes"]
    )
    cartes_prog = "\n".join(
        f"""        <article class="carte-environnement">
          <img src="{e(env['logo'])}" alt="{e(env['titre'])}" loading="lazy">
          <h3>{e(env['titre'])}</h3>
          <p>{e(env['description'])}</p>
          <a class="bouton bouton-secondaire bouton-petit" {attributs_lien(env['lien'])}>{e(env['bouton'])}</a>
        </article>"""
        for env in prog["environnements"]
    )
    lignes_specs = "\n".join(
        f"""            <tr>
              <th scope="row">{e(ligne['cle'])}</th>
              <td>{e(ligne['valeur'])}</td>
            </tr>"""
        for ligne in specs["lignes"]
    )
    cartes_projets = "\n".join(
        f"""        <article class="carte-projet">
          <div class="projet-logo-cadre">
            <img src="{e(pr['logo'])}" alt="{e(pr['nom'])}" loading="lazy">
          </div>
          <h3>{e(pr['nom'])}</h3>
          <p>{e(pr['description'])}</p>
          <a class="bouton bouton-secondaire bouton-petit" {attributs_lien(pr['lien'])}>En savoir plus</a>
        </article>"""
        for pr in projets["liste"]
    )

    main = f"""    <section class="hero">
      <div class="conteneur hero-grille">
        <div>
          <p class="hero-surtitre">{e(hero['sur_titre'])}</p>
          <h1>{e(hero['titre'])}</h1>
          <p class="hero-soustitre">{e(hero['sous_titre'])}</p>
          <ul class="pastilles">
{pastilles}
          </ul>
          <div class="hero-actions">
{actions}
          </div>
        </div>
        <div class="hero-visuel">
          <img src="{e(hero['image'])}" alt="{e(hero['image_alt'])}" width="420" height="420">
        </div>
      </div>
    </section>

    <section class="section" id="la-carte">
      <div class="conteneur carte-grille">
        <div class="carte-texte">
          <div class="section-entete">
            <h2>{e(la_carte['titre'])}</h2>
          </div>
{paragraphes_carte}
          <p class="carte-accroche">{e(la_carte['accroche'])}</p>
        </div>
        <div class="photos-carte">
{photos_carte}
        </div>
      </div>
    </section>

    <section class="section section-alternee" id="fonctionnalites">
      <div class="conteneur">
        <div class="section-entete">
          <h2>{e(fonc['titre'])}</h2>
          <p>{e(fonc['sous_titre'])}</p>
        </div>
        <div class="grille-fonctionnalites">
{cartes_fonc}
        </div>
      </div>
    </section>

    <section class="section" id="programmation">
      <div class="conteneur">
        <div class="section-entete">
          <h2>{e(prog['titre'])}</h2>
          <p>{e(prog['sous_titre'])}</p>
        </div>
        <div class="grille-programmation">
{cartes_prog}
        </div>
      </div>
    </section>

    <section class="section section-alternee" id="specifications">
      <div class="conteneur">
        <div class="section-entete">
          <h2>{e(specs['titre'])}</h2>
          <p>{e(specs['sous_titre'])}</p>
        </div>
        <div class="specs-cadre">
          <table class="specs-tableau">
            <tbody>
{lignes_specs}
            </tbody>
          </table>
        </div>
        <div class="specs-pied">
          <a class="bouton bouton-primaire" {attributs_lien(specs['bouton_wiki']['lien'])}>{e(specs['bouton_wiki']['libelle'])}</a>
        </div>
      </div>
    </section>

    <section class="section" id="projets">
      <div class="conteneur">
        <div class="section-entete">
          <h2>{e(projets['titre'])}</h2>
          <p>{e(projets['sous_titre'])}</p>
        </div>
        <div class="grille-projets">
{cartes_projets}
        </div>
      </div>
    </section>

    <section class="section" id="tester">
      <div class="conteneur">
        <div class="bandeau-tester">
          <div class="bandeau-tester-texte">
            <h2>{e(tester['titre'])}</h2>
            <p>{e(tester['texte'])}</p>
          </div>
          <div class="bandeau-tester-actions">
            <a class="bouton bouton-accent" href="mailto:{e(tester['email'])}">{e(tester['libelle_bouton'])}</a>
            <span class="bandeau-email">{e(tester['email'])}</span>
          </div>
        </div>
      </div>
    </section>"""

    return rendre_layout(
        data,
        titre=data["site"]["titre"],
        description=data["site"]["description"],
        url_canonique=f"{data['site']['url'].rstrip('/')}/",
        contenu_main=main,
        prefixe="",
    )


def rendre_confidentialite(data: dict) -> str:
    conf = data["confidentialite"]
    blocs = []
    for sec in conf["sections"]:
        paragraphes = "\n".join(f"        <p>{e(p)}</p>" for p in sec["paragraphes"])
        blocs.append(f"        <h2>{e(sec['titre'])}</h2>\n{paragraphes}")

    main = f"""    <section class="page-texte">
      <div class="conteneur page-texte-interieur">
        <a class="retour-accueil" href="../">&larr; Retour à l'accueil</a>
        <h1>{e(conf['titre'])}</h1>
{chr(10).join(blocs)}
      </div>
    </section>"""

    return rendre_layout(
        data,
        titre=f"{conf['titre']} — {data['site']['nom']}",
        description=conf["description"],
        url_canonique=f"{data['site']['url'].rstrip('/')}/confidentialite/",
        contenu_main=main,
        prefixe="../",
    )


def build(racine: Path = RACINE, dossier_dist: Path = DOSSIER_DIST) -> None:
    contenu_path = racine / "data" / "contenu.json"
    data = json.loads(contenu_path.read_text(encoding="utf-8"))

    erreurs = valider_contenu(data, racine)
    if erreurs:
        for err in erreurs:
            print(f"ERREUR : {err}", file=sys.stderr)
        raise SystemExit(1)

    if dossier_dist.exists():
        shutil.rmtree(dossier_dist)
    dossier_dist.mkdir(parents=True)

    (dossier_dist / "index.html").write_text(rendre_accueil(data), encoding="utf-8")

    dossier_conf = dossier_dist / "confidentialite"
    dossier_conf.mkdir()
    (dossier_conf / "index.html").write_text(rendre_confidentialite(data), encoding="utf-8")

    shutil.copytree(racine / "assets", dossier_dist / "assets")

    cname = racine / "CNAME"
    if cname.is_file():
        shutil.copy2(cname, dossier_dist / "CNAME")

    (dossier_dist / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    build()
    print(f"Site généré dans {DOSSIER_DIST}")
