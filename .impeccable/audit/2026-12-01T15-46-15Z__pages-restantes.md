---
target: pages restantes
p3_count: 3
total_score: 14
max_score: 20
p0_count: 0
p1_count: 1
p2_count: 4
title: "Annuaire TSA — audit complément"
target_identity: "file:/mnt/stockage/Téléchargements/TSA/annuaire-tsa-nuxt/pages-restantes"
timestamp: 2026-12-01T15-46-15Z
slug: pages-restantes
---
### Audit Health Score (complément pages restantes)

| # | Dimension | Score | Key Finding |
|---|-----------|-------|-------------|
| 1 | Accessibility | 3 | Labels/ARIA solides (asso, CRA, signaler, vidéos facade) ; gradient-text + tel non formatés en liste asso |
| 2 | Performance | 3 | Prérendu ressources ; VideoFacade (pas d’iframe YouTube au chargement) |
| 3 | Theming | 2 | Même système ; heroes pastels + gradient-text répétés |
| 4 | Responsive Design | 3 | Listes/cartes OK ; filtres services asso très denses |
| 5 | Implementation Integrity | 3 | Peu de nouveaux tells (4× gradient-text) ; pages légales/RGPD exemplaires |
| **Total** | | **14/20** | **Good** |

### Implementation Integrity Verdict
**Pass.** Les pages restantes prolongent le même système que l’accueil. Les nouveaux findings détecteur se limitent au gradient-text déjà connu. Pas de dark-mode ; mode contraste + FALC présents. Admin/`/stats` hors scope public (redirect 301).

### Executive Summary
- Score complément : **14/20** (Good) — un cran au-dessus de la vague 1 grâce aux pages Read (mentions, données)
- Issues nouveaux : **0 P0**, **1 P1**, **4 P2**, **3 P3**
- Couverture : associations (+fiche +suggérer), CRA, ressources livres/vidéos (+suggérer livre), ville, signaler, mentions, remerciements, données-praticiens ; maintenance/stats notés

### Par page

**Associations `/associations`** — Good
- aria-label recherche/département, `aria-pressed` services, contacts hors carte (tel/mail/site)
- P2 : ~12 pastilles services + select 100 depts = scroll long avant résultats
- P2 : téléphones bruts `0767258808` (liste) vs formatés ailleurs
- P3 : gradient-text « TSA en France »
- Note domaine : emails asso **publics** (volontaire, ≠ emails praticiens)

**Fiche `/association/280`** — Acceptable→Good
- Structure proche fiche praticien
- P1 : bloc Localisation peut afficher un téléphone si `adresse` contient un n° (données) → UI ne distingue pas adresse vs contact
- Contact répète le tel ; Localisation redondante / trompeuse si adresse sale

**Suggérer association** — Good
- Labels, `aria-invalid` email/site, honeypot

**CRA `/cra`** — Good
- Recherche + filtre catégorie labellisés ; emojis souvent `aria-hidden`
- P3 : gradient-text hero ; avatars gradient par type (intentionnels)

**Ressources livres** — Good
- Nav rubriques, recherche labellisée, h2/h3 clairs
- P3 : gradient-text

**Ressources vidéos** — Good
- `VideoFacade` : clic explicite + aria-label « contacte YouTube » (excellent)
- P3 : gradient-text

**Suggérer livre** — Good (formulaire simple labellisé)

**Ville `/ville/marseille`** — Good (même pattern liste praticiens)

**Signaler `?id=224`** — Good
- Motif + détails labellisés ; email optionnel expliqué
- (Champs conditionnels « infos incorrectes » non exercés dans ce pass)

**Mentions / Remerciements / Données praticiens** — Excellent (mode Read)
- Hiérarchie claire, liens utiles, RGPD lisible
- Pas de findings détecteur

**Hors audit UI**
- `/ressources` → 301 livres (OK)
- `/stats` → 301 admin (OK)
- `/maintenance` hors mode → contenu accueil (OK)

### Detailed Findings (nouveaux / spécifiques)

**[P1] Localisation association = parfois un téléphone**
- Location: `association/[id].vue` L197–204 + données `adresse`
- Category: Implementation Integrity / Clarify
- Impact: le titre « Localisation » promet une adresse ; affiche un tel → confusion
- Recommendation: n’afficher Localisation que si adresse/ville réelles ; formater tel uniquement dans Contact ; nettoyer données
- Suggested command: `/impeccable clarify` + évent. harden données

**[P2] Filtres services associations très denses**
- Location: `associations/index.vue`
- Category: Responsive / Distill
- Impact: mobile : beaucoup de pastilles avant la 1ʳᵉ asso
- Recommendation: « Plus de filtres » / collapse
- Suggested command: `/impeccable adapt` ou `/impeccable distill`

**[P2] Téléphones associations non formatés en liste**
- Location: cartes associations
- Category: Clarify
- Impact: lecture difficile (`0767258808`)
- Recommendation: réutiliser `formatTelephoneAffichage`
- Suggested command: `/impeccable clarify`

**[P2] Gradient-text répété (asso, CRA, livres, vidéos)**
- Detector: 4 warnings
- Category: A11y / Integrity
- Impact: même risque contraste que le hero accueil
- Recommendation: traiter avec le P1 vague 1 (typeset global heroes)
- Suggested command: `/impeccable typeset`

**[P2] Liens contact avec emoji dans le nom accessible**
- Location: listes/fiches asso (`📞`, `✉️`, `🔗`)
- Category: A11y polish
- Impact: bruit lecteur d’écran
- Recommendation: `aria-hidden` sur emoji + aria-label texte
- Suggested command: `/impeccable polish`

**[P3] Emails associations visibles**
- Impact: OK métier asso (contact public) ; documenter pour ne pas « corriger » comme fuite praticien
- Suggested command: `/impeccable document`

**[P3] Pages légales longues sans TOC**
- Location: `donnees-praticiens`, `mentions`
- Category: Read polish
- Impact: navigation interne difficile
- Recommendation: sommaire ancré optionnel
- Suggested command: `/impeccable layout`

### Patterns & Systemic Issues
- Heroes pastels + barre arc-en-ciel + gradient-text = template transversal
- Listes (praticiens / asso / CRA) : même UX filtres — densifier mobile une fois pour toutes
- Formulaires (suggérer / signaler) : pattern a11y déjà bon à répliquer

### Positive Findings
- VideoFacade privacy-aware
- `/donnees-praticiens` excellent (droits, base légale, clarté)
- Associations : contacts séparés de la carte
- CRA : emojis décoratifs souvent masqués
- Redirects `/ressources` et `/stats` corrects

### Recommended Actions
1. **[P1] `/impeccable clarify`** — fiche association (Localisation vs Contact)
2. **[P2] `/impeccable typeset`** — heroes gradient (avec vague 1)
3. **[P2] `/impeccable adapt`** — filtres associations mobile
4. **[P2] `/impeccable clarify`** — format téléphone listes asso
5. **[P3] `/impeccable polish`** — aria sur liens emoji
6. **[P3] `/impeccable polish`** — fin de vague
