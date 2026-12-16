---
target: Fiche praticien
title: Fiche praticien
url: https://www.annuaire-tsa.fr/praticien/1
total_score: 26
max_score: 40
p0_count: 0
p1_count: 2
p2_count: 1
p3_count: 1
slug: app-pages-praticien-id-vue
timestamp: 2026-12-01T16-41-50Z
---

Method: dual-agent (A: 00e3994b-d7cf-409a-aa6b-470f8cacb985 · B: 80118561-c95f-4964-ace7-c59dad4956bf)

# Critique — Fiche praticien

## Design Health Score: 26/40 (Acceptable)

| # | Heuristic | Score | Key Issue |
|---|-----------|-------|-----------|
| 1 | Visibility of System Status | 3 | — |
| 2 | Match System / Real World | 3 | — |
| 3 | User Control and Freedom | 2 | Formulaire Écrire sans Annuler clair |
| 4 | Consistency and Standards | 3 | — |
| 5 | Error Prevention | 3 | — |
| 6 | Recognition Rather Than Recall | 3 | — |
| 7 | Flexibility and Efficiency | 2 | Pas de tel sticky |
| 8 | Aesthetic and Minimalist Design | 2 | 6 actions contribution |
| 9 | Error Recovery | 3 | — |
| 10 | Help and Documentation | 2 | RPPS sans glossaire |

## Design Specificity
Chrome indigo/SaaS + rainbow générique ; sérieux YMYL surtout dans le texte.
Detect: `[]` regex-only .vue (undercount). Overlay prod mixed content. Screenshots timeout.

## What's Working
1. Ordre Contact → Localisation → Infos
2. Copy RGPD / pas d'email public
3. Toolbar a11y + `tel:` actionnable

## Priority Issues
- **[P1]** Zone contribution : 6 actions ; CTA indigo « Corriger » plus fort que Signaler — `/impeccable distill`
- **[P1]** « Avis de la communauté » = compteur de confirmations — `/impeccable clarify`
- **[P2]** Formulaire Écrire sans sortie évidente ; mobile pousse tel hors viewport — `/impeccable harden`
- **[P3]** Emoji H2 + décor vs ton sanitaire — `/impeccable quieter`
