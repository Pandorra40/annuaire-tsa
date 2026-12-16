import { ofetch } from 'ofetch'
import { SECURITY_HEADERS } from './server/utils/securityHeaders'

export default defineNuxtConfig({
  modules: [
    '@nuxt/eslint',
    '@nuxt/ui',
    '@nuxtjs/sitemap',
    '@nuxtjs/robots',
    '@nuxtjs/html-validator',
    '@vite-pwa/nuxt'
  ],

  devtools: {
    // import.meta.dev plutôt que process.env : Nuxt le fournit, et `process`
    // exigerait @types/node pour un seul usage.
    enabled: import.meta.dev
  },

  // Déclaré ici et pas seulement dans app.vue : 200.html et 404.html sont
  // produits sans passer par le composant racine. Or 200.html est servi pour
  // toute adresse inconnue — sans `lang`, un lecteur d'écran ne sait pas dans
  // quelle langue lire la page.
  app: {
    head: {
      htmlAttrs: { lang: 'fr' },
      title: 'Annuaire TSA'
    }
  },

  css: ['~/assets/css/main.css'],

  site: {
    url: 'https://www.annuaire-tsa.fr'
  },

  runtimeConfig: {
    // Privé — surchargé au runtime par les variables d'env (NUXT_* ou homonymes)
    dbHost: process.env.DB_HOST || '127.0.0.1',
    dbPort: process.env.DB_PORT || '3306',
    dbName: process.env.DB_NAME || '',
    dbUser: process.env.DB_USER || '',
    dbPassword: process.env.DB_PASSWORD || process.env.DB_PASS || '',
    // Secrets : uniquement via env (prod). Jamais de fallback en dur.
    adminHash: process.env.ADMIN_HASH || '',
    smtpHost: process.env.SMTP_HOST || 'smtp.gmail.com',
    smtpPort: process.env.SMTP_PORT || '587',
    smtpUser: process.env.SMTP_USER || 'annuaire.tsa@gmail.com',
    smtpPass: process.env.SMTP_PASS || '',
    smtpFrom: process.env.SMTP_FROM || 'annuaire.tsa@gmail.com',
    smtpFromName: process.env.SMTP_FROM_NAME || 'Annuaire TSA',
    pushbulletToken: process.env.PUSHBULLET_TOKEN || '',
    public: {
      apiBase: '/api'
    }
  },

  routeRules: {
    // Headers HTTP : .htaccess Apache n'est plus lu sous Nitro / Nginx.
    '/**': { headers: { ...SECURITY_HEADERS } },
    // Assets hashés : Nitro pose déjà immutable ; on le force aussi ici pour
    // rester explicite derrière OpenResty. Pas de TTL long sur le HTML (/**).
    '/_nuxt/**': {
      headers: {
        ...SECURITY_HEADERS,
        'Cache-Control': 'public, max-age=31536000, immutable'
      }
    },
    // Fonts woff2 + logo : fichiers versionnés par chemin fixe — un an, comme
    // l'ancien ExpiresByType Apache (devenu muet sous Nitro).
    '/fonts/**': {
      headers: {
        ...SECURITY_HEADERS,
        'Cache-Control': 'public, max-age=31536000, immutable'
      }
    },
    '/logo-tsa.svg': {
      headers: {
        ...SECURITY_HEADERS,
        'Cache-Control': 'public, max-age=31536000, immutable'
      }
    },
    '/': { prerender: true },
    '/ressources': { redirect: { to: '/ressources/livres', statusCode: 301 } },
    '/ressources/livres': { prerender: true },
    '/ressources/videos': { prerender: true },
    '/cra': { prerender: true },
    '/apropos': { prerender: true },
    '/mentions': { prerender: true },
    '/remerciements': { prerender: true },
    '/couts': { redirect: { to: '/remerciements', statusCode: 301 } },
    '/recherche': { redirect: { to: '/', statusCode: 301 } },
    '/recherche/**': { redirect: { to: '/', statusCode: 301 } },
    '/contact': { prerender: true },
    '/suggerer': { prerender: true },
    '/associations/suggerer': { prerender: true },
    '/ressources/livres/suggerer': { prerender: true },
    '/admin': { prerender: true },
    '/admin/login': { prerender: true },
    '/admin/modifier': { prerender: true },
    '/admin/livres': { prerender: true },
    '/admin/videos': { prerender: true },
    '/admin/associations': { prerender: true },
    '/admin/modifier-association': { prerender: true },
    '/admin/stats': { prerender: true },
    '/admin/contacts': { prerender: true },
    '/stats': { redirect: { to: '/admin/stats', statusCode: 301 } },
    // Page maintenance : ne pas prérendre (évite un HTML « site down » indexable).
    '/maintenance': { prerender: false }
  },

  compatibilityDate: '2025-01-15',

  nitro: {
    errorHandler: '~~/server/error.ts',
    // Pré-compresse JS/CSS/HTML public (.gz / .br) : OpenResty proxifie vers
    // Node sans gzip sur les assets /_nuxt/ — sans ça Yellow Lab voit ~600 Ko inutiles.
    compressPublicAssets: {
      gzip: true,
      brotli: true
    },
    prerender: {
      crawlLinks: true,
      // L'API tourne sur un mutualisé : trop de requêtes simultanées la font
      // échouer silencieusement et génère des pages vides.
      concurrency: 3,
      interval: 150,
      retry: 3,
      retryDelay: 1000
    }
  },

  // Les fiches praticiens / associations / départements sont rendues côté client :
  // le crawler de Nitro ne peut pas les découvrir. On interroge donc l'API au build
  // pour lui fournir la liste explicite des routes à pré-rendre (SEO).
  hooks: {
    async 'nitro:config'(nitroConfig) {
      if (nitroConfig.dev) return

      const base = 'https://www.annuaire-tsa.fr/api'
      const routes: string[] = []

      try {
        const [praticiens, associations] = await Promise.all([
          ofetch<{
            id: number
            ville?: string
            ville2?: string | null
            departement: string
            departement2?: string | null
          }[]>(`${base}/praticiens`),
          ofetch<{ id: number }[]>(`${base}/associations`)
        ])

        const { slugVille } = await import('./app/utils/villeSlug')
        const depts = new Set<string>()
        const villes = new Map<string, number>()

        for (const p of praticiens) {
          routes.push(`/praticien/${p.id}`)
          if (p.departement) depts.add(p.departement)
          if (p.departement2) depts.add(p.departement2)
          for (const v of [p.ville, p.ville2]) {
            if (!v?.trim()) continue
            const s = slugVille(v)
            if (s) villes.set(s, (villes.get(s) || 0) + 1)
          }
        }
        for (const a of associations) routes.push(`/association/${a.id}`)
        for (const dep of depts) routes.push(`/departement/${dep}`)
        for (const [s, n] of villes) {
          if (n >= 5) routes.push(`/ville/${s}`)
        }

        console.info(`[prerender] ${routes.length} fiches ajoutées au pré-rendu`)
      } catch (e) {
        // API injoignable : on génère le site sans les fiches plutôt que d'échouer
        console.warn('[prerender] API injoignable, fiches non pré-rendues :', e)
      }

      nitroConfig.prerender ||= {}
      nitroConfig.prerender.routes ||= []
      nitroConfig.prerender.routes.push(...routes)
    }
  },

  eslint: {
    config: {
      stylistic: {
        commaDangle: 'never',
        braceStyle: '1tbs'
      }
    }
  },

  // Vérifie le HTML produit au build. Les fiches affichent des notes saisies
  // dans Tiptap : une balise mal fermée y passerait sinon inaperçue.
  // Signale sans interrompre la génération — à nous de trier les alertes.
  htmlValidator: {
    failOnError: false,
    options: {
      rules: {
        // Les numéros viennent de la base : y insérer des espaces insécables
        // reviendrait à retoucher la donnée pour un gain purement typographique.
        'tel-non-breaking': 'off',
        // Balisage produit par l'accordéon de Nuxt UI, pas par nos gabarits.
        'prefer-native-element': 'off'
      }
    }
  },

  // Embarque les SVG dans le build : sans cette liste, chaque visite déclenche
  // une requête vers api.iconify.design pour récupérer les icônes.
  icon: {
    serverBundle: {
      collections: ['lucide', 'simple-icons']
    },
    clientBundle: {
      icons: [
        'lucide:check',
        // Chevron de l'accordéon (Questions fréquentes) et menu de 200.html :
        // le scan ne les voit pas, ils sont posés par Nuxt UI et par la page
        // d'erreur. Sans eux, le navigateur les demande à api.iconify.design,
        // que la CSP bloque — icônes absentes et erreurs en console.
        'lucide:chevron-down',
        'lucide:menu',
        'lucide:flag',
        'lucide:link',
        'lucide:search',
        'simple-icons:facebook'
      ],
      scan: true,
      includeCustomCollections: true
    }
  },

  pwa: {
    registerType: 'autoUpdate',
    manifest: {
      name: 'Annuaire TSA',
      short_name: 'Annuaire TSA',
      description: 'Annuaire collaboratif de praticiens spécialisés TSA',
      theme_color: '#111827',
      background_color: '#f9fafb',
      display: 'standalone',
      start_url: '/',
      lang: 'fr',
      icons: [
        { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
        { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
        // Android recadre les icônes maskable en cercle : version dédiée, au
        // symbole resserré, sinon les boucles de l'infini sont rognées.
        { src: '/icon-512-maskable.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
      ]
    },
    // @vite-pwa/nuxt v2 : `workbox` renommé en `generateSW`.
    generateSW: {
      // Site statique multi-pages (SSG) : chaque page a son propre HTML prérendu.
      // PAS de navigateFallback vers '/' (cassait /livres et les autres pages au
      // rechargement, car le SW servait l'accueil à la place de la vraie page).
      navigateFallback: undefined,
      cleanupOutdatedCaches: true,
      // Le nouveau SW prend le contrôle immédiatement (sinon une MAJ du site
      // n'est visible qu'après fermeture de tous les onglets).
      clientsClaim: true,
      skipWaiting: true,
      // Pas de HTML : Workbox le mettrait en CacheFirst, donc une visite
      // gardait l'ancienne page jusqu'à rechargement. JS/CSS hashés suffisent
      // pour l'installabilité ; le HTML se relit sur le réseau.
      globPatterns: ['**/*.{js,css,png,svg,ico,woff2}']
    }
  },

  // Sans ce module, le serveur sert le robots.txt par défaut de l'hébergeur : un
  // Crawl-delay de 60 s (soit plus de cinq heures pour explorer les 335 fiches),
  // des règles pour un livre d'or inexistant, et aucune mention du sitemap.
  // Les mêmes exclusions que celles du sitemap ci-dessous.
  robots: {
    disallow: ['/admin', '/signaler', '/stats']
  },

  // indexNow retiré le 12 août 2026 : l'option n'existe pas dans @nuxtjs/sitemap
  // — vérifié, le mot n'apparaît nulle part dans le module — donc ce bloc ne
  // faisait rien. Le signalement à IndexNow se fait par indexnow.mjs, à la
  // racine du projet, lancé à la main.
  sitemap: {
    // Les routes découvertes au prérendu (dont départements vides via
    // liens limitrophes) ne doivent pas polluer le sitemap : on ne garde
    // que la source explicite (statiques + fiches avec données).
    excludeAppSources: true,
    sources: ['/api/__sitemap__/fiches'],
    exclude: [
      '/admin',
      '/admin/**',
      '/signaler',
      '/stats',
      '/maintenance',
      '/ressources',
      '/suggerer',
      '/associations/suggerer',
      '/ressources/livres/suggerer',
      '/recherche',
      '/recherche/**'
    ]
  }
})
