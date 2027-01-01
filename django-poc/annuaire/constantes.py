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

SERVICES_ASSOCIATIONS = (
    "Rencontres / échanges",
    "Activités",
    "Information",
    "Formation / sensibilisation",
    "Information sur les démarches administratives",
    "Guidance parentale",
    "Accompagnement éducatif",
    "Groupe d'habiletés sociales",
    "Information et accompagnement juridique",
    "Répit",
    "Groupe fratrie",
    "Groupe de parole",
)

CATEGORIES_LIVRE_FILTRE = (
    "témoignage",
    "guide pratique",
    "scientifique",
    "bd",
    "jeunesse",
    "roman",
)

LIMITROPHES = {
    "01": ["39", "71", "69", "38", "73", "74"], "02": ["59", "60", "77", "51", "08", "80"],
    "03": ["18", "58", "71", "42", "63", "23"], "04": ["05", "26", "84", "83", "06"],
    "05": ["38", "73", "26", "04"], "06": ["04", "83"],
    "07": ["26", "38", "42", "43", "48", "30", "84"], "08": ["02", "51", "55"],
    "09": ["31", "11", "66"], "10": ["77", "51", "52", "21", "89"],
    "11": ["09", "31", "81", "34", "66"], "12": ["46", "15", "48", "30", "34", "81", "82"],
    "13": ["84", "83", "30"], "14": ["50", "61", "27", "76"],
    "15": ["19", "63", "43", "48", "12", "46"], "16": ["79", "86", "87", "24", "17"],
    "17": ["85", "79", "16", "24", "33"], "18": ["41", "45", "58", "03", "23", "36"],
    "19": ["23", "87", "24", "46", "15", "63"], "21": ["89", "10", "52", "70", "39", "71", "58"],
    "22": ["29", "56", "35"], "23": ["18", "36", "87", "19", "63", "03"],
    "24": ["16", "87", "19", "46", "47", "33"], "25": ["70", "39", "90"],
    "26": ["38", "05", "84", "30", "07"], "27": ["76", "60", "95", "78", "28", "61", "14"],
    "28": ["27", "78", "91", "45", "41", "72", "61"], "29": ["22", "56"],
    "2A": ["2B"], "2B": ["2A"],
    "30": ["07", "48", "12", "34", "13", "84"], "31": ["65", "32", "82", "81", "11", "09"],
    "32": ["40", "47", "82", "31", "65", "64"], "33": ["17", "24", "47", "40"],
    "34": ["12", "30", "11", "81"], "35": ["22", "56", "44", "49", "53", "50"],
    "36": ["37", "41", "18", "23", "87", "86"], "37": ["72", "41", "36", "86", "49"],
    "38": ["01", "73", "05", "26", "07", "42", "69"], "39": ["25", "70", "21", "71", "01"],
    "40": ["33", "47", "32", "64"], "41": ["28", "45", "18", "36", "37", "72"],
    "42": ["71", "03", "63", "43", "07", "38", "69"], "43": ["63", "42", "07", "48", "15"],
    "44": ["35", "56", "49", "85"], "45": ["77", "89", "58", "18", "41", "28", "91"],
    "46": ["24", "19", "15", "12", "82", "47"], "47": ["33", "24", "46", "82", "32", "40"],
    "48": ["43", "07", "30", "34", "12", "15"], "49": ["44", "35", "53", "72", "37", "86", "79", "85"],
    "50": ["14", "61", "35"], "51": ["02", "08", "55", "52", "10", "77"],
    "52": ["51", "55", "88", "70", "21", "10"], "53": ["35", "50", "61", "72", "49"],
    "54": ["55", "57", "88"], "55": ["08", "51", "52", "88", "54"],
    "56": ["29", "22", "35", "44"], "57": ["54", "67", "88"],
    "58": ["45", "89", "21", "71", "03", "18"], "59": ["62", "02"],
    "60": ["80", "02", "77", "95", "27", "76"], "61": ["50", "14", "27", "28", "72", "53"],
    "62": ["59", "80"], "63": ["03", "42", "43", "15", "19", "23"],
    "64": ["40", "32", "65"], "65": ["64", "32", "31"],
    "66": ["09", "11"], "67": ["57", "88", "68"], "68": ["67", "88", "90"],
    "69": ["01", "38", "42", "71"], "70": ["52", "88", "90", "25", "39", "21"],
    "71": ["21", "39", "01", "69", "42", "03", "58"], "72": ["61", "28", "41", "37", "49", "53"],
    "73": ["74", "01", "38", "05"], "74": ["01", "73"],
    "75": ["92", "93", "94"], "76": ["80", "60", "27", "14"],
    "77": ["02", "51", "10", "89", "45", "91", "94", "93", "95", "60"],
    "78": ["95", "92", "91", "28", "27"], "79": ["85", "49", "86", "16", "17"],
    "80": ["62", "02", "60", "76"], "81": ["12", "34", "11", "31", "82"],
    "82": ["46", "12", "81", "31", "32", "47"], "83": ["13", "84", "04", "06"],
    "84": ["26", "04", "83", "13", "30"], "85": ["44", "49", "79", "17"],
    "86": ["49", "37", "36", "87", "16", "79"], "87": ["86", "36", "23", "19", "24", "16"],
    "88": ["52", "55", "54", "57", "67", "68", "90", "70"], "89": ["77", "10", "21", "58", "45"],
    "90": ["70", "88", "68", "25"], "91": ["78", "92", "94", "77", "45", "28"],
    "92": ["95", "78", "91", "94", "75", "93"], "93": ["95", "77", "94", "75", "92"],
    "94": ["93", "77", "91", "92", "75"], "95": ["60", "77", "93", "92", "78", "27"],
}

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
