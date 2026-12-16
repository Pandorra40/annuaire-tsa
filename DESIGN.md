# Design system — Annuaire TSA

## Personality

Sobre, clair, rassurant. Projet familial / santé (YMYL) : pas de SaaS « purple glow », pas de marketing agressif. Une touche d’arc-en-ciel volontaire sur les heroes (identité du logo infinity) — **intentionnelle**, pas un accident AI.

## Typography

- Accroche : **Figtree** (`--font-display`)
- Corps : **Noto Sans** (`--font-sans`)
- Option a11y : **OpenDyslexic** (mode lecture)
- Auto-hébergées — jamais Google Fonts

## Color

- Neutres teintés indigo (`gray-50`…`900` dans `app/assets/css/main.css`)
- Accent UI : indigo (liens, focus)
- Métiers : couleurs dédiées via `couleurMetier`
- Mode **contraste élevé** (`html.contraste`) à la place d’un dark mode
- Heroes : classe `.text-degrade-hero` — radiant vif (identité logo) ; variantes asso/CRA/vidéo restent plus sobres

## Layout & components

- Max width ~ `max-w-5xl` / `max-w-3xl` selon page
- Cartes blanches, `rounded-2xl`, bordure grise légère
- Listes : corps cliquable + contacts (`tel:` / mailto) **hors** du lien principal
- Formulaires : labels visibles, `aria-invalid`, honeypot
- Mobile : pastilles de filtres **repliables** sous 640px

## Motion

- Léger hover translate/shadow sur cartes
- `prefers-reduced-motion` : coupe pulse / translate décoratifs — **pas** un kill global des transitions d’état

## Do / Don’t

- Do : garder skip link, barre a11y, focus-visible indigo
- Do : formater les téléphones (`formatTelephoneAffichage`)
- Don’t : exposer d’email praticien
- Don’t : remplacer l’arc-en-ciel hero par un aplats « générique » sans décision produit
- Don’t : side-tab (barre latérale seule) — bordure pleine ou fond teinté
