import os
import threading

import certifi

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window

from weather_wawasan_hill_puchong import generate_report


class WawasanWeatherApp(App):
    def build(self):
        Window.clearcolor = (0.96, 0.92, 0.84, 1)

        layout = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12),
        )
        title = Label(
            text="Wawasan Hill Weather",
            size_hint_y=None,
            height=dp(48),
            color=(0.25, 0.18, 0.12, 1),
            font_size=dp(23),
            bold=True,
        )
        layout.add_widget(title)

        self.refresh_button = Button(
            text="Refresh forecast",
            size_hint_y=None,
            height=dp(48),
            background_normal="",
            background_color=(0.67, 0.38, 0.20, 1),
            color=(1, 1, 1, 1),
        )
        self.refresh_button.bind(on_release=self.refresh_forecast)
        layout.add_widget(self.refresh_button)

        self.report_label = Label(
            text="Loading the latest forecast...",
            size_hint_y=None,
            size_hint_x=1,
            color=(0.20, 0.16, 0.12, 1),
            font_size=dp(14),
            halign="left",
            valign="top",
        )
        self.report_label.bind(
            width=self._update_report_width,
            texture_size=self._update_report_height,
        )
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(self.report_label)
        layout.add_widget(scroll)

        Clock.schedule_once(self.refresh_forecast, 0)
        return layout

    def _update_report_width(self, label, width):
        label.text_size = (width, None)

    def _update_report_height(self, label, texture_size):
        label.height = texture_size[1] + dp(16)

    def refresh_forecast(self, *_):
        self.refresh_button.disabled = True
        self.refresh_button.text = "Loading forecast..."
        self.report_label.text = "Loading the latest forecast..."

        def load():
            try:
                report = generate_report()
            except Exception as error:
                report = f"Unable to load the forecast.\n\n{error}"
            Clock.schedule_once(lambda _dt: self._show_report(report))

        threading.Thread(target=load, daemon=True).start()

    def _show_report(self, report):
        self.report_label.text = report
        self.refresh_button.text = "Refresh forecast"
        self.refresh_button.disabled = False


if __name__ == "__main__":
    WawasanWeatherApp().run()
