/* Léonel MathX — quiz interactifs en JavaScript (score, explications, localStorage). */
(function () {
  'use strict';

  var DATA_PATH = 'data/quiz.json';
  var STORE_KEY = 'lmx-quiz-scores';

  var state = {
    quiz: null,
    questions: [],
    index: 0,
    score: 0,
    answered: false,
    data: null
  };

  function params() {
    return new URLSearchParams(location.search).get('id');
  }

  function readScores() {
    try {
      return JSON.parse(localStorage.getItem(STORE_KEY)) || {};
    } catch (e) {
      return {};
    }
  }

  function saveBest(id, score, total) {
    var scores = readScores();
    var ratio = score / total;
    if (!scores[id] || ratio > scores[id].ratio) {
      scores[id] = { score: score, total: total, ratio: ratio };
      try {
        localStorage.setItem(STORE_KEY, JSON.stringify(scores));
      } catch (e) {
        /* stockage indisponible : on continue sans sauvegarde */
      }
    }
  }

  function bestLabel(id) {
    var best = readScores()[id];
    if (!best) {
      return 'Pas encore tenté';
    }
    return 'Record : ' + best.score + '/' + best.total;
  }

  function resetContainer(html) {
    var app = document.getElementById('quizApp');
    LMX.clearTypeset(app);
    app.innerHTML = html;
    return app;
  }

  /* ---------- Vue liste ---------- */
  function viewList() {
    var app = resetContainer('');
    var scores = readScores();

    var html =
      '<div class="row g-4">' +
      state.data.quiz
        .map(function (q) {
          var best = scores[q.id];
          var progress = best
            ? Math.round((best.score / best.total) * 100)
            : 0;
          return (
            '<div class="col-md-6 col-xl-4">' +
            '<article class="card h-100 border-0 shadow-sm">' +
            '<div class="card-body d-flex flex-column p-4">' +
            '<span class="badge text-bg-primary align-self-start mb-2">' +
            LMX.escapeHtml(q.niveau) + '</span>' +
            '<h2 class="h5">' + LMX.escapeHtml(q.titre) + '</h2>' +
            '<p class="text-secondary flex-grow-1">' + LMX.escapeHtml(q.description) + '</p>' +
            '<div class="mb-3">' +
            '<div class="d-flex justify-content-between small text-secondary mb-1">' +
            '<span>' + q.questions.length + ' questions</span>' +
            '<span>' + LMX.escapeHtml(bestLabel(q.id)) + '</span>' +
            '</div>' +
            '<div class="progress" role="progressbar" aria-label="Record" aria-valuenow="' + progress + '" aria-valuemin="0" aria-valuemax="100">' +
            '<div class="progress-bar" style="width: ' + progress + '%"></div>' +
            '</div></div>' +
            '<button class="btn btn-primary w-100" type="button" data-quiz="' + LMX.escapeHtml(q.id) + '">' +
            'Commencer <i class="bi bi-play-fill"></i></button>' +
            '</div></article></div>'
          );
        })
        .join('') +
      '</div>';

    app.innerHTML = html;
  }

  /* ---------- Vue question ---------- */
  function viewQuestion() {
    var q = state.questions[state.index];
    var total = state.questions.length;
    var percent = Math.round((state.index / total) * 100);

    var html =
      '<div class="row justify-content-center">' +
      '<div class="col-lg-8">' +
      '<div class="card border-0 shadow-sm">' +
      '<div class="card-body p-4 p-md-5">' +
      '<div class="d-flex justify-content-between align-items-center mb-2">' +
      '<span class="badge text-bg-primary">' + LMX.escapeHtml(state.quiz.niveau) + '</span>' +
      '<span class="text-secondary small">Question ' + (state.index + 1) + ' / ' + total + '</span>' +
      '</div>' +
      '<div class="progress mb-4" role="progressbar" aria-label="Progression" aria-valuenow="' + percent + '" aria-valuemin="0" aria-valuemax="100">' +
      '<div class="progress-bar" style="width: ' + percent + '%"></div></div>' +
      '<h1 class="h4 quiz-question">\\[' + q.q + '\\]</h1>' +
      '<div class="d-grid gap-2 mt-4" id="quizOptions">' +
      q.options
        .map(function (opt, i) {
          return (
            '<button class="btn btn-outline-primary text-start p-3 quiz-option" type="button" data-index="' + i + '">' +
            '<span class="badge text-bg-light border me-2">' + String.fromCharCode(65 + i) + '</span>' +
            '<span class="quiz-option-text">\\[' + opt + '\\]</span>' +
            '</button>'
          );
        })
        .join('') +
      '</div>' +
      '<div id="quizFeedback" class="mt-3" aria-live="polite"></div>' +
      '<div class="d-flex justify-content-between mt-4">' +
      '<button class="btn btn-outline-secondary btn-sm" type="button" id="quizQuit">Quitter</button>' +
      '<button class="btn btn-primary d-none" type="button" id="quizNext">' +
      (state.index === total - 1 ? 'Voir mon score' : 'Question suivante') +
      ' <i class="bi bi-arrow-right"></i></button>' +
      '</div>' +
      '</div></div></div></div>';

    var app = resetContainer(html);
    LMX.typeset(app.querySelectorAll('.quiz-question, .quiz-option-text'));
    bindQuestionEvents();
  }

  function bindQuestionEvents() {
    document.getElementById('quizOptions').addEventListener('click', function (event) {
      var button = event.target.closest('.quiz-option');
      if (!button || state.answered) {
        return;
      }
      answer(parseInt(button.getAttribute('data-index'), 10));
    });

    document.getElementById('quizQuit').addEventListener('click', function () {
      state.quiz = null;
      history.replaceState(null, '', 'quiz.html');
      viewList();
    });

    document.getElementById('quizNext').addEventListener('click', function () {
      if (state.index < state.questions.length - 1) {
        state.index += 1;
        state.answered = false;
        viewQuestion();
      } else {
        viewResult();
      }
    });
  }

  function answer(choice) {
    state.answered = true;
    var q = state.questions[state.index];
    var correct = choice === q.reponse;
    if (correct) {
      state.score += 1;
    }

    var buttons = document.querySelectorAll('.quiz-option');
    buttons.forEach(function (btn, i) {
      btn.disabled = true;
      btn.classList.remove('btn-outline-primary');
      if (i === q.reponse) {
        btn.classList.add('btn-success');
      } else if (i === choice) {
        btn.classList.add('btn-danger');
      } else {
        btn.classList.add('btn-outline-secondary');
      }
      if (i === q.reponse) {
        btn.querySelector('.badge').textContent = '✓';
        btn.querySelector('.badge').className = 'badge text-bg-light me-2';
      } else if (i === choice) {
        btn.querySelector('.badge').textContent = '✗';
        btn.querySelector('.badge').className = 'badge text-bg-light me-2';
      }
    });

    var feedback = document.getElementById('quizFeedback');
    feedback.innerHTML =
      '<div class="alert ' + (correct ? 'alert-success' : 'alert-danger') + ' mb-2">' +
      '<strong>' + (correct ? 'Bonne réponse !' : 'Réponse incorrecte.') + '</strong></div>' +
      '<div class="border rounded p-3 bg-body-tertiary quiz-explanation">' +
      '<span class="d-block">\\[' + q.explication + '\\]</span></div>';
    LMX.typeset(feedback);

    var next = document.getElementById('quizNext');
    next.classList.remove('d-none');
    next.focus();
  }

  /* ---------- Vue résultat ---------- */
  function viewResult() {
    var total = state.questions.length;
    var score = state.score;
    var percent = Math.round((score / total) * 100);
    var message;

    if (percent === 100) {
      message = 'Excellent ! Sans faute, maîtrise totale.';
    } else if (percent >= 80) {
      message = 'Très bien ! Encore un petit effort pour le sans-faute.';
    } else if (percent >= 60) {
      message = 'Bien joué, les bases sont là. Revois les leçons des questions ratées.';
    } else if (percent >= 40) {
      message = 'Il faut retravailler ce chapitre : reprends les cours puis refais le quiz.';
    } else {
      message = 'Retourne aux cours pour revoir la théorie avant une nouvelle tentative.';
    }

    saveBest(state.quiz.id, score, total);

    var html =
      '<div class="row justify-content-center">' +
      '<div class="col-md-8 col-lg-6">' +
      '<div class="card border-0 shadow-sm text-center">' +
      '<div class="card-body p-5">' +
      '<i class="bi bi-trophy fs-1 text-warning" aria-hidden="true"></i>' +
      '<h1 class="h4 mt-2">' + LMX.escapeHtml(state.quiz.titre) + '</h1>' +
      '<p class="display-5 fw-bold my-3">' + score + ' / ' + total + '</p>' +
      '<div class="progress mb-3" role="progressbar" aria-label="Score" aria-valuenow="' + percent + '" aria-valuemin="0" aria-valuemax="100">' +
      '<div class="progress-bar ' + (percent >= 60 ? 'bg-success' : percent >= 40 ? 'bg-warning' : 'bg-danger') + '" style="width: ' + percent + '%"></div></div>' +
      '<p class="text-secondary">' + message + '</p>' +
      '<p class="small text-secondary">' + LMX.escapeHtml(bestLabel(state.quiz.id)) + '</p>' +
      '<div class="d-flex flex-column gap-2 mt-4">' +
      '<button class="btn btn-primary" type="button" id="quizRestart">Recommencer ce quiz</button>' +
      '<button class="btn btn-outline-secondary" type="button" id="quizBack">Retour à la liste des quiz</button>' +
      '</div></div></div></div></div>';

    resetContainer(html);

    document.getElementById('quizRestart').addEventListener('click', function () {
      startQuiz(state.quiz.id);
    });
    document.getElementById('quizBack').addEventListener('click', function () {
      state.quiz = null;
      history.replaceState(null, '', 'quiz.html');
      viewList();
    });
  }

  function startQuiz(id) {
    var quiz = state.data.quiz.find(function (q) {
      return q.id === id;
    });
    if (!quiz) {
      viewList();
      return;
    }
    state.quiz = quiz;
    state.questions = quiz.questions;
    state.index = 0;
    state.score = 0;
    state.answered = false;
    history.replaceState(null, '', 'quiz.html?id=' + encodeURIComponent(id));
    viewQuestion();
  }

  function bindListEvents() {
    document.getElementById('quizApp').addEventListener('click', function (event) {
      var button = event.target.closest('[data-quiz]');
      if (button) {
        startQuiz(button.getAttribute('data-quiz'));
      }
    });
  }

  function init() {
    var app = document.getElementById('quizApp');
    app.innerHTML = LMX.skeleton(4);

    LMX.loadJSON(DATA_PATH)
      .then(function (data) {
        state.data = data;
        bindListEvents();

        var id = params();
        if (id && data.quiz.some(function (q) { return q.id === id; })) {
          startQuiz(id);
        } else {
          viewList();
        }
      })
      .catch(function (error) {
        LMX.showBootstrapAlert(app, 'Impossible de charger les quiz : ' + error.message, 'danger');
      });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
