<script setup lang="ts">
const route = useRoute()

// Sur les routes association, parler encore de « praticien » casse la confiance.
const surAssociation = computed(() =>
  route.path === '/associations' || route.path.startsWith('/association/')
)
</script>

<template>
  <aside
    class="border-t border-amber-200 bg-amber-50 text-amber-950"
    role="note"
    aria-label="Information importante"
  >
    <div class="max-w-6xl mx-auto px-4 sm:px-6 py-2 text-sm leading-snug">
      <!-- Mobile : version courte pour ne pas manger tout le premier écran. -->
      <p class="sm:hidden">
        <strong class="font-semibold">Annuaire indicatif</strong>
        — pas un avis médical.
        Urgence <span class="font-semibold tabular-nums">15</span>
        · Souffrance psy <span class="font-semibold tabular-nums">3114</span>.
      </p>
      <p class="hidden sm:block">
        <strong class="font-semibold">Annuaire indicatif.</strong>
        Cet annuaire ne remplace pas un avis médical ni un diagnostic.
        <template v-if="surAssociation">
          Vérifiez les informations auprès de l’association avant de vous y rendre.
        </template>
        <template v-else>
          Vérifiez les informations auprès du praticien (RPPS, cabinet) avant tout rendez-vous.
        </template>
        Urgence : <span class="font-semibold tabular-nums">15</span>
        · Souffrance psy :
        <span class="font-semibold tabular-nums">3114</span>
        (appel gratuit, 24h/24).
      </p>
    </div>
  </aside>
</template>
