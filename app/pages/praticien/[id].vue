<script setup lang="ts">
import type { Praticien } from '~/types/index'
import { initiales, isNew } from '~/composables/usePraticien'
import { jsonLdFilAriane, jsonLdPraticien } from '~/utils/schemaOrg'
import { formatTelephoneAffichage, telephoneHref } from '~/utils/telephone'
import { preparerTexteFiche } from '~/utils/texteFiche'
import { slugVille } from '~/utils/villeSlug'

const route = useRoute()
const router = useRouter()
const id = Number(route.params.id)
const { fetchPraticien, confirmerFiche, envoyerMessage } = useApi()

// « Retour à l'annuaire » : rejoue l'historique si on vient du site
// (restaure pagination + position de défilement), sinon va à l'accueil.
function retourAnnuaire() {
  const prev = import.meta.client ? (window.history.state?.back as string | undefined) : undefined
  if (prev && prev.startsWith('/')) router.back()
  else router.push('/')
}

// Rendu au build pour que les moteurs voient la fiche (SEO) et que le contenu
// s'affiche immédiatement.
const { data, status } = await useAsyncData(`praticien-${id}`, () => fetchPraticien(id))

// La page étant prérendue, son contenu date du dernier build. `refresh()` ne
// suffit pas à le remplacer : il faut relire l'API au montage et servir cette
// version-là. Sans ça, une correction faite dans l'admin — adresse, tarifs,
// notes, activation du formulaire — n'apparaîtrait qu'après avoir régénéré et
// retransféré tout le site.
const fraiche = ref<Praticien | null>(null)

const praticien = computed<Praticien | null>(() => fraiche.value ?? data.value?.[0] ?? null)

const hasNotes = computed(() => !!(praticien.value && (
  praticien.value.types_intervention || praticien.value.bilans || praticien.value.formations
  || praticien.value.experience || praticien.value.modalites || praticien.value.tarifs || praticien.value.autres_infos
)))

const aSecondLieu = computed(() => !!(praticien.value?.ville2 || praticien.value?.departement2))

// Deux liens « Voir tous les praticiens du 31 » côte à côte, pour le même
// département, n'apprenaient rien de plus qu'un seul. On ne les sépare que
// lorsqu'ils mènent réellement ailleurs.
const memeDepartement = computed(() =>
  aSecondLieu.value && !!praticien.value?.departement2
  && praticien.value.departement2 === praticien.value.departement
)

// Les six rubriques nommées, dans un ordre fixe et identique sur toutes les
// fiches. Les tarifs remontent en deuxième position : c'est la question qui
// suit immédiatement « que fait-il ? », et elle était en quatrième.
// autres_infos est traité à part : il peut contenir ses propres sous-titres,
// lui imposer un libellé en ajouterait un par-dessus.
const RUBRIQUES_FICHE = [
  { cle: 'types_intervention', label: 'Types d\'intervention' },
  { cle: 'tarifs', label: 'Tarifs' },
  { cle: 'bilans', label: 'Bilans' },
  { cle: 'formations', label: 'Formations complémentaires' },
  { cle: 'experience', label: 'Expérience' },
  { cle: 'modalites', label: 'Modalités' }
] as const

const rubriquesRemplies = computed(() => {
  const remplies: Array<{ label: string, valeur: string }> = []
  for (const r of RUBRIQUES_FICHE) {
    const valeur = praticien.value?.[r.cle]
    if (valeur) remplies.push({ label: r.label, valeur: preparerTexteFiche(valeur) })
  }
  return remplies
})

const autresInfosAffiche = computed(() =>
  praticien.value?.autres_infos ? preparerTexteFiche(praticien.value.autres_infos) : ''
)

function adresseComplete(adresse?: string | null, ville?: string | null, departement?: string | null) {
  return [adresse, ville, departement ? `(${departement})` : ''].filter(Boolean).join(', ') || 'Adresse non renseignée'
}

onMounted(async () => {
  try {
    const reponse = await fetchPraticien(id)
    if (reponse?.[0]) fraiche.value = reponse[0]
  } catch {
    // Réseau indisponible : on garde la version du prérendu, déjà affichée.
  }
})

