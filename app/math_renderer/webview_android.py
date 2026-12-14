"""Hote WebView Android pour le rendu KaTeX (Phase 5).

Ce module n'est importe que sur Android (``sys.platform == "android"``) :
jnius n'est jamais charge sur desktop ni pendant les tests. Toute erreur
pendant la creation, le chargement ou le positionnement leve une
exception attrapee par ``MathLabel``, qui bascule sur le repli texte
lisible — jamais de code LaTeX brut affiche comme s'il etait rendu.

Touches : la fenetre est ajoutee avec ``FLAG_NOT_TOUCHABLE`` (via
``WindowManager``), les touches traversent jusqu'a Kivy — le
``ScrollView`` reste utilisable par-dessus les formules.
"""

import os
import sys
from urllib.parse import quote


def est_android():
    """True uniquement sur une execution Android (python-for-android)."""
    return sys.platform == "android"


class HoteKaTeX:
    """WebView superpose affichant un document HTML KaTeX autonome.

    - position/taille suivent le widget Kivy (unites -> pixels physiques
      via le ratio ``DisplayMetrics`` / ``Window.size``) ;
    - hauteur mesuree par ``evaluateJavascript`` (``document.body.scrollHeight``)
      en polls jusqu'au chargement termine ;
    - ``detruire()`` retire la fenetre (appele par ``MathLabel.on_parent``).
    """

    def __init__(self, widget, www, fabrique_html):
        from jnius import PythonJavaClass, autoclass, java_method
        from kivy.clock import Clock
        from kivy.core.window import Window
        from kivy.metrics import dp

        self._widget = widget
        self._www = os.path.abspath(www)
        self._fabrique = fabrique_html
        self._ajoute = False
        self._detruit = False
        self._essais = 0
        self._largeur_css = 0
        self._runnables = []  # refs vivantes des callbacks Java
        self._Clock = Clock
        self._dp = dp

        class _Run(PythonJavaClass):
            __javainterfaces__ = ["java.lang.Runnable"]

            def __init__(self, hote, fn):
                super().__init__()
                self._hote = hote
                self._fn = fn

            @java_method("()V")
            def run(self):
                try:
                    self._fn()
                except Exception:
                    pass
                finally:
                    try:
                        self._hote._runnables.remove(self)
                    except ValueError:
                        pass

        class _Reponse(PythonJavaClass):
            __javainterfaces__ = ["android.webkit.ValueCallback"]

            def __init__(self, fn):
                super().__init__()
                self._fn = fn

            @java_method("(Ljava/lang/Object;)V")
            def onReceiveValue(self, value):
                try:
                    if isinstance(value, str):
                        texte = value
                    elif value is None:
                        texte = ""
                    else:
                        texte = value.toString()
                    self._fn(texte)
                except Exception:
                    pass

        self._Run = _Run
        self._Reponse = _Reponse

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        activity = PythonActivity.mActivity
        self._activity = activity
        self._wm = activity.getWindowManager()

        metrics = activity.getResources().getDisplayMetrics()
        self._densite = float(metrics.density)
        fen = Window.size
        self._sx = metrics.widthPixels / max(fen[0], 1.0)
        self._sy = metrics.heightPixels / max(fen[1], 1.0)

        # Tableau int[2] pour lire les positions ecran (ecrit in-place)
        Array = autoclass("java.lang.reflect.Array")
        self._entier = autoclass("java.lang.Integer").TYPE
        self._loc_contenu = Array.newInstance(self._entier, 2)
        self._loc_decor = Array.newInstance(self._entier, 2)
        self._Array = Array

        WebView = autoclass("android.webkit.WebView")
        self._webview = WebView(activity)
        reglages = self._webview.getSettings()
        reglages.setJavaScriptEnabled(True)
        reglages.setAllowFileAccess(True)
        reglages.setSupportZoom(False)
        reglages.setBuiltInZoomControls(False)
        reglages.setDisplayZoomControls(False)
        self._webview.setBackgroundColor(0)  # fond transparent

        WindowManager = autoclass("android.view.WindowManager")
        PixelFormat = autoclass("android.graphics.PixelFormat")
        Gravity = autoclass("android.view.Gravity")

        self._params = WindowManager.LayoutParams(
            1,
            1,
            WindowManager.LayoutParams.TYPE_APPLICATION_PANEL,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
            | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE,
            PixelFormat.TRANSLUCENT,
        )
        decor = activity.getWindow().getDecorView()
        self._params.token = decor.getWindowToken()
        self._params.gravity = Gravity.TOP | Gravity.START
        self._decor = decor
        self._contenu = activity.findViewById(autoclass("android.R$id").content)

    # ------------------------------------------------------------------
    def _lancer_ui(self, fn):
        """Execute ``fn`` sur le thread UI (garde vivant jusqu'a l'appel)."""
        run = self._Run(self, fn)
        self._runnables.append(run)
        self._activity.runOnUiThread(run)

    # ------------------------------------------------------------------
    def placer(self):
        """Synchronise position/taille ; charge le document a la 1re mesure."""
        if self._detruit or self._widget is None:
            return
        widget = self._widget
        w, h = widget.width, widget.height
        if w <= 1:
            return

        css = max(int(round(w * self._sx / self._densite)), 40)
        if not self._ajoute:
            self._ajoute = True
            self._largeur_css = css
            self._charger(self._fabrique(css))
            self._programmer_mesure()
        elif abs(css - self._largeur_css) > 2:
            self._largeur_css = css
            self._charger(self._fabrique(css))
            self._programmer_mesure()
        self._appliquer_geometrie()

    def _charger(self, html):
        base = "file://" + quote(self._www) + "/"

        def _f():
            if not self._detruit:
                if self._webview.getParent() is None:
                    self._wm.addView(self._webview, self._params)
                self._webview.loadDataWithBaseURL(
                    base, html, "text/html", "utf-8", None
                )

        self._lancer_ui(_f)

    def _appliquer_geometrie(self):
        widget = self._widget
        x, y = widget.pos
        w, h = widget.width, widget.height
        px = max(int(round(w * self._sx)), 1)
        py = max(int(round(h * self._sy)), 1)
        ox = int(round(x * self._sx))
        oy = int(round(y * self._sy))

        def _f():
            if self._detruit:
                return
            try:
                self._contenu.getLocationOnScreen(self._loc_contenu)
                self._decor.getLocationOnScreen(self._loc_decor)
                self._params.x = (
                    self._Array.getInt(self._loc_contenu, 0) + ox
                    - self._Array.getInt(self._loc_decor, 0)
                )
                self._params.y = (
                    self._Array.getInt(self._loc_contenu, 1) + oy
                    - self._Array.getInt(self._loc_decor, 1)
                )
                self._params.width = px
                self._params.height = py
                self._wm.updateViewLayout(self._webview, self._params)
            except Exception:
                pass

        self._lancer_ui(_f)

    # ------------------------------------------------------------------
    def _programmer_mesure(self):
        self._essais = 0
        self._Clock.schedule_once(lambda dt: self._mesurer(), 0.45)

    def _mesurer(self):
        """Polls ``document.body.scrollHeight`` jusqu'a une hauteur utile."""
        if self._detruit or not self._ajoute:
            return
        if self._essais >= 8:
            return
        self._essais += 1

        def _recu(texte):
            if self._detruit:
                return
            try:
                hauteur = float(texte)
            except (TypeError, ValueError):
                hauteur = 0.0
            if hauteur <= 0:
                self._Clock.schedule_once(lambda dt: self._mesurer(), 0.35)
                return
            kivy = max(hauteur * self._densite / self._sy, self._dp(16))

            def _maj(dt):
                if not self._detruit:
                    self._widget.height = kivy

            self._Clock.schedule_once(_maj, 0)

        def _demander():
            if self._detruit:
                return
            try:
                self._webview.evaluateJavascript(
                    "document.body.scrollHeight || 0",
                    self._Reponse(_recu),
                )
            except Exception:
                pass

        self._lancer_ui(_demander)

    # ------------------------------------------------------------------
    def detruire(self):
        """Retire la fenetre du WindowManager (idempotent)."""
        if self._detruit:
            return
        self._detruit = True

        def _f():
            try:
                self._wm.removeView(self._webview)
            except Exception:
                pass

        self._lancer_ui(_f)
