from threading import Thread

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from weather_wawasan_hill_puchong import generate_report


class WeatherApp(App):
    title = "Wawasan Weather"

    def build(self):
        self._loading = False

        root = BoxLayout(
            orientation="vertical",
            padding=12,
            spacing=8,
        )
        with root.canvas.before:
            Color(0.96, 0.93, 0.87, 1)
            self._background = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=self._update_background, size=self._update_background)

        heading = Label(
            text="Wawasan Hill Weather",
            size_hint_y=None,
            height=46,
            font_size="22sp",
            bold=True,
            color=(0.20, 0.29, 0.22, 1),
        )
        root.add_widget(heading)

        self.status = Label(
            text="Preparing forecast...",
            size_hint_y=None,
            height=28,
            halign="left",
            color=(0.25, 0.25, 0.25, 1),
        )
        root.add_widget(self.status)

        refresh = Button(
            text="Refresh forecast",
            size_hint_y=None,
            height=48,
            background_normal="",
            background_color=(0.25, 0.43, 0.31, 1),
        )
        refresh.bind(on_release=self.refresh_forecast)
        root.add_widget(refresh)
        self.refresh_button = refresh

        scroll = ScrollView(do_scroll_x=False)
        self.report = Label(
            text="Loading weather forecast...",
            size_hint_y=None,
            halign="left",
            valign="top",
            padding=(8, 8),
            font_size="14sp",
            color=(0.16, 0.16, 0.16, 1),
        )
        self.report.bind(
            width=self._update_report_width,
            texture_size=self._update_report_height,
        )
        scroll.add_widget(self.report)
        root.add_widget(scroll)

        Clock.schedule_once(self.refresh_forecast, 0)
        return root

    def _update_background(self, widget, _value):
        self._background.pos = widget.pos
        self._background.size = widget.size

    def _update_report_width(self, label, width):
        label.text_size = (max(0, width - 16), None)

    def _update_report_height(self, label, texture_size):
        label.height = texture_size[1] + 16

    def refresh_forecast(self, *_args):
        if self._loading:
            return

        self._loading = True
        self.status.text = "Loading forecast..."
        self.report.text = "Connecting to Open-Meteo..."
        self.refresh_button.disabled = True
        Thread(target=self._load_report, daemon=True).start()

    def _load_report(self):
        try:
            report = generate_report()
        except Exception as error:
            report = f"Could not load the weather report:\n{error}"
        Clock.schedule_once(lambda _dt: self._show_report(report), 0)

    def _show_report(self, report):
        self.report.text = report
        self.status.text = "Forecast updated"
        self.refresh_button.disabled = False
        self._loading = False


if __name__ == "__main__":
    WeatherApp().run()
