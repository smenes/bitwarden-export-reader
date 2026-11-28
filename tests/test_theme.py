"""The app follows the system's light or dark mode."""

import pytest

from bwreader.ui import theme


class FakeStyle:
    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


class FakeApp:
    def __init__(self, style_name):
        self._style = FakeStyle(style_name)
        self.set_to = None

    def style(self):
        return self._style

    def setStyle(self, name):  # noqa: N802 (Qt name)
        self.set_to = name


@pytest.mark.parametrize("name", ["windowsvista", "WindowsVista", "Windows"])
def test_always_light_styles_are_replaced_by_fusion(name):
    app = FakeApp(name)
    theme.follow_system_theme(app)
    assert app.set_to == "Fusion"


@pytest.mark.parametrize("name", ["fusion", "windows11", "breeze"])
def test_styles_that_follow_the_system_are_kept(name):
    app = FakeApp(name)
    theme.follow_system_theme(app)
    assert app.set_to is None


def test_error_colour_is_readable_in_both_modes(monkeypatch):
    monkeypatch.setattr(theme, "is_dark", lambda: False)
    assert theme.error_color() == theme.ERROR_COLOR_LIGHT
    monkeypatch.setattr(theme, "is_dark", lambda: True)
    assert theme.error_color() == theme.ERROR_COLOR_DARK
