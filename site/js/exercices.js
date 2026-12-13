/* Léonel MathX — page Exercices : filtres niveau/chapitre/difficulté + corrections. */
(function () {
  'use strict';

  var DATA_PATH = 'data/exercices.json';
  var COURS_PATH = 'data/cours.json';
  var state = { exercices: [], niveaux: [], niveau: '', chapitre: '', difficulte: '' };

  function params() {
    var p = new URLSearchParams(location.search);
    return { niveau: p.get('niveau') || '' };
  }

  function niveauLabel(id) {
    var found = state.niveaux.find(function (n) {
      return n.id === id;
    });
    return found ? found.titre : id;
  }

  function chapitreLabel(id) {
    for (var i = 0; i < state.niveaux.length; i += 1) {
      var chapitre = state.niveaux[i].chapitres.find(function (c) {
        return c.id === id;
      });
      if (chapitre) {
        return chapitre.titre;
      }
    }
    return id;
  }

  function fillLevelSelect() {
    var select = document.getElementById('filterNiveau');
    select.innerHTML = '<option value="">Tous les niveaux</option>';
    state.niveaux.forEach(function (n) {
      var opt = document.createElement('option');
      opt.value = n.id;
      opt.textContent = n.titre;
      if (n.id === state.niveau) {
        opt.selected = true;
      }
      select.appendChild(opt);
    });
  }

  function fillChapterSelect() {
    var select = document.getElementById('filterChapitre');
    var previous = state.chapitre;
    select.innerHTML = '<option value="">Tous les chapitres</option>';

    state.niveaux
      .filter(function (n) {
        return !state.niveau || n.id === state.niveau;
      })
      .forEach(function (n) {
        var group = document.createElement('optgroup');
        group.label = n.titre;
        n.chapitres.forEach(function (c) {
          var opt = document.createElement('option');
          opt.value = c.id;
          opt.textContent = c.titre;
          group.appendChild(opt);
        });
        select.appendChild(group);
      });

    var valid = Array.prototype.some.call(select.options, function (o) {
      return o.value === previous;
    });
    state.chapitre = valid ? previous : '';
    select.value = state.chapitre;
  }

  function fillDifficultySelect() {
    var select = document.getElementById('filterDifficulte');
    select.innerHTML =
      '<option value="">Toutes les difficultés</option>' +
      '<option value="facile">Facile</option>' +
      '<option value="moyen">Moyen</option>' +
      '<option value="difficile">Difficile</option>';
    select.value = state.difficulte;
  }

  function filtered() {
    return state.exercices.filter(function (ex) {
      if (state.niveau && ex.niveau !== state.niveau) {
        return false;
      }
      if (state.chapitre && ex.chapitre !== state.chapitre) {
        return false;
      }
      if (state.difficulte && ex.difficulte !== state.difficulte) {
        return false;
      }
      return true;
    });
  }

  function difficultyBadge(level) {
    var map = { facile: 'success', moyen: 'warning', difficile: 'danger' };
    return '<span class="badge text-bg-' + (map[level] || 'secondary') + '">' + LMX.escapeHtml(level) + '</span>';
  }

  function blocksToHtml(blocks) {
    return blocks
      .map(function (block) {
        if (block.p) {
          return '<p>' + block.p + '</p>';
        }
        if (block.math) {
          return '<div class="formula-block my-2 p-2 border rounded bg-body-tertiary text-center overflow-auto">' +
            '<span class="d-block">\\[' + block.math + '\\]</span></div>';
        }
        if (block.liste) {
          return '<ul>' + block.liste.map(function (item) {
            return '<li>' + item + '</li>';
          }).join('') + '</ul>';
        }
        return '';
      })
      .join('');
  }

  function render() {
    var container = document.getElementById('exerciseList');
    var list = filtered();
    var counter = document.getElementById('exerciseCount');
    counter.textContent = list.length + ' exercice' + (list.length > 1 ? 's' : '');

    if (!list.length) {
      container.innerHTML =
        '<div class="alert alert-info">Aucun exercice ne correspond à ces filtres. ' +
        'Modifiez les critères de recherche.</div>';
      return;
    }

    container.innerHTML = list
      .map(function (ex, index) {
        return (
          '<article class="card border-0 shadow-sm mb-3" id="' + LMX.escapeHtml(ex.id) + '">' +
          '<div class="card-body p-4">' +
          '<div class="d-flex flex-wrap gap-2 align-items-center mb-2">' +
          '<span class="badge text-bg-primary">' + LMX.escapeHtml(niveauLabel(ex.niveau)) + '</span>' +
          '<span class="badge text-bg-light border">' + LMX.escapeHtml(chapitreLabel(ex.chapitre)) + '</span>' +
          difficultyBadge(ex.difficulte) +
          '<span class="text-secondary small ms-auto">Exercice ' + (index + 1) + '</span>' +
          '</div>' +
          '<p class="exercise-enonce mb-3">\\[' + ex.enonce + '\\]</p>' +
          '<button class="btn btn-outline-primary btn-sm" type="button" data-toggle="' + LMX.escapeHtml(ex.id) + '" ' +
          'aria-expanded="false" aria-controls="sol-' + LMX.escapeHtml(ex.id) + '">' +
          '<i class="bi bi-eye"></i> Afficher la correction</button>' +
          '<div class="collapse mt-3" id="sol-' + LMX.escapeHtml(ex.id) + '">' +
          '<div class="border-start border-primary border-3 ps-3 solution">' +
          '<h3 class="h6 text-uppercase text-secondary">Correction</h3>' +
          '<div class="solution-content">' + blocksToHtml(ex.solution) + '</div>' +
          '</div></div>' +
          '</div></article>'
        );
      })
      .join('');

    LMX.typeset(container.querySelectorAll('.exercise-enonce'));
  }

  function bindEvents() {
    document.getElementById('filterNiveau').addEventListener('change', function (event) {
      state.niveau = event.target.value;
      state.chapitre = '';
      fillChapterSelect();
      render();
    });
    document.getElementById('filterChapitre').addEventListener('change', function (event) {
      state.chapitre = event.target.value;
      render();
    });
    document.getElementById('filterDifficulte').addEventListener('change', function (event) {
      state.difficulte = event.target.value;
      render();
    });
    document.getElementById('resetFilters').addEventListener('click', function () {
      state.niveau = '';
      state.chapitre = '';
      state.difficulte = '';
      fillLevelSelect();
      fillChapterSelect();
      fillDifficultySelect();
      history.replaceState(null, '', 'exercices.html');
      render();
    });

    document.getElementById('exerciseList').addEventListener('click', function (event) {
      var button = event.target.closest('[data-toggle]');
      if (!button) {
        return;
      }
      var id = button.getAttribute('data-toggle');
      var panel = document.getElementById('sol-' + id);
      var isShown = panel.classList.contains('show');

      if (!isShown) {
        button.innerHTML = '<i class="bi bi-eye-slash"></i> Masquer la correction';
        button.setAttribute('aria-expanded', 'true');
        button.classList.remove('btn-outline-primary');
        button.classList.add('btn-primary');
        panel.classList.add('show');
        LMX.typeset(panel.querySelector('.solution-content'));
      } else {
        button.innerHTML = '<i class="bi bi-eye"></i> Afficher la correction';
        button.setAttribute('aria-expanded', 'false');
        button.classList.remove('btn-primary');
        button.classList.add('btn-outline-primary');
        panel.classList.remove('show');
      }
    });
  }

  function init() {
    var container = document.getElementById('exerciseList');
    container.innerHTML = LMX.skeleton(5);

    Promise.all([LMX.loadJSON(DATA_PATH), LMX.loadJSON(COURS_PATH)])
      .then(function (results) {
        state.exercices = results[0].exercices;
        state.niveaux = results[1].niveaux;
        state.niveau = params().niveau;

        var niveauValide = state.niveaux.some(function (n) {
          return n.id === state.niveau;
        });
        if (!niveauValide) {
          state.niveau = '';
        }

        fillLevelSelect();
        fillChapterSelect();
        fillDifficultySelect();
        bindEvents();
        render();
      })
      .catch(function (error) {
        LMX.showBootstrapAlert(container, 'Impossible de charger les exercices : ' + error.message, 'danger');
      });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
