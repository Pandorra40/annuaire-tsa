(function () {
  const html = document.documentElement
  const tailles = ['text-sm', 'text-md', 'text-lg', 'text-xl']
  let idx = 1

  function lire(cle, defaut) {
    try {
      return localStorage.getItem(cle) ?? defaut
    } catch {
      return defaut
    }
  }

  function ecrire(cle, valeur) {
    try {
      localStorage.setItem(cle, valeur)
    } catch {
      // stockage indisponible : le réglage reste appliqué pour cette session
    }
  }

  idx = Number(lire('tailleIdx', '1'))
  if (!Number.isInteger(idx) || idx < 0 || idx > 3) idx = 1
  if (lire('lecture', '0') === '1') html.classList.add('lecture')
  if (lire('contraste', '0') === '1') html.classList.add('contraste')
  if (lire('falc', '0') === '1') html.classList.add('falc')

  function appliquer() {
    tailles.forEach((t) => {
      html.classList.remove(t)
    })
    html.classList.add(tailles[idx] || 'text-md')
    document.querySelectorAll('[data-lecture]').forEach((b) => {
      b.setAttribute('aria-pressed', html.classList.contains('lecture') ? 'true' : 'false')
    })
    document.querySelectorAll('[data-contraste]').forEach((b) => {
      b.setAttribute('aria-pressed', html.classList.contains('contraste') ? 'true' : 'false')
    })
    document.querySelectorAll('[data-falc]').forEach((b) => {
      b.setAttribute('aria-pressed', html.classList.contains('falc') ? 'true' : 'false')
    })
  }

  appliquer()

  document.querySelectorAll('[data-reduire]').forEach((b) => {
    b.addEventListener('click', () => {
      if (idx > 0) idx -= 1
      ecrire('tailleIdx', String(idx))
      appliquer()
    })
  })

  document.querySelectorAll('[data-agrandir]').forEach((b) => {
    b.addEventListener('click', () => {
      if (idx < tailles.length - 1) idx += 1
      ecrire('tailleIdx', String(idx))
      appliquer()
    })
  })

  function bascule(classe, cle) {
    html.classList.toggle(classe)
    ecrire(cle, html.classList.contains(classe) ? '1' : '0')
    appliquer()
  }

  document.querySelectorAll('[data-lecture]').forEach((b) => {
    b.addEventListener('click', () => {
      bascule('lecture', 'lecture')
    })
  })
  document.querySelectorAll('[data-contraste]').forEach((b) => {
    b.addEventListener('click', () => {
      bascule('contraste', 'contraste')
    })
  })
  document.querySelectorAll('[data-falc]').forEach((b) => {
    b.addEventListener('click', () => {
      bascule('falc', 'falc')
    })
  })

  const bouton = document.querySelector('[data-menu]')
  const menu = document.getElementById('mobile-menu')
  if (bouton && menu) {
    bouton.addEventListener('click', () => {
      const ouvert = menu.classList.toggle('open')
      bouton.setAttribute('aria-expanded', ouvert ? 'true' : 'false')
      bouton.setAttribute('aria-label', ouvert ? 'Fermer le menu' : 'Ouvrir le menu')
    })
  }

  document.querySelectorAll('[data-filtres]').forEach((b) => {
    const cible = document.getElementById(b.getAttribute('aria-controls') || '')
    if (!cible) return
    b.addEventListener('click', () => {
      const ouvert = cible.classList.toggle('open')
      b.setAttribute('aria-expanded', ouvert ? 'true' : 'false')
    })
  })

  document.querySelectorAll('[data-video]').forEach((b) => {
    b.addEventListener('click', (ev) => {
      ev.preventDefault()
      const id = b.getAttribute('data-video') || ''
      if (!/^[A-Za-z0-9_-]{6,20}$/.test(id)) return
      const cadre = document.createElement('iframe')
      cadre.src = 'https://www.youtube-nocookie.com/embed/' + id
      cadre.title = b.getAttribute('data-titre') || 'Vidéo'
      cadre.allow = 'accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture'
      cadre.allowFullscreen = true
      b.replaceWith(cadre)
    })
  })
})()
