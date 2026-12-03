/*
 * Interactivité légère de steami.cc (sans dépendance, sans cookie) :
 * - suivi de la section active dans la navigation (scrollspy)
 * - animations d'apparition au défilement (respecte prefers-reduced-motion)
 * - affichage progressif du bouton retour en haut et ombre de l'en-tête
 * - fermeture fluide du menu mobile
 */
(() => {
  const entete = document.querySelector('.entete');
  const retourHaut = document.querySelector('.retour-haut');
  const menuMobile = document.querySelector('.menu-mobile');

  // 1. Animations d'apparition au défilement
  const elementsAnimes = Array.from(document.querySelectorAll('[data-anim]'));
  const reduireMouvement = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (reduireMouvement || !('IntersectionObserver' in window)) {
    elementsAnimes.forEach((el) => el.classList.add('visible'));
  } else {
    const observateur = new IntersectionObserver(
      (entrees) => {
        entrees.forEach((entree) => {
          if (entree.isIntersecting) {
            entree.target.classList.add('visible');
            observateur.unobserve(entree.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -40px 0px' },
    );

    elementsAnimes.forEach((el) => observateur.observe(el));

    // Laisser une image peinte avant de révéler le haut de page pour jouer la transition douce
    const revelerVisibles = () => {
      const limite = window.innerHeight * 0.96;
      elementsAnimes.forEach((el) => {
        if (!el.classList.contains('visible') && el.getBoundingClientRect().top < limite) {
          el.classList.add('visible');
          observateur.unobserve(el);
        }
      });
    };
    window.requestAnimationFrame(() => window.requestAnimationFrame(revelerVisibles));
  }

  // 2. Scrollspy dans la navigation + ombre d'en-tête + bouton retour en haut
  const liensNav = Array.from(document.querySelectorAll('.nav-liens a[href^="#"]'));
  const sections = liensNav
    .map((lien) => {
      const id = lien.getAttribute('href').slice(1);
      const section = document.getElementById(id);
      return section ? { id, lien, section } : null;
    })
    .filter(Boolean);

  let demandeEnCours = false;

  const mettreAJourDefilement = () => {
    demandeEnCours = false;
    const y = window.scrollY;

    if (entete) {
      entete.classList.toggle('entete--defilee', y > 12);
    }

    if (retourHaut) {
      retourHaut.classList.toggle('est-visible', y > 320);
    }

    if (!sections.length) return;

    const hauteurEntete = entete ? entete.offsetHeight : 80;
    const enBasDePage =
      window.innerHeight + y >= document.documentElement.scrollHeight - 24;

    let actif = null;
    if (enBasDePage) {
      actif = sections[sections.length - 1];
    } else {
      const repere = y + hauteurEntete + Math.min(180, window.innerHeight * 0.25);
      for (const item of sections) {
        if (item.section.offsetTop <= repere) {
          actif = item;
        }
      }
    }

    sections.forEach(({ lien }) => {
      const estActif = actif !== null && actif.lien === lien;
      lien.classList.toggle('nav-actif', estActif);
      if (estActif) {
        lien.setAttribute('aria-current', 'location');
      } else {
        lien.removeAttribute('aria-current');
      }
    });
  };

  const planifierMiseAJour = () => {
    if (!demandeEnCours) {
      demandeEnCours = true;
      window.requestAnimationFrame(mettreAJourDefilement);
    }
  };

  window.addEventListener('scroll', planifierMiseAJour, { passive: true });
  window.addEventListener('resize', planifierMiseAJour, { passive: true });
  mettreAJourDefilement();

  // 3. Fermeture automatique du menu mobile
  if (menuMobile) {
    menuMobile.querySelectorAll('a').forEach((lien) => {
      lien.addEventListener('click', () => {
        menuMobile.removeAttribute('open');
      });
    });

    document.addEventListener('click', (evenement) => {
      if (menuMobile.hasAttribute('open') && !menuMobile.contains(evenement.target)) {
        menuMobile.removeAttribute('open');
      }
    });

    document.addEventListener('keydown', (evenement) => {
      if (evenement.key === 'Escape' && menuMobile.hasAttribute('open')) {
        menuMobile.removeAttribute('open');
      }
    });
  }
})();
