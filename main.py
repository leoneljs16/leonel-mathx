from kivy.app import App
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import get_color_from_hex

if Window is not None:
    Window.clearcolor = get_color_from_hex("#0D1B2A")

KV = """
<TestKivyRoot>:
    orientation: "vertical"
    padding: dp(28)
    spacing: dp(20)

    Widget:
        size_hint_y: 0.12

    Label:
        text: "Mon premier APK"
        font_size: "32sp"
        bold: True
        color: 1, 1, 1, 1
        size_hint_y: None
        height: dp(48)
        text_size: self.width, None
        halign: "center"
        valign: "middle"

    Label:
        text: "Développé avec Python et Kivy"
        font_size: "16sp"
        color: 0.62, 0.71, 0.80, 1
        size_hint_y: None
        height: dp(36)
        text_size: self.width, None
        halign: "center"
        valign: "middle"

    Widget:
        size_hint_y: 0.10

    Label:
        text: str(root.counter)
        font_size: "72sp"
        bold: True
        color: 1, 0.84, 0.25, 1
        size_hint_y: None
        height: dp(96)
        text_size: self.width, None
        halign: "center"
        valign: "middle"

    Label:
        text: "Clics enregistrés"
        font_size: "14sp"
        color: 0.62, 0.71, 0.80, 1
        size_hint_y: None
        height: dp(28)
        text_size: self.width, None
        halign: "center"
        valign: "middle"

    Widget:
        size_hint_y: 0.14

    Button:
        text: "Cliquer ici"
        font_size: "20sp"
        size_hint_y: None
        height: dp(56)
        background_normal: ""
        background_color: 0.16, 0.45, 0.85, 1
        on_release: root.increment()

    Button:
        text: "Réinitialiser"
        font_size: "18sp"
        size_hint_y: None
        height: dp(52)
        background_normal: ""
        background_color: 0.35, 0.39, 0.45, 1
        on_release: root.reset()

    Widget:
        size_hint_y: 0.08
"""


class TestKivyRoot(BoxLayout):
    counter = NumericProperty(0)

    def increment(self):
        self.counter += 1

    def reset(self):
        self.counter = 0


class TestKivyApp(App):
    title = "Test Kivy"

    def build(self):
        Builder.load_string(KV)
        return TestKivyRoot()


if __name__ == "__main__":
    TestKivyApp().run()
