/* Léonel MathX — page d'accueil : statistiques et accès rapides depuis les JSON. */
(function () {
  'use strict';

  function renderStats(cours, exercices, quiz) {
    var lessons = 0;
    var chapters = 0;
    cours.niveaux.forEach(function (n) {
      chapters += n.chapitres.length;
      n.chapitres.forEach(function (c) {
        lessons += c.lecons.length;
      });
    });

    var questions = quiz.quiz.reduce(function (sum, q) {
      return sum + q.questions.length;
    }, 0);

    document.getElementById('homeStats').innerHTML =
      '<div class="col-6 col-lg-3"><div class="card border-0 shadow-sm p-3">' +
      '<span class="stat-number" id="statNiveaux">' + cours.niveaux.length + '</span>' +
      '<span class="text-secondary small">niveaux</span></div></div>' +
      '<div class="col-6 col-lg-3"><div class="card border-0 shadow-sm p-3">' +
      '<span class="stat-number" id="statLecons">' + lessons + '</span>' +
      '<span class="text-secondary small">leçons</span></div></div>' +
      '<div class="col-6 col-lg-3"><div class="card border-0 shadow-sm p-3">' +
      '<span class="stat-number" id="statExercices">' + exercices.exercices.length + '</span>' +
      '<span class="text-secondary small">exercices corrigés</span></div></div>' +
      '<div class="col-6 col-lg-3"><div class="card border-0 shadow-sm p-3">' +
      '<span class="stat-number" id="statQuiz">' + questions + '</span>' +
      '<span class="text-secondary small">questions de quiz</span></div></div>';
  }

  function renderLevels(cours) {
    var container = document.getElementById('levelCards');
    container.innerHTML = cours.niveaux
      .map(function (n) {
        var lessons = n.chapitres.reduce(function (sum, c) {
          return sum + c.lecons.length;
        }, 0);
        return (
          '<div class="col-6 col-md-4 col-xl-3">' +
          '<a class="card h-100 border-0 shadow-sm text-decoration-none level-card" href="cours.html?niveau=' +
          encodeURIComponent(n.id) + '">' +
          '<div class="card-body p-4">' +
          '<span class="badge text-bg-primary mb-2">' + LMX.escapeHtml(n.titre) + '</span>' +
          '<p class="text-secondary mb-2 small">' + n.chapitres.length + ' chapitres · ' + lessons + ' leçons</p>' +
          '<p class="mb-0 small text-truncate-2">' + LMX.escapeHtml(n.resume) + '</p>' +
          '</div></a></div>'
        );
      })
      .join('');
  }

  function renderFeatured(cours) {
    var picks = [];
    cours.niveaux.forEach(function (n) {
      n.chapitres.forEach(function (c) {
        c.lecons.forEach(function (l) {
          picks.push({ niveau: n, chapitre: c, lecon: l });
        });
      });
    });

    var step = Math.max(1, Math.floor(picks.length / 3));
    var featured = [picks[0], picks[step], picks[step * 2]].filter(Boolean);

    document.getElementById('featuredLessons').innerHTML = featured
      .map(function (item) {
        return (
          '<div class="col-md-4">' +
          '<a class="card h-100 border-0 shadow-sm text-decoration-none featured-card" href="cours.html?niveau=' +
          encodeURIComponent(item.niveau.id) + '&lecon=' + encodeURIComponent(item.lecon.id) + '">' +
          '<div class="card-body p-4">' +
          '<span class="badge text-bg-light border">' + LMX.escapeHtml(item.niveau.titre) + '</span>' +
          '<h3 class="h6 mt-2">' + LMX.escapeHtml(item.lecon.titre) + '</h3>' +
          '<p class="small text-secondary mb-0">' + LMX.escapeHtml(item.chapitre.titre) + '</p>' +
          '</div></a></div>'
        );
      })
      .join('');
  }

  function init() {
    var stats = document.getElementById('homeStats');
    stats.innerHTML = LMX.skeleton(2);

    Promise.all([
      LMX.loadJSON('data/cours.json'),
      LMX.loadJSON('data/exercices.json'),
      LMX.loadJSON('data/quiz.json')
    ])
      .then(function (results) {
        var cours = results[0];
        var exercices = results[1];
        var quiz = results[2];
        stats.innerHTML = '';
        renderStats(cours, exercices, quiz);
        renderLevels(cours);
        renderFeatured(cours);
      })
      .catch(function (error) {
        LMX.showBootstrapAlert(stats, 'Impossible de charger le contenu : ' + error.message, 'danger');
      });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
