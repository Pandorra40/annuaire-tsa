"""Catalogues et libellés alignés sur le site Nuxt."""

TYPES_PRATICIENS = (
    "Psychiatre",
    "Pédopsychiatre",
    "Psychologue",
    "Neuropsychologue",
    "Orthophoniste",
    "Ergothérapeute",
    "Psychomotricien",
    "Structure",
)

AGES_OPTIONS = ("Enfant", "Adolescent", "Adulte")

DELAIS_PRATICIEN = (
    "Disponible",
    "Quelques semaines",
    "1 à 3 mois",
    "3 à 6 mois",
    "Plus de 6 mois",
)

TYPES_ASSOCIATION = (
    "Association de familles",
    "Association de personnes concernées",
    "Association de professionnels",
)

CATEGORIES_LIVRE = (
    "témoignage",
    "guide pratique",
    "scientifique",
    "jeunesse",
    "roman",
)

MOTIF_RETRAIT = "Je suis ce praticien et je demande le retrait de ma fiche"
MOTIF_RETRAIT_ASSOCIATION = "Je représente cette association et je demande le retrait de la fiche"
MOTIF_CORRECTION = "Informations incorrectes (adresse, téléphone…)"

MOTIFS_PRATICIEN = (
    MOTIF_RETRAIT,
    MOTIF_CORRECTION,
    "Praticien n'exerce plus",
    "Praticien n'est pas spécialisé TSA",
    "Cabinet fermé",
    "Doublon",
    "Autre",
)

MOTIFS_ASSOCIATION = (
    MOTIF_RETRAIT_ASSOCIATION,
    MOTIF_CORRECTION,
    "Association n'existe plus",
    "Doublon",
    "Autre",
)

MSG_RPPS_OBLIGATOIRE = (
    "Le numéro RPPS ou ADELI est obligatoire. Sans identifiant, la fiche ne peut pas être publiée."
)
MSG_CONTACT_OBLIGATOIRE = (
    "Indiquez un téléphone ou un site web : sans moyen de contact, la fiche ne peut pas être publiée."
)

SEUIL_MOTS_FICHE_ASSOCIATION = 25
SEUIL_VILLE_HUB = 5
PAGE_SIZE = 20

DEPARTEMENTS = {
    "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes-de-Haute-Provence", "05": "Hautes-Alpes",
    "06": "Alpes-Maritimes", "07": "Ardèche", "08": "Ardennes", "09": "Ariège", "10": "Aube",
    "11": "Aude", "12": "Aveyron", "13": "Bouches-du-Rhône", "14": "Calvados", "15": "Cantal",
    "16": "Charente", "17": "Charente-Maritime", "18": "Cher", "19": "Corrèze",
    "20": "Corse", "2A": "Corse-du-Sud", "2B": "Haute-Corse",
    "21": "Côte-d'Or",
    "22": "Côtes-d'Armor", "23": "Creuse", "24": "Dordogne", "25": "Doubs", "26": "Drôme",
    "27": "Eure", "28": "Eure-et-Loir", "29": "Finistère",
    "30": "Gard", "31": "Haute-Garonne", "32": "Gers", "33": "Gironde", "34": "Hérault",
    "35": "Ille-et-Vilaine", "36": "Indre", "37": "Indre-et-Loire", "38": "Isère", "39": "Jura",
    "40": "Landes", "41": "Loir-et-Cher", "42": "Loire", "43": "Haute-Loire", "44": "Loire-Atlantique",
    "45": "Loiret", "46": "Lot", "47": "Lot-et-Garonne", "48": "Lozère", "49": "Maine-et-Loire",
    "50": "Manche", "51": "Marne", "52": "Haute-Marne", "53": "Mayenne", "54": "Meurthe-et-Moselle",
    "55": "Meuse", "56": "Morbihan", "57": "Moselle", "58": "Nièvre", "59": "Nord",
    "60": "Oise", "61": "Orne", "62": "Pas-de-Calais", "63": "Puy-de-Dôme", "64": "Pyrénées-Atlantiques",
    "65": "Hautes-Pyrénées", "66": "Pyrénées-Orientales", "67": "Bas-Rhin", "68": "Haut-Rhin", "69": "Rhône",
    "70": "Haute-Saône", "71": "Saône-et-Loire", "72": "Sarthe", "73": "Savoie", "74": "Haute-Savoie",
    "75": "Paris", "76": "Seine-Maritime", "77": "Seine-et-Marne", "78": "Yvelines", "79": "Deux-Sèvres",
    "80": "Somme", "81": "Tarn", "82": "Tarn-et-Garonne", "83": "Var", "84": "Vaucluse",
    "85": "Vendée", "86": "Vienne", "87": "Haute-Vienne", "88": "Vosges", "89": "Yonne",
    "90": "Territoire de Belfort", "91": "Essonne", "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis",
    "94": "Val-de-Marne", "95": "Val-d'Oise", "971": "Guadeloupe", "972": "Martinique",
    "973": "Guyane", "974": "La Réunion", "976": "Mayotte",
}


def nom_departement(num: str) -> str:
    return DEPARTEMENTS.get((num or "").upper(), f"Département {num}")
