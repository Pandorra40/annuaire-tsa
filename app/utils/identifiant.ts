// Les professions du répertoire ont basculé d'ADELI vers le RPPS en 2024 — les
// psychologues le 3 juin. La colonne porte donc les deux formats le temps de la
// reprise, et l'étiquette suit le numéro : 11 chiffres pour un RPPS, 9 pour un
// ADELI. Annoncer « N° ADELI » devant un RPPS se voit immédiatement du praticien
// qui relit sa fiche.
// Le type de la fiche est nécessaire, pas seulement la longueur : un FINESS de
// structure fait neuf chiffres, exactement comme un ADELI de praticien. Sans lui,
// un centre verrait s'afficher « N° ADELI », qui désigne une personne physique.
export function libelleIdentifiant(num: string, type?: string) {
  if (type === 'Structure') {
    if (/^\d{14}$/.test(num)) return 'N° SIRET'
    if (/^\d{9}$/.test(num)) return 'N° FINESS'
    return 'Identifiant'
  }
  if (/^\d{11}$/.test(num)) return 'N° RPPS'
  if (/^\d{9}$/.test(num)) return 'N° ADELI'
  return 'Identifiant'
}