usePageSeo({
  title: computed(() => praticien.value ? `${praticien.value.nom} — Annuaire TSA` : 'Fiche praticien — Annuaire TSA'),
  description: computed(() => praticien.value ? echapperMeta(descriptionPraticien(praticien.value)) : ''),
  path: computed(() => `/praticien/${id}`)
})

// JSON-LD fiche + fil d'Ariane. Uniquement des champs déjà affichés.
useHead({
  script: computed(() => {
    if (!praticien.value) return []
    return [
      {
        key: 'ld-praticien',
        type: 'application/ld+json',
        innerHTML: JSON.stringify(jsonLdPraticien(praticien.value))
      },
      {
        key: 'ld-breadcrumb-praticien',
        type: 'application/ld+json',
        innerHTML: JSON.stringify(jsonLdFilAriane([
          { name: 'Accueil', path: '/' },
          { name: praticien.value.nom, path: `/praticien/${praticien.value.id}` }
        ]))
      }
    ]
  })
})

const alreadyVoted = ref(false)
const voteCount = ref(0)
const voteThanks = ref(false)
const voteError = ref('')
const copied = ref(false)
const copyError = ref('')
const shareUrl = computed(() => encodeURIComponent(import.meta.client ? window.location.href : ''))
let copiedTimer: ReturnType<typeof setTimeout> | null = null

async function partager() {
  copyError.value = ''
  const url = window.location.href
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(url)
    } else {
      const ta = document.createElement('textarea')
      ta.value = url
      ta.setAttribute('readonly', '')
      ta.style.position = 'fixed'
      ta.style.left = '-9999px'
      document.body.appendChild(ta)
      ta.select()
      const ok = document.execCommand('copy')
      document.body.removeChild(ta)
      if (!ok) throw new Error('copy failed')
    }
    copied.value = true
    if (copiedTimer) clearTimeout(copiedTimer)
    copiedTimer = setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {
    copyError.value = 'Copie impossible. Sélectionnez et copiez l’adresse de la page.'
    window.prompt('Copiez ce lien :', url)
  }
}

onUnmounted(() => {
  if (copiedTimer) clearTimeout(copiedTimer)
})

onMounted(() => {
  alreadyVoted.value = localStorage.getItem(`verified_${id}`) === '1'
  if (praticien.value) voteCount.value = praticien.value.confirmations
})

watch(praticien, (val) => {
  if (val) voteCount.value = val.confirmations
})

// ---- Formulaire de contact -------------------------------------------------
// Affiché seulement si le praticien y a consenti. Son adresse n'est jamais
// transmise au navigateur : le serveur ne publie que `contact_actif`, suivi
// comme le reste de la fiche par la relecture au montage ci-dessus.
const contactActif = computed(() => !!praticien.value?.contact_actif)

const formOuvert = ref(false)
const message = reactive({ nom: '', email: '', message: '', hp: '' })
const consentDonnees = ref(false)
const envoi = ref(false)
const envoye = ref(false)
const erreurEnvoi = ref('')
const ouvertureTs = ref(0)

function ouvrirFormulaire() {
  formOuvert.value = true
  ouvertureTs.value = Date.now()
}

function fermerFormulaire() {
  formOuvert.value = false
  erreurEnvoi.value = ''
}

async function envoyer() {
  erreurEnvoi.value = ''
  if (!message.nom.trim() || !message.email.trim() || !message.message.trim()) {
    erreurEnvoi.value = 'Merci de remplir votre nom, votre email et votre message.'
    return
  }
  if (!consentDonnees.value) {
    erreurEnvoi.value = 'Merci de cocher la case avant l’envoi.'
    return
  }
  envoi.value = true
  try {
    await envoyerMessage({
      praticien_id: id,
      nom: message.nom.trim(),
      email: message.email.trim(),
      message: message.message.trim(),
      hp: message.hp,
      elapsed: Date.now() - ouvertureTs.value
    })
    envoye.value = true
  } catch (e) {
    const err = e as { data?: { error?: string } }
    erreurEnvoi.value = err?.data?.error ?? 'L’envoi a échoué. Réessayez dans un instant.'
  } finally {
    envoi.value = false
  }
}

