/*
 * Léonel MathX — noyau JavaScript (navigation, chargement JSON, MathJax).
 * Aucune dépendance externe : Bootstrap 5 est fourni localement, MathJax est
 * chargé à la demande depuis le CDN jsdelivr (désormais en différé).
 */
(function () {
  'use strict';

  var JSON_CACHE = {};

  function loadJSON(path) {
    if (JSON_CACHE[path]) {
      return Promise.resolve(JSON_CACHE[path]);
    }
    return fetch(path, { cache: 'force-cache' })
      .then(function (res) {
        if (!res.ok) {
          throw new Error('HTTP ' + res.status + ' pour ' + path);
        }
        return res.json();
      })
      .then(function (data) {
        JSON_CACHE[path] = data;
        return data;
      });
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  /* --- MathJax : attente du chargement puis typeset --- */
  function mathReady() {
    if (
      window.MathJax &&
      typeof window.MathJax.typesetPromise === 'function' &&
      window.MathJax.startup &&
      window.MathJax.startup.promise
    ) {
      // startup.promise couvre le typeset initial de la page : on attend donc
      // la fin du démarrage avant de traiter du contenu dynamique.
      return window.MathJax.startup.promise;
    }
    return new Promise(function (resolve, reject) {
      var attempts = 0;
      var timer = setInterval(function () {
        attempts += 1;
        if (
          window.MathJax &&
          typeof window.MathJax.typesetPromise === 'function' &&
          window.MathJax.startup &&
          window.MathJax.startup.promise
        ) {
          clearInterval(timer);
          window.MathJax.startup.promise.then(resolve, resolve);
        } else if (attempts > 400) {
          clearInterval(timer);
          reject(new Error('MathJax indisponible'));
        }
      }, 50);
    });
  }

  function typeset(elements) {
    var targets = Array.isArray(elements) ? elements : [elements];
    var list = targets.filter(Boolean);
    if (!list.length) {
      return Promise.resolve();
    }
    return mathReady()
      .then(function () {
        return window.MathJax.typesetPromise(list);
      })
      .catch(function (err) {
        console.warn('Typeset impossible :', err.message);
      });
  }

  function clearTypeset(elements) {
    var targets = Array.isArray(elements) ? elements : [elements];
    var list = targets.filter(Boolean);
    if (!list.length || !window.MathJax || typeof window.MathJax.typesetClear !== 'function') {
      return;
    }
    try {
      window.MathJax.typesetClear(list);
    } catch (e) {
      /* ignoré */
    }
  }

  /* --- Navigation --- */
  function setActiveNav() {
    var page = (location.pathname.split('/').pop() || 'index.html').toLowerCase();
    if (page === '') {
      page = 'index.html';
    }
    document.querySelectorAll('[data-nav]').forEach(function (link) {
      var target = (link.getAttribute('data-nav') || '').toLowerCase();
      if (target === page) {
        link.classList.add('active');
        link.setAttribute('aria-current', 'page');
      }
    });
  }

  function initScrollTop() {
    var btn = document.getElementById('btn-top');
    if (!btn) {
      return;
    }
    var toggle = function () {
      if (window.scrollY > 400) {
        btn.classList.remove('d-none');
      } else {
        btn.classList.add('d-none');
      }
    };
    window.addEventListener('scroll', toggle, { passive: true });
    toggle();
    btn.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  function initFooterYear() {
    var el = document.getElementById('year');
    if (el) {
      el.textContent = String(new Date().getFullYear());
    }
  }

  function initNavbarCollapse() {
    var nav = document.getElementById('mainNav');
    if (!nav) {
      return;
    }
    nav.querySelectorAll('a.nav-link').forEach(function (link) {
      link.addEventListener('click', function () {
        var collapseEl = document.getElementById('navMenu');
        if (collapseEl && collapseEl.classList.contains('show')) {
          var instance = bootstrap.Collapse.getInstance(collapseEl);
          if (!instance) {
            instance = new bootstrap.Collapse(collapseEl, { toggle: false });
          }
          instance.hide();
        }
      });
    });
  }

  function showBootstrapAlert(container, message, variant) {
    container.innerHTML =
      '<div class="alert alert-' + (variant || 'warning') + ' d-flex align-items-center" role="alert">' +
      '<span>' + escapeHtml(message) + '</span></div>';
  }

  function skeleton(rows) {
    var html = '<div class="placeholder-glow" aria-hidden="true">';
    for (var i = 0; i < (rows || 4); i += 1) {
      html += '<span class="placeholder col-12 mb-2" style="height: 1.2rem"></span>';
    }
    return html + '</div>';
  }

  window.LMX = {
    loadJSON: loadJSON,
    escapeHtml: escapeHtml,
    typeset: typeset,
    clearTypeset: clearTypeset,
    setActiveNav: setActiveNav,
    showBootstrapAlert: showBootstrapAlert,
    skeleton: skeleton
  };

  document.addEventListener('DOMContentLoaded', function () {
    setActiveNav();
    initScrollTop();
    initFooterYear();
    initNavbarCollapse();
  });
})();
