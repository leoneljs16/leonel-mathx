/* Léonel MathX — page Cours : niveaux, chapitres et leçons (JSON + MathJax). */
(function () {
  'use strict';

  var DATA_PATH = 'data/cours.json';
  var state = { data: null, niveau: null, lecon: null };

  function params() {
    var p = new URLSearchParams(location.search);
    return {
      niveau: p.get('niveau'),
      lecon: p.get('lecon')
    };
  }

  function findNiveau(id) {
    return state.data.niveaux.find(function (n) {
      return n.id === id;
    }) || null;
  }

  function findLecon(niveau, leconId) {
    for (var i = 0; i < niveau.chapitres.length; i += 1) {
      var lecon = niveau.chapitres[i].lecons.find(function (l) {
        return l.id === leconId;
      });
      if (lecon) {
        return { chapitre: niveau.chapitres[i], lecon: lecon };
      }
    }
    return null;
  }

  function renderLevelBar() {
    var bar = document.getElementById('levelBar');
    bar.innerHTML = '';
    state.data.niveaux.forEach(function (n) {
      var col = document.createElement('div');
      col.className = 'col-auto';
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn-outline-primary btn-sm rounded-pill px-3' + (n.id === state.niveau ? ' active' : '');
      if (n.id === state.niveau) {
        btn.classList.remove('btn-outline-primary');
        btn.classList.add('btn-primary');
      }
      btn.textContent = n.titre;
      btn.addEventListener('click', function () {
        selectNiveau(n.id, null);
      });
      col.appendChild(btn);
      bar.appendChild(col);
    });
  }

  function renderChapters() {
    var niveau = findNiveau(state.niveau);
    var container = document.getElementById('chapterList');
    container.innerHTML = '';

    niveau.chapitres.forEach(function (chapitre) {
      var hasActive = chapitre.lecons.some(function (l) {
        return l.id === state.lecon;
      });

      var item = document.createElement('div');
      item.className = 'accordion-item';

      var header = document.createElement('h2');
      header.className = 'accordion-header';
      header.id = 'hdr-' + chapitre.id;

      var button = document.createElement('button');
      button.className = 'accordion-button' + (hasActive ? '' : ' collapsed');
      button.type = 'button';
      button.setAttribute('data-bs-toggle', 'collapse');
      button.setAttribute('data-bs-target', '#body-' + chapitre.id);
      button.setAttribute('aria-expanded', hasActive ? 'true' : 'false');
      button.textContent = chapitre.titre;
      header.appendChild(button);
      item.appendChild(header);

      var body = document.createElement('div');
      body.id = 'body-' + chapitre.id;
      body.className = 'accordion-collapse collapse' + (hasActive ? ' show' : '');
      body.setAttribute('data-bs-parent', '#chapterList');

      var inner = document.createElement('div');
      inner.className = 'accordion-body p-2';

      chapitre.lecons.forEach(function (l) {
        var link = document.createElement('a');
        link.href = 'cours.html?niveau=' + encodeURIComponent(state.niveau) + '&lecon=' + encodeURIComponent(l.id);
        link.className = 'list-group-item list-group-item-action d-flex justify-content-between align-items-center' + (l.id === state.lecon ? ' active' : '');
        link.innerHTML =
          '<span>' + LMX.escapeHtml(l.titre) + '</span>' +
          '<i class="bi bi-chevron-right small"></i>';
        link.addEventListener('click', function (event) {
          event.preventDefault();
          selectLecon(state.niveau, l.id);
        });
        inner.appendChild(link);
      });

      body.appendChild(inner);
      item.appendChild(body);
      container.appendChild(item);
    });
  }

  function blocksToHtml(blocks) {
    return blocks
      .map(function (block) {
        if (block.p) {
          return '<p>' + block.p + '</p>';
        }
        if (block.math) {
          return '<div class="formula-block my-2 p-3 border rounded bg-body-tertiary text-center overflow-auto">' +
            '<span class="d-block">\\[' + block.math + '\\]</span></div>';
        }
        if (block.liste) {
          return '<ul class="mb-3">' + block.liste.map(function (item) {
            return '<li>' + item + '</li>';
          }).join('') + '</ul>';
        }
        return '';
      })
      .join('');
  }

  function renderLesson() {
    var panel = document.getElementById('lessonPanel');
    var niveau = findNiveau(state.niveau);
    var found = state.lecon ? findLecon(niveau, state.lecon) : null;

    if (!found) {
      panel.innerHTML =
        '<div class="card border-0 shadow-sm"><div class="card-body">' +
        '<h2 class="h4">Choisissez une leçon</h2>' +
        '<p class="text-secondary mb-0">Sélectionnez un niveau en haut, puis une leçon dans la liste des chapitres. ' +
        'Les formules s’affichent avec MathJax.</p></div></div>';
      return;
    }

    var lecon = found.lecon;
    var chapitre = found.chapitre;

    panel.innerHTML =
      '<article class="card border-0 shadow-sm">' +
      '<div class="card-body p-4">' +
      '<nav aria-label="fil d’Ariane"><ol class="breadcrumb">' +
      '<li class="breadcrumb-item"><a href="cours.html">Cours</a></li>' +
      '<li class="breadcrumb-item"><a href="cours.html?niveau=' + encodeURIComponent(state.niveau) + '">' +
      LMX.escapeHtml(niveau.titre) + '</a></li>' +
      '<li class="breadcrumb-item">' + LMX.escapeHtml(chapitre.titre) + '</li>' +
      '<li class="breadcrumb-item active" aria-current="page">' + LMX.escapeHtml(lecon.titre) + '</li>' +
      '</ol></nav>' +
      '<h1 class="h3">' + LMX.escapeHtml(lecon.titre) + '</h1>' +
      '<p class="lead text-secondary">' + LMX.escapeHtml(lecon.resume) + '</p>' +
      '<div class="lesson-content">' + blocksToHtml(lecon.contenu) + '</div>' +
      '<div class="d-flex justify-content-between mt-4 pt-3 border-top">' +
      previousLessonLink() +
      nextLessonLink() +
      '</div>' +
      '</div></article>';

    LMX.typeset(panel.querySelectorAll('.lesson-content'));
  }

  function flatLessons() {
    var niveau = findNiveau(state.niveau);
    var list = [];
    niveau.chapitres.forEach(function (chapitre) {
      chapitre.lecons.forEach(function (l) {
        list.push({ chapitre: chapitre, lecon: l });
      });
    });
    return list;
  }

  function previousLessonLink() {
    var list = flatLessons();
    var index = list.findIndex(function (item) {
      return item.lecon.id === state.lecon;
    });
    if (index <= 0) {
      return '<span></span>';
    }
    var prev = list[index - 1];
    return '<a class="btn btn-outline-primary btn-sm" href="#" data-go="' + prev.lecon.id + '">' +
      '<i class="bi bi-arrow-left"></i> ' + LMX.escapeHtml(prev.lecon.titre) + '</a>';
  }

  function nextLessonLink() {
    var list = flatLessons();
    var index = list.findIndex(function (item) {
      return item.lecon.id === state.lecon;
    });
    if (index < 0 || index >= list.length - 1) {
      return '<span></span>';
    }
    var next = list[index + 1];
    return '<a class="btn btn-primary btn-sm" href="#" data-go="' + next.lecon.id + '">' +
      LMX.escapeHtml(next.lecon.titre) + ' <i class="bi bi-arrow-right"></i></a>';
  }

  function bindLessonNav() {
    document.getElementById('lessonPanel').addEventListener('click', function (event) {
      var link = event.target.closest('[data-go]');
      if (link) {
        event.preventDefault();
        selectLecon(state.niveau, link.getAttribute('data-go'));
      }
    });
  }

  function updateUrl() {
    var query = '?niveau=' + encodeURIComponent(state.niveau);
    if (state.lecon) {
      query += '&lecon=' + encodeURIComponent(state.lecon);
    }
    history.replaceState(null, '', 'cours.html' + query);
  }

  function selectNiveau(niveauId, leconId) {
    state.niveau = niveauId;
    if (leconId) {
      state.lecon = leconId;
    } else {
      var niveau = findNiveau(niveauId);
      state.lecon = niveau.chapitres[0].lecons[0].id;
    }
    updateUrl();
    renderLevelBar();
    renderChapters();
    renderLesson();
    document.getElementById('levelBar').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function selectLecon(niveauId, leconId) {
    state.niveau = niveauId;
    state.lecon = leconId;
    updateUrl();
    renderLevelBar();
    renderChapters();
    renderLesson();
    var panel = document.getElementById('lessonPanel');
    if (panel) {
      var top = panel.getBoundingClientRect().top + window.scrollY - 90;
      window.scrollTo({ top: top, behavior: 'smooth' });
    }
  }

  function renderStats(data) {
    var lessons = 0;
    var chapters = 0;
    data.niveaux.forEach(function (n) {
      chapters += n.chapitres.length;
      n.chapitres.forEach(function (c) {
        lessons += c.lecons.length;
      });
    });
    document.getElementById('statLevels').textContent = String(data.niveaux.length);
    document.getElementById('statChapters').textContent = String(chapters);
    document.getElementById('statLessons').textContent = String(lessons);
  }

  function init() {
    var container = document.getElementById('coursApp');
    container.innerHTML = LMX.skeleton(6);

    LMX.loadJSON(DATA_PATH)
      .then(function (data) {
        state.data = data;
        renderStats(data);

        var query = params();
        var niveau = query.niveau && findNiveau(query.niveau) ? query.niveau : data.niveaux[0].id;
        state.niveau = niveau;

        var lecon = null;
        if (query.lecon) {
          var n = findNiveau(niveau);
          if (n && findLecon(n, query.lecon)) {
            lecon = query.lecon;
          }
        }
        state.lecon = lecon || findNiveau(niveau).chapitres[0].lecons[0].id;

        container.innerHTML =
          '<div class="row g-4">' +
          '<div class="col-lg-4"><div class="card border-0 shadow-sm">' +
          '<div class="card-body"><h2 class="h6 text-uppercase text-secondary mb-3">Niveaux</h2>' +
          '<div id="levelBar" class="d-flex flex-wrap gap-2 mb-4"></div>' +
          '<h2 class="h6 text-uppercase text-secondary mb-2">Chapitres et leçons</h2>' +
          '<div class="accordion" id="chapterList"></div>' +
          '</div></div></div>' +
          '<div class="col-lg-8"><div id="lessonPanel"></div></div>' +
          '</div>';

        renderLevelBar();
        renderChapters();
        renderLesson();
        bindLessonNav();
        updateUrl();
      })
      .catch(function (error) {
        LMX.showBootstrapAlert(container, 'Impossible de charger les cours : ' + error.message, 'danger');
      });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
