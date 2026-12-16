---
target: CartePraticien / listes
p3_count: 1
total_score: 26
max_score: 40
p0_count: 0
p1_count: 2
p2_count: 2
title: "Cartes résultats praticiens"
target_identity: "file:/mnt/stockage/Téléchargements/TSA/annuaire-tsa-nuxt/app/components/CartePraticien.vue"
target_fingerprint: "sha256:56da1e41fd40a852a6b1c40191a570c5ff449d1efa5c1be5c2a038adc34d4fbc"
target_path: /mnt/stockage/Téléchargements/TSA/annuaire-tsa-nuxt/app/components/CartePraticien.vue
timestamp: 2026-12-01T16-14-43Z
slug: app-components-cartepraticien-vue
---
Method: dual-agent (A: 59fe9119 · B: cae56524)

### Design Health Score

| # | Heuristic | Score | Key Issue |
|---|-----------|-------|-----------|
| 1 | Visibility of System Status | 3 | Compteur aria-live OK |
| 2 | Match System / Real World | 3 | Langage clair ; « dept » peu glossé |
| 3 | User Control and Freedom | 3 | Effacer filtres OK |
| 4 | Consistency and Standards | 2 | Hauteurs variables ; Praticiens ≠ Associations |
| 5 | Error Prevention | 3 | Pastilles à 0 désactivées |
| 6 | Recognition Rather Than Recall | 3 | Filtres labellisés |
| 7 | Flexibility and Efficiency | 2 | Pas de tri ; biais téléphone |
| 8 | Aesthetic and Minimalist Design | 2 | Badges wrap → jagged list mobile |
| 9 | Error Recovery | 3 | Empty state actionnable |
| 10 | Help and Documentation | 2 | Peu d’aide sur la carte |
| **Total** | | **26/40** | **Correct / perfectible** |

### Design Specificity Verdict
**Spécifique produit, Operate perfectible.** Shell TSA clair ; carte résultat encore « directory générique » + rythme de hauteur cassé surtout mobile.

**LLM :** Hauteurs inégales mobile (P1), rail Appeler dominant vs parcours non-vocal, divergence asso/praticiens.

**Deterministic scan :** 0 finding source (detect + scope layout). URL detect indisponible (pas Chrome). CDP : desktop Δ4px ; mobile 390 Δ150px (188–338).

### Priority issues
1. P1 Hauteurs cartes inégales (mobile)
2. P1 Biais téléphone / rail Appeler
3. P2 Incohérence Praticiens vs Associations
4. P2 Densité filtres desktop
5. P3 Pied de carte fantôme

### Strengths
- Séparation NuxtLink / tel:
- Filtres avec comptes + disable
- Empty state utile
