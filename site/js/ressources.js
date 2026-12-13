/* Léonel MathX — page Ressources : catalogue filtrable par type et niveau. */
(function () {
  'use strict';

  var DATA_PATH = 'data/ressources.json';
  var state = { ressources: [], types: [], type: '', niveau: '' };

  function fillTypeFilter() {
    var select = document.getElementById('filterType');
    select.innerHTML = '<option value="">Tous les types</option>';
    state.types.forEach(function (t) {
      var opt = document.createElement('option');
      opt.value = t.id;
      opt.textContent = t.titre;
      select.appendChild(opt);
    });
  }

  function fillLevelFilter() {
    var select = document.getElementById('filterNiveau');
    var niveaux = [];
    state.ressources.forEach(function (r) {
      if (niveaux.indexOf(r.niveau) === -1) {
        niveaux.push(r.niveau);
      }
    });
    select.innerHTML = '<option value="">Tous les niveaux</option>';
    niveaux.forEach(function (n) {
      var opt = document.createElement('option');
      opt.value = n;
      opt.textContent = n;
      select.appendChild(opt);
    });
  }

  function typeMeta(id) {
    return (
      state.types.find(function (t) {
        return t.id === id;
      }) || { titre: id, icone: 'bi-file-earmark-text' }
    );
  }

  function filtered() {
    return state.ressources.filter(function (r) {
      if (state.type && r.type !== state.type) {
        return false;
      }
      if (state.niveau && r.niveau !== state.niveau) {
        return false;
      }
      return true;
    });
  }

  function render() {
    var container = document.getElementById('resourceList');
    var list = filtered();
    document.getElementById('resourceCount').textContent =
      list.length + ' ressource' + (list.length > 1 ? 's' : '');

    if (!list.length) {
      container.innerHTML =
        '<div class="alert alert-info">Aucune ressource ne correspond à ces filtres.</div>';
      return;
    }

    container.innerHTML = list
      .map(function (r) {
        var meta = typeMeta(r.type);
        return (
          '<div class="col-md-6 col-xl-4">' +
          '<article class="card h-100 border-0 shadow-sm resource-card">' +
          '<div class="card-body d-flex flex-column p-4">' +
          '<div class="d-flex align-items-center mb-2">' +
          '<i class="bi ' + LMX.escapeHtml(meta.icone) + ' fs-4 text-primary me-2" aria-hidden="true"></i>' +
          '<span class="badge text-bg-light border">' + LMX.escapeHtml(meta.titre) + '</span>' +
          '</div>' +
          '<h2 class="h5">' + LMX.escapeHtml(r.titre) + '</h2>' +
          '<p class="text-secondary flex-grow-1">' + LMX.escapeHtml(r.description) + '</p>' +
          '<div class="d-flex justify-content-between align-items-center mt-2">' +
          '<span class="badge text-bg-primary">' + LMX.escapeHtml(r.niveau) + '</span>' +
          '<a class="btn btn-outline-primary btn-sm" href="' + LMX.escapeHtml(r.url) + '">' +
          'Ouvrir <i class="bi bi-arrow-right"></i></a>' +
          '</div></div></article></div>'
        );
      })
      .join('');
  }

  function bindEvents() {
    document.getElementById('filterType').addEventListener('change', function (event) {
      state.type = event.target.value;
      render();
    });
    document.getElementById('filterNiveau').addEventListener('change', function (event) {
      state.niveau = event.target.value;
      render();
    });
    document.getElementById('resetFilters').addEventListener('click', function () {
      state.type = '';
      state.niveau = '';
      fillTypeFilter();
      document.getElementById('filterNiveau').value = '';
      render();
    });
  }

  function init() {
    var container = document.getElementById('resourceList');
    container.innerHTML = LMX.skeleton(4);

    LMX.loadJSON(DATA_PATH)
      .then(function (data) {
        state.ressources = data.ressources;
        state.types = data.types;
        fillTypeFilter();
        fillLevelFilter();
        bindEvents();
        render();
      })
      .catch(function (error) {
        LMX.showBootstrapAlert(container, 'Impossible de charger les ressources : ' + error.message, 'danger');
      });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
