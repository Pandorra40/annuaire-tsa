<!--
  Panneau de recherche et de filtres, partagé par l'accueil et les pages
  département.

  Trois choses le distinguent de ce qui existait :

  1. Chaque groupe porte son intitulé. Les trois rangées de pastilles empilées
     ne disaient pas ce qu'elles triaient — métier, âge, modalité — et
     l'implicite est précisément ce qu'il faut éviter pour un public qui
     inclut des personnes autistes.

  2. Chaque pastille affiche le nombre de fiches qu'elle donnera, et celle qui
     n'en donnerait aucune est désactivée plutôt que de mener à une page vide.
     Le compte est calculé en ignorant la facette à laquelle la pastille
     appartient, sinon toutes les autres tomberaient à zéro dès qu'un choix
     est fait.

  3. Les filtres actifs se retirent un par un, dans une ligne dédiée.

  « Réalise des bilans » a été retenu comme filtre et le tarif écarté, selon
  un test simple : une mauvaise réponse à cette question fait-elle perdre des
  semaines à quelqu'un ? Le tarif reste affiché sur chaque carte — informer
  n'est pas classer, et le site avertit lui-même que les tarifs peuvent avoir
  changé.
-->
<script setup lang="ts">
import type { Praticien } from '~/types/index'
import { TYPES_PRATICIENS, AGES_OPTIONS } from '~/types/index'
import { couleurMetier } from '~/composables/usePraticien'
import {
  docPraticien,
  idPraticien,
  PRATICIEN_SEARCH_PROPERTIES,
  SCHEMA_PRATICIEN,
  suggestionsPraticien
} from '~/search/documents'

const props = defineProps<{
  /** L'ensemble sur lequel porte la recherche, avant filtrage. */
  praticiens: Praticien[]
  /** Placeholder du champ de recherche, propre au contexte. */
  placeholder?: string
}>()

const recherche = defineModel<string>('recherche', { required: true })
const type = defineModel<string>('type', { required: true })
const age = defineModel<string>('age', { required: true })
const tele = defineModel<string>('tele', { required: true })
const bilans = defineModel<string>('bilans', { required: true })

const { correspond, scoreDe, suggestions } = useOramaRecherche(recherche, {
  schema: SCHEMA_PRATICIEN,
  properties: PRATICIEN_SEARCH_PROPERTIES,
  items: () => props.praticiens,
  getId: idPraticien,
  toDocument: docPraticien,
  toSuggestions: suggestionsPraticien
})

/**
 * Un praticien passe-t-il les filtres ? `sauf` permet d'ignorer une facette,
 * pour calculer ce que donnerait chacune de ses pastilles.
 */
function passe(p: Praticien, sauf?: 'type' | 'age' | 'tele' | 'bilans') {
  if (!correspond(p)) return false
  if (sauf !== 'type' && type.value !== 'tous' && p.type !== type.value) return false
  if (sauf !== 'age' && age.value !== 'tous' && !p.ages.includes(age.value)) return false
  if (sauf !== 'tele' && tele.value === 'oui' && !p.teleconsultation) return false
  if (sauf !== 'bilans' && bilans.value === 'oui' && p.fait_bilans !== 1) return false
  return true
}

function compte(sauf: 'type' | 'age' | 'tele' | 'bilans', predicat: (p: Praticien) => boolean) {
  return props.praticiens.filter(p => passe(p, sauf) && predicat(p)).length
}

const comptesType = computed(() => {
  const total = props.praticiens.filter(p => passe(p, 'type')).length
  const parType = Object.fromEntries(
    TYPES_PRATICIENS.map(t => [t, compte('type', p => p.type === t)])
  )
  return { total, parType }
})

const comptesAge = computed(() => ({
  total: props.praticiens.filter(p => passe(p, 'age')).length,
  parAge: Object.fromEntries(AGES_OPTIONS.map(a => [a, compte('age', p => p.ages.includes(a))]))
}))

const compteTele = computed(() => compte('tele', p => !!p.teleconsultation))
const compteBilans = computed(() => compte('bilans', p => p.fait_bilans === 1))

const filtresActifs = computed(() => {
  const actifs: Array<{ libelle: string, retirer: () => void }> = []
  if (recherche.value.trim()) actifs.push({ libelle: `« ${recherche.value.trim()} »`, retirer: () => recherche.value = '' })
  if (type.value !== 'tous') actifs.push({ libelle: type.value, retirer: () => type.value = 'tous' })
  if (age.value !== 'tous') actifs.push({ libelle: age.value, retirer: () => age.value = 'tous' })
  if (tele.value === 'oui') actifs.push({ libelle: 'Téléconsultation', retirer: () => tele.value = 'tous' })
  if (bilans.value === 'oui') actifs.push({ libelle: 'Réalise des bilans', retirer: () => bilans.value = 'tous' })
  return actifs
})

function toutEffacer() {
  recherche.value = ''
  type.value = 'tous'
  age.value = 'tous'
  tele.value = 'tous'
  bilans.value = 'tous'
}

defineExpose({ passe, scoreDe, toutEffacer })

// max-sm: la cible tactile passe à 44px sous 640px, sans rien changer au-delà —
// en dessous, px-3 py-1.5 restait sous le minimum recommandé (environ 30px).
const CLASSE_PASTILLE = 'px-3 py-1.5 max-sm:min-h-11 max-sm:px-4 max-sm:text-sm rounded-full text-xs font-medium border transition-colors disabled:opacity-55 disabled:cursor-not-allowed focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600'
const CLASSE_ACTIVE = 'bg-gray-900 text-white border-gray-900'
const CLASSE_INACTIVE = 'bg-white text-gray-700 border-gray-200 hover:border-gray-400'
// disabled:opacity-55 plutôt que 40 : les pastilles vides restaient presque illisibles.