async function confirmer() {
  if (alreadyVoted.value) return
  voteError.value = ''
  alreadyVoted.value = true
  voteThanks.value = true
  localStorage.setItem(`verified_${id}`, '1')
  voteCount.value++
  try {
    await confirmerFiche(id)
  } catch {
    // Rollback : la confirmation locale ne doit pas rester si le serveur a échoué
    voteCount.value--
    localStorage.removeItem(`verified_${id}`)
    alreadyVoted.value = false
    voteThanks.value = false
    voteError.value = 'La confirmation n’a pas pu être enregistrée. Réessayez dans un instant.'
  }
}

// Les professions du répertoire ont basculé d'ADELI vers le RPPS en 2024 — les
// psychologues le 3 juin. La colonne porte donc les deux formats le temps de la
// reprise, et l'étiquette suit le numéro : 11 chiffres pour un RPPS, 9 pour un
// ADELI. Annoncer « N° ADELI » devant un RPPS se voit immédiatement du praticien
// qui relit sa fiche.
// Le type de la fiche est nécessaire, pas seulement la longueur : un FINESS de
// structure fait neuf chiffres, exactement comme un ADELI de praticien. Sans lui,
// un centre verrait s'afficher « N° ADELI », qui désigne une personne physique.
function libelleIdentifiant(num: string, type?: string) {
  if (type === 'Structure') {
    if (/^\d{14}$/.test(num)) return 'N° SIRET'
    if (/^\d{9}$/.test(num)) return 'N° FINESS'
    return 'Identifiant'
  }
  if (/^\d{11}$/.test(num)) return 'N° RPPS'
  if (/^\d{9}$/.test(num)) return 'N° ADELI'
  return 'Identifiant'
}
</script>

<template>
  <div>

    <!-- CHARGEMENT / ERREUR -->
    <section v-if="status === 'pending' && !praticien" class="bg-gray-50 min-h-screen flex justify-center items-center py-16">
      <svg class="animate-spin text-gray-400 w-10 h-10" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
      </svg>
    </section>

    <section v-else-if="status === 'error' || !praticien" class="bg-gray-50 min-h-screen py-16">
      <div class="max-w-3xl mx-auto px-6">
        <button type="button" class="inline-flex items-center gap-2 text-gray-500 hover:text-gray-900 text-sm mb-6 transition-colors font-medium" @click="retourAnnuaire">
          ← Retour à l'annuaire
        </button>
        <div class="bg-red-50 border border-red-200 rounded-2xl p-6 text-red-700">
          Fiche introuvable. Ce praticien n'existe pas ou a été supprimé.
        </div>
      </div>
    </section>

    <template v-else>

      <!-- EN-TÊTE PRATICIEN -->
      <section class="relative overflow-hidden py-14" style="background: linear-gradient(160deg, #f8f4ff 0%, #f0f9ff 40%, #f0fdf4 70%, #fffbeb 100%)">
        <div class="absolute top-0 left-0 right-0 h-1" style="background: linear-gradient(90deg, #f87171, #fb923c, #fbbf24, #4ade80, #60a5fa, #a78bfa, #f472b6)" />
        <div class="absolute inset-0 pointer-events-none" style="background: radial-gradient(ellipse at 80% 50%, rgba(99,102,241,0.07) 0%, transparent 60%)" />

        <div class="relative max-w-4xl mx-auto px-6">
          <button type="button" class="inline-flex items-center gap-2 text-gray-500 hover:text-gray-900 text-sm mb-8 transition-colors font-medium" @click="retourAnnuaire">
            ← Retour à l'annuaire
          </button>

          <div class="flex items-start gap-6">
            <div class="w-20 h-20 rounded-2xl flex items-center justify-center font-black text-white text-2xl shrink-0 shadow-lg" style="background: linear-gradient(135deg, #6366f1, #8b5cf6)">
              {{ initiales(praticien.nom) }}
            </div>

            <div class="flex-1">
              <div class="flex items-center gap-3 flex-wrap mb-2">
                <h1 class="text-3xl font-black text-gray-900">{{ praticien.nom }}</h1>
                <span v-if="isNew(praticien.created_at)" class="px-2.5 py-1 bg-emerald-100 text-emerald-700 text-xs font-bold rounded-full border border-emerald-200">● Nouveau</span>
              </div>
              <p class="text-gray-500 text-lg mb-4">
                {{ praticien.type }} · {{ praticien.ville }}{{ aSecondLieu ? ' + ' + praticien.ville2 : '' }}
                <NuxtLink v-if="praticien.departement" :to="`/departement/${praticien.departement}`" class="hover:text-indigo-600 transition-colors">({{ praticien.departement }})</NuxtLink>
              </p>
              <div class="flex flex-wrap gap-2">
                <span v-for="age in praticien.ages" :key="age" class="px-3 py-1 bg-indigo-100 text-indigo-700 text-sm font-medium rounded-full border border-indigo-200">{{ age }}</span>
                <!-- Affiché uniquement quand la réponse est connue. Une fiche
                     sans information n'affiche rien plutôt qu'un « non » qui
                     n'a jamais été vérifié. -->
                <span v-if="praticien.fait_bilans === 1" class="px-3 py-1 bg-emerald-100 text-emerald-800 text-sm font-semibold rounded-full border border-emerald-200">
                  Réalise des bilans
                </span>
                <span v-else-if="praticien.fait_bilans === 0" class="px-3 py-1 bg-gray-100 text-gray-600 text-sm font-medium rounded-full border border-gray-200">
                  Ne réalise pas de bilans
                </span>
                <span v-if="praticien.teleconsultation" class="px-3 py-1 bg-emerald-100 text-emerald-700 text-sm font-medium rounded-full border border-emerald-200">Téléconsultation</span>
                <span v-if="praticien.delai" class="px-3 py-1 text-sm font-medium rounded-full border" :class="praticien.delai === 'Disponible' ? 'bg-emerald-100 text-emerald-700 border-emerald-200' : 'bg-amber-100 text-amber-700 border-amber-200'">
                  Délai : {{ praticien.delai }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- CONTENU
           Plus de colonne latérale : elle reléguait le contact et la
           localisation à droite, à égalité visuelle avec le partage et le
           signalement, alors que ce sont les deux premières questions qu'on
           se pose en arrivant. L'ordre suit désormais celui des questions
           d'une famille — comment le joindre, où, ce qu'il fait — et les
           actions de contribution descendent en fin de page. -->
      <section class="bg-gray-50 py-10">
        <div class="max-w-4xl mx-auto px-6 space-y-5">

          <!-- Contact -->
          <div class="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
            <h2 class="font-bold text-gray-900 mb-4 flex items-center gap-3">
              <span class="w-9 h-9 rounded-xl bg-indigo-100 flex items-center justify-center text-base" aria-hidden="true">📞</span>
              Contact
            </h2>
            <a v-if="praticien.telephone" :href="telephoneHref(praticien.telephone)" class="flex items-center gap-3 text-indigo-600 font-semibold hover:text-indigo-700 transition-colors mb-3">
              <div class="w-9 h-9 rounded-xl bg-indigo-50 flex items-center justify-center text-sm" aria-hidden="true">📞</div>
              <span class="tabular-nums">{{ formatTelephoneAffichage(praticien.telephone) }}</span>
            </a>
            <p v-else class="text-sm text-gray-500 mb-3">Téléphone non renseigné</p>
            <a v-if="praticien.site_web" :href="praticien.site_web" target="_blank" rel="noopener" class="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3 text-indigo-600 hover:text-indigo-700 transition-colors text-sm">
              <span class="inline-flex items-center gap-3">
                <span class="w-9 h-9 rounded-xl bg-indigo-50 flex items-center justify-center text-sm shrink-0" aria-hidden="true">🔗</span>
                Site web / prise de rendez-vous
              </span>
              <span class="break-all text-gray-500 sm:ml-0 pl-12 sm:pl-0">{{ praticien.site_web.replace(/^https?:\/\//, '') }}</span>
            </a>
            <div v-if="praticien.adeli" class="flex items-center gap-3 text-gray-500 text-sm mt-3">
              <div class="w-9 h-9 rounded-xl bg-gray-100 flex items-center justify-center text-sm" aria-hidden="true">🪪</div>
              <span>{{ libelleIdentifiant(praticien.adeli, praticien.type) }} : {{ praticien.adeli }}</span>
            </div>

            <!-- Mention générale, sur toutes les fiches, plutôt qu'un avertissement
                 nominatif sur celles dont l'activité n'est pas déclarée au répertoire :
                 une fiche peut vieillir sans que son praticien y soit pour quelque
                 chose, et désigner quelques-uns ferait porter un soupçon là où la
                 vérification a conclu l'inverse. -->
            <p class="text-xs text-gray-500 leading-relaxed mt-4 pt-4 border-t border-gray-100">
              <template v-if="praticien.created_at">
                Fiche publiée le {{ new Date(praticien.created_at).toLocaleDateString('fr-FR') }}.
              </template>
              Les informations sont vérifiées au moment de la publication. Les disponibilités et
              les tarifs peuvent avoir changé depuis : confirmez-les auprès du praticien avant de
              vous déplacer.
            </p>

            <!-- FORMULAIRE DE CONTACT (si le praticien y a consenti) -->
            <template v-if="contactActif">
              <div class="border-t border-gray-100 mt-4 pt-4">

                <div v-if="envoye" class="text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-xl p-4 leading-relaxed">
                  <span class="font-semibold">Message envoyé.</span><br>
                  {{ praticien.nom }} vous répondra directement à l’adresse que vous avez indiquée.
                </div>

                <button type="button"
                  v-else-if="!formOuvert"
                  class="w-full py-2.5 border-2 border-indigo-200 text-indigo-700 rounded-xl font-semibold text-sm hover:bg-indigo-50 transition-colors"
                  @click="ouvrirFormulaire"
                >
                  ✉️ Écrire à ce praticien
                </button>

                <form v-else class="space-y-3" @submit.prevent="envoyer">
                  <p class="text-xs text-gray-500 leading-relaxed">
                    Pas besoin d’appeler : votre message lui parvient par email, et sa réponse
                    arrivera dans votre boîte.
                  </p>

                  <div v-if="erreurEnvoi" class="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl p-3" role="alert">
                    ⚠️ {{ erreurEnvoi }}
                  </div>

                  <div>
                    <label for="contact-nom" class="block text-sm font-semibold text-gray-700 mb-1.5">Votre nom</label>
                    <input
                      id="contact-nom"
                      v-model="message.nom"
                      type="text"
                      placeholder="Camille Dupont"
                      maxlength="100"
                      autocomplete="name"
                      class="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm bg-gray-50 text-gray-900 outline-none focus:border-indigo-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 transition-all"
                    >
                  </div>
                  <div>
                    <label for="contact-email" class="block text-sm font-semibold text-gray-700 mb-1.5">Votre adresse email</label>
                    <input
                      id="contact-email"
                      v-model="message.email"
                      type="email"
                      placeholder="vous@exemple.fr"
                      autocomplete="email"
                      class="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm bg-gray-50 text-gray-900 outline-none focus:border-indigo-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 transition-all"
                    >
                  </div>
                  <div>
                    <label for="contact-message" class="block text-sm font-semibold text-gray-700 mb-1.5">Votre message</label>
                    <textarea
                      id="contact-message"
                      v-model="message.message"
                      rows="5"
                      maxlength="2000"
                      placeholder="Ex. : disponibilité pour un premier rendez-vous à Bordeaux"
                      class="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm bg-gray-50 text-gray-900 outline-none focus:border-indigo-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 resize-vertical transition-all"
                    />
                  </div>

                  <!-- Champ piège : hors écran, jamais rempli par un humain -->
                  <input
                    v-model="message.hp"
                    type="text"
                    tabindex="-1"
                    autocomplete="off"
                    aria-hidden="true"
                    class="absolute -left-[9999px] w-px h-px opacity-0"
                  />

                  <label class="flex items-start gap-2 text-xs text-gray-600 leading-relaxed cursor-pointer">
                    <input v-model="consentDonnees" type="checkbox" class="mt-0.5 rounded border-gray-300" />
                    <span>
                      J’accepte que mon nom, mon email et mon message soient transmis à ce
                      praticien pour qu’il puisse me répondre.
                    </span>
                  </label>

                  <div class="flex flex-col sm:flex-row gap-2">
                    <button
                      type="button"
                      class="w-full sm:w-auto px-4 py-2.5 border border-gray-200 text-gray-700 rounded-xl font-semibold text-sm hover:bg-gray-50 transition-colors"
                      @click="fermerFormulaire"
                    >
                      Annuler
                    </button>
                    <button
                      :disabled="envoi"
                      type="submit"
                      class="w-full flex-1 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-semibold text-sm disabled:opacity-50 transition-colors"
                    >
                      {{ envoi ? 'Envoi…' : 'Envoyer le message →' }}
                    </button>
                  </div>

                  <p class="text-xs text-gray-500 leading-relaxed">
                    Votre message est transmis directement à ce praticien. Il n’est lu par
                    personne d’autre et n’est conservé nulle part — ni sur le site, ni par
                    son éditeur.
                    <NuxtLink to="/mentions" class="underline hover:text-gray-700">En savoir plus</NuxtLink>
                  </p>
                </form>

              </div>
            </template>
          </div>

          <!-- Localisation : deux blocs côte à côte si un second lieu existe
               (ex. Institut Mentis Portae, Paris et Étampes), plutôt que la
               précédente concaténation "VILLE1 ET VILLE2" dans un seul champ. -->
          <div class="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
            <h2 class="font-bold text-gray-900 mb-4 flex items-center gap-3">
              <span class="w-9 h-9 rounded-xl bg-emerald-100 flex items-center justify-center text-base" aria-hidden="true">📍</span>
              Localisation
            </h2>
            <div :class="aSecondLieu ? 'grid grid-cols-1 sm:grid-cols-2 gap-4' : ''">
              <div>
                <p v-if="aSecondLieu" class="text-xs font-semibold text-gray-500 mb-1">Lieu 1</p>
                <p class="text-gray-600 text-sm mb-2">
                  {{ adresseComplete(praticien.adresse, praticien.ville, praticien.departement) }}
                </p>
                <div class="flex flex-wrap gap-x-4 gap-y-1">
                  <NuxtLink
                    v-if="praticien.ville"
                    :to="`/ville/${slugVille(praticien.ville)}`"
                    class="inline-flex items-center gap-1.5 text-indigo-600 text-sm hover:text-indigo-700 transition-colors font-medium"
                  >
                    Voir les praticiens à {{ praticien.ville }} →
                  </NuxtLink>
                  <NuxtLink v-if="praticien.departement" :to="`/departement/${praticien.departement}`" class="inline-flex items-center gap-1.5 text-indigo-600 text-sm hover:text-indigo-700 transition-colors font-medium">
                    Voir tous les praticiens du {{ praticien.departement }} →
                  </NuxtLink>
                </div>
              </div>
              <div v-if="aSecondLieu">
                <p class="text-xs font-semibold text-gray-500 mb-1">Lieu 2</p>
                <p class="text-gray-600 text-sm mb-2">
                  {{ adresseComplete(praticien.adresse2, praticien.ville2, praticien.departement2) }}
                </p>
                <NuxtLink v-if="praticien.departement2 && !memeDepartement" :to="`/departement/${praticien.departement2}`" class="inline-flex items-center gap-1.5 text-indigo-600 text-sm hover:text-indigo-700 transition-colors font-medium">
                  Voir tous les praticiens du {{ praticien.departement2 }} →
                </NuxtLink>
                <p v-else-if="memeDepartement" class="text-xs text-gray-500">Même département que le lieu 1</p>
              </div>
            </div>
          </div>

          <div v-if="hasNotes" class="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
            <h2 class="font-bold text-gray-900 text-lg mb-4 flex items-center gap-3">
              <span class="w-9 h-9 rounded-xl bg-purple-100 flex items-center justify-center text-base" aria-hidden="true">📝</span>
              Informations complémentaires
            </h2>
            <!-- Libellé en colonne fixe à gauche, contenu à droite. C'est ce
                 qui remplace le repliement : rien n'est masqué, mais l'œil
                 descend la colonne des libellés pour trouver sa rubrique sans
                 lire le reste. Les libellés en gras au fil du texte n'offraient
                 aucun point d'accroche. -->
            <dl class="divide-y divide-gray-100">
              <div v-for="r in rubriquesRemplies" :key="r.label" class="grid grid-cols-1 sm:grid-cols-[12rem_1fr] gap-1 sm:gap-6 py-3.5 first:pt-0">
                <dt class="text-sm font-bold text-gray-900">{{ r.label }}</dt>
                <dd class="text-sm text-gray-600 leading-relaxed" style="white-space:pre-line">{{ r.valeur }}</dd>
              </div>
              <div v-if="autresInfosAffiche" class="py-3.5">
                <p class="text-sm text-gray-600 leading-relaxed" style="white-space:pre-line">{{ autresInfosAffiche }}</p>
              </div>
            </dl>
          </div>

          <!-- Zone de contribution, en fin de page : elle s'adresse à qui a
               fini de lire, pas à qui cherche un téléphone. -->
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-5 pt-4">
            <!-- Confirmations -->
            <div class="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
              <h2 class="font-bold text-gray-900 text-lg mb-4 flex items-center gap-3">
                <span class="w-9 h-9 rounded-xl bg-emerald-100 flex items-center justify-center text-base" aria-hidden="true">👥</span>
                Confirmations
              </h2>
              <!-- Un « 0 » en gros chiffre se lit comme un signal d'alerte —
                   la fiche paraît suspecte — alors qu'il dit seulement que
                   personne n'est encore passé. Le zéro devient une invitation,
                   et le chiffre ne s'affiche qu'à partir de un. -->
              <p v-if="!voteCount" class="text-sm text-gray-600 leading-relaxed mb-4">
                Pas encore de confirmation — c’est fréquent sur les fiches récentes.
                Si vous connaissez ce praticien, confirmer la fiche aide les familles suivantes.
              </p>
              <div v-else class="flex items-center gap-4 mb-4">
                <div class="text-4xl font-black text-emerald-600 tabular-nums">{{ voteCount }}</div>
                <div>
                  <div class="font-semibold text-gray-900">confirmation{{ voteCount > 1 ? 's' : '' }}</div>
                  <div class="text-sm text-gray-500">Des familles ont vérifié cette fiche</div>
                </div>
              </div>
              <button type="button"
                :disabled="alreadyVoted"
                class="w-full py-2.5 border-2 rounded-xl font-semibold text-sm transition-colors"
                :class="alreadyVoted ? 'border-emerald-200 bg-emerald-50 text-emerald-700 cursor-default' : 'border-emerald-200 text-emerald-700 hover:bg-emerald-50'"
                @click="confirmer"
              >
                {{ alreadyVoted ? '✓ Confirmé' : '✓ Confirmer cette fiche' }}
              </button>
              <p v-if="voteThanks" class="text-sm text-emerald-600 mt-3 text-center">Merci pour votre confirmation !</p>
              <p v-if="voteError" class="text-sm text-red-600 mt-3 text-center" role="alert">{{ voteError }}</p>
            </div>

            <!-- Exactitude de la fiche : un seul encadré pour les deux publics, placé
                 avant « Partager » car un praticien arrive ici depuis son propre nom et
                 n'ira pas chercher en bas de colonne. Le vocabulaire compte autant que
                 la position : « signaler une erreur » est ce que fait un visiteur, un
                 praticien pense « corriger ma fiche ». -->
            <div class="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
              <h2 class="font-bold text-gray-900 mb-4 flex items-center gap-3">
                <span class="w-9 h-9 rounded-xl bg-amber-100 flex items-center justify-center text-base" aria-hidden="true">🚩</span>
                Cette fiche est-elle exacte ?
              </h2>

              <p class="font-semibold text-gray-900 text-sm mb-2">Vous consultez cette fiche ?</p>
              <p class="text-sm text-gray-600 leading-relaxed mb-3">
                Une information vous semble inexacte ou obsolète ?
              </p>
              <NuxtLink
                :to="`/signaler?id=${praticien.id}`"
                class="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border-2 border-amber-300 bg-amber-50 text-amber-900 text-sm font-semibold hover:bg-amber-100 transition-colors"
              >
                Signaler une erreur
              </NuxtLink>

              <div class="border-t border-gray-100 mt-5 pt-5">
                <p class="font-semibold text-gray-900 text-sm mb-2">Vous êtes ce praticien ?</p>
                <p class="text-sm text-gray-600 leading-relaxed mb-4">
                  Cette fiche vous concerne et reste modifiable à tout moment.
                  Vous n’avez pas besoin de joindre de pièce : la demande est vérifiée par l’équipe avant publication du changement.
                </p>
                <div class="space-y-2">
                  <NuxtLink
                    :to="`/signaler?id=${praticien.id}&motif=correction`"
                    class="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-indigo-200 text-indigo-700 text-sm font-semibold hover:bg-indigo-50 transition-colors"
                  >
                    <UIcon name="i-lucide-pencil" class="w-4 h-4" />
                    Corriger mes informations
                  </NuxtLink>
                  <NuxtLink
                    :to="`/signaler?id=${praticien.id}&motif=retrait`"
                    class="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-gray-200 text-gray-600 text-sm font-medium hover:bg-gray-50 transition-colors"
                  >
                    <UIcon name="i-lucide-x" class="w-4 h-4" />
                    Retirer ma fiche
                  </NuxtLink>
                </div>
                <p class="text-xs text-gray-500 mt-3 text-center">
                  <NuxtLink to="/donnees-praticiens" class="hover:text-gray-600 underline">
                    D'où viennent ces informations et quels sont vos droits
                  </NuxtLink>
                </p>
              </div>
            </div>

            <!-- Partager -->
            <div class="bg-white rounded-2xl border border-gray-200 shadow-sm p-6">
              <h2 class="font-bold text-gray-900 mb-4 flex items-center gap-3">
                <span class="w-9 h-9 rounded-xl bg-sky-100 flex items-center justify-center text-base" aria-hidden="true">🔗</span>
                Partager
              </h2>
              <div class="flex items-center gap-3">
                <a
                  :href="`https://www.facebook.com/sharer/sharer.php?u=${shareUrl}`"
                  target="_blank"
                  rel="noopener"
                  aria-label="Partager sur Facebook"
                  title="Partager sur Facebook"
                  class="w-11 h-11 rounded-xl bg-[#1877F2] text-white flex items-center justify-center hover:opacity-90 transition-opacity"
                >
                  <UIcon name="i-simple-icons-facebook" class="w-5 h-5" />
                </a>
                <button type="button"
                  aria-label="Copier le lien de la fiche"
                  title="Copier le lien"
                  class="flex-1 h-11 rounded-xl border border-gray-200 text-gray-600 text-sm font-medium flex items-center justify-center gap-2 hover:bg-gray-50 transition-colors"
                  @click="partager"
                >
                  <UIcon :name="copied ? 'i-lucide-check' : 'i-lucide-link'" class="w-4 h-4" />
                  {{ copied ? 'Lien copié !' : 'Copier le lien' }}
                </button>
              </div>
              <p v-if="copyError" class="text-sm text-amber-700 mt-3" role="status">{{ copyError }}</p>
            </div>
          </div>

        </div>
      </section>

    </template>

  </div>
</template>

<style scoped>
/* Aère les blocs des « Informations complémentaires », reconstruits depuis
   les sept champs texte simple — plus de v-html sur ce bloc, donc plus besoin
   de :deep() : ce sont des éléments du template de ce composant. */
.notes-content p {
  margin-bottom: 0.9rem;
}
.notes-content p:last-child {
  margin-bottom: 0;
}
.notes-content strong {
  display: block;
  color: #4f46e5;
  font-weight: 600;
  margin-bottom: 0.15rem;
}
</style>