/** Pastilles repliées sur mobile (`hidden sm:block`) ; le bouton sm:hidden les ouvre. */
const pastillesOuvertes = ref(false)
</script>

<template>
  <div class="bg-white rounded-2xl shadow-sm border border-gray-200 p-5">
    <div class="mb-5">
      <ChampRechercheOrama
        v-model="recherche"
        :suggestions="suggestions"
        :placeholder="placeholder ?? 'ex. orthophoniste Lyon, Bordeaux, 33…'"
        label="Rechercher un praticien"
        aria-label="Rechercher un praticien par métier, ville, département ou nom"
        aide="Plusieurs mots = tous présents (ex. métier + ville). Cherche aussi dans le nom, le département et les rubriques de la fiche."
      />
    </div>

    <button
      type="button"
      class="sm:hidden w-full flex items-center justify-between px-3 py-2.5 mb-3 text-sm font-semibold text-gray-800 border border-gray-200 rounded-xl bg-gray-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
      :aria-expanded="pastillesOuvertes"
      @click="pastillesOuvertes = !pastillesOuvertes"
    >
      <span>Filtres{{ filtresActifs.length ? ` (${filtresActifs.length})` : '' }}</span>
      <span aria-hidden="true">{{ pastillesOuvertes ? '▴' : '▾' }}</span>
    </button>

    <div class="space-y-4" :class="pastillesOuvertes ? 'block' : 'hidden sm:block'">
      <div>
        <span class="block text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">Métier</span>
        <div class="flex flex-wrap gap-2">
          <button type="button" :class="[CLASSE_PASTILLE, type === 'tous' ? CLASSE_ACTIVE : CLASSE_INACTIVE]" :aria-pressed="type === 'tous'" @click="type = 'tous'">
            Tous <span class="tabular-nums">{{ comptesType.total }}</span>
          </button>
          <button
            v-for="t in TYPES_PRATICIENS"
            :key="t"
            type="button"
            :class="[CLASSE_PASTILLE, type === t ? 'text-white border-transparent' : CLASSE_INACTIVE]"
            :style="type === t ? { background: couleurMetier(t) } : null"
            :aria-pressed="type === t"
            :disabled="comptesType.parType[t] === 0 && type !== t"
            @click="type = type === t ? 'tous' : t"
          >
            {{ t }} <span class="tabular-nums">{{ comptesType.parType[t] }}</span>
          </button>
        </div>
      </div>

      <div>
        <span class="block text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">Public reçu</span>
        <div class="flex flex-wrap gap-2">
          <button type="button" :class="[CLASSE_PASTILLE, age === 'tous' ? CLASSE_ACTIVE : CLASSE_INACTIVE]" :aria-pressed="age === 'tous'" @click="age = 'tous'">
            Tous âges <span class="tabular-nums">{{ comptesAge.total }}</span>
          </button>
          <button
            v-for="a in AGES_OPTIONS"
            :key="a"
            type="button"
            :class="[CLASSE_PASTILLE, age === a ? CLASSE_ACTIVE : CLASSE_INACTIVE]"
            :aria-pressed="age === a"
            :disabled="comptesAge.parAge[a] === 0 && age !== a"
            @click="age = age === a ? 'tous' : a"
          >
            {{ a }} <span class="tabular-nums">{{ comptesAge.parAge[a] }}</span>
          </button>
        </div>
      </div>

      <div>
        <span class="block text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">Ce que propose le praticien</span>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            :class="[CLASSE_PASTILLE, bilans === 'oui' ? CLASSE_ACTIVE : CLASSE_INACTIVE]"
            :aria-pressed="bilans === 'oui'"
            :disabled="compteBilans === 0 && bilans !== 'oui'"
            @click="bilans = bilans === 'oui' ? 'tous' : 'oui'"
          >
            Réalise des bilans <span class="tabular-nums">{{ compteBilans }}</span>
          </button>
          <button
            type="button"
            :class="[CLASSE_PASTILLE, tele === 'oui' ? CLASSE_ACTIVE : CLASSE_INACTIVE]"
            :aria-pressed="tele === 'oui'"
            :disabled="compteTele === 0 && tele !== 'oui'"
            @click="tele = tele === 'oui' ? 'tous' : 'oui'"
          >
            Téléconsultation <span class="tabular-nums">{{ compteTele }}</span>
          </button>
        </div>
      </div>
    </div>

    <div class="flex items-center gap-2 flex-wrap pt-4 mt-4 border-t border-gray-100">
      <span class="text-xs font-semibold text-gray-500">
        {{ filtresActifs.length ? 'Filtres actifs :' : 'Aucun filtre — toutes les fiches sont affichées.' }}
      </span>
      <span
        v-for="f in filtresActifs"
        :key="f.libelle"
        class="inline-flex items-center gap-1 bg-indigo-50 border border-indigo-100 text-indigo-700 rounded-full pl-3 pr-1 py-1 text-xs font-semibold"
      >
        {{ f.libelle }}
        <button type="button" class="px-1 leading-none text-sm hover:text-indigo-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 rounded" :aria-label="`Retirer le filtre ${f.libelle}`" @click="f.retirer()">×</button>
      </span>
      <button v-if="filtresActifs.length" type="button" class="ml-auto text-xs text-gray-500 underline hover:text-gray-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 rounded" @click="toutEffacer">
        Tout effacer
      </button>
    </div>
  </div>
</template>
