# main.py — Part 1 of 7 (Kivy Shell, Styled Widgets, Reactive State, Header & KPI Strip)
"""
Blast Furnace - Unified Master Engineering Suite v3.0 (Kivy / Android APK)
Requires engine.py in the same directory.
"""
import copy
import datetime
import io
import json
import math
import os

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.resources import resource_find
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex, platform

import sys
sys.path[:0] = [os.path.dirname(os.path.realpath(__file__)), "/storage/emulated/0/Bf app", "/storage/emulated/0/Download"]
import engine as eng



# Keep Android soft keyboard from hiding focused TextInput fields
Window.softinput_mode = "below_target"
if platform not in ("android", "ios"):
    Window.size = (420, 800)


def rgba(hex_color, alpha=1.0):
    c = get_color_from_hex(hex_color)
    return (c[0], c[1], c[2], alpha)


_MONO_FONT_RESOLVED = False
_MONO_FONT_NAME = None


def _resolve_mono_font():
    """Safely resolve a monospace font on Android/Desktop; falls back cleanly to Roboto."""
    global _MONO_FONT_RESOLVED, _MONO_FONT_NAME
    if _MONO_FONT_RESOLVED:
        return _MONO_FONT_NAME
    _MONO_FONT_RESOLVED = True
    script_dir = os.path.dirname(os.path.realpath(__file__))
    candidates = [
        os.path.join(script_dir, "assets", "RobotoMono-Regular.ttf"),
        os.path.join(script_dir, "RobotoMono-Regular.ttf"),
        "/system/fonts/DroidSansMono.ttf",
        "/system/fonts/RobotoMono-Regular.ttf",
        "/system/fonts/CutiveMono.ttf",
    ]
    for cand in candidates:
        if os.path.exists(cand):
            _MONO_FONT_NAME = cand
            return _MONO_FONT_NAME
    for name in ("RobotoMono-Regular.ttf", "RobotoMono-Regular", "DroidSansMono.ttf"):
        try:
            found = resource_find(name)
            if found and os.path.exists(found):
                _MONO_FONT_NAME = found
                return _MONO_FONT_NAME
        except Exception:
            pass
    _MONO_FONT_NAME = None
    return None


# ==============================================================================
# REACTIVE VARIABLE LAYER (KIVY EQUIVALENT OF TKINTER STRINGVAR / BOOLEANVAR)
# ==============================================================================
class ReactiveVar:
    """Lightweight observable value binding Kivy widgets across all 8 tabs."""

    def __init__(self, initial="", is_bool=False, on_change=None):
        self.is_bool = bool(is_bool)
        self._val = bool(initial) if self.is_bool else ("" if initial is None else str(initial))
        self._callbacks = []
        self._bindings = []  # list of (widget, kind)
        self._syncing = False
        if on_change is not None:
            self._callbacks.append(on_change)

    def get(self):
        return self._val

    def add_callback(self, cb):
        if cb not in self._callbacks:
            self._callbacks.append(cb)

    def _prune_bindings(self):
        alive = []
        for w, kind in self._bindings:
            # Keep widget if still referenced and valid
            if w is not None:
                alive.append((w, kind))
        self._bindings = alive

    def set(self, value, notify=True):
        new_val = bool(value) if self.is_bool else ("" if value is None else str(value))
        if new_val == self._val:
            return
        self._val = new_val
        self._syncing = True
        try:
            self._prune_bindings()
            for w, kind in list(self._bindings):
                try:
                    if kind == "textinput":
                        if w.text != new_val:
                            w.text = new_val
                    elif kind == "spinner":
                        if w.text != new_val:
                            w.text = new_val
                    elif kind == "checkbox":
                        if bool(w.active) != bool(new_val):
                            w.active = bool(new_val)
                    elif kind == "label":
                        if w.text != new_val:
                            w.text = new_val
                except Exception:
                    pass
        finally:
            self._syncing = False
        if notify:
            for cb in list(self._callbacks):
                try:
                    cb(self._val)
                except Exception:
                    pass

    def bind_input(self, ti):
        ti.text = "" if self._val is None else str(self._val)
        self._bindings.append((ti, "textinput"))

        def _on_text(_inst, txt):
            if self._syncing:
                return
            self.set(txt, notify=True)

        ti.bind(text=_on_text)
        return ti

    def bind_spinner(self, spn):
        spn.text = str(self._val)
        self._bindings.append((spn, "spinner"))

        def _on_text(_inst, txt):
            if self._syncing:
                return
            self.set(txt, notify=True)

        spn.bind(text=_on_text)
        return spn

    def bind_checkbox(self, chk):
        chk.active = bool(self._val)
        self._bindings.append((chk, "checkbox"))

        def _on_active(_inst, val):
            if self._syncing:
                return
            self.set(bool(val), notify=True)

        chk.bind(active=_on_active)
        return chk

    def bind_label(self, lbl):
        lbl.text = str(self._val)
        self._bindings.append((lbl, "label"))
        return lbl

    def unbind_widget(self, widget):
        self._bindings = [(w, k) for (w, k) in self._bindings if w is not widget]


# ==============================================================================
# STYLED PURE-KIVY WIDGETS (PORTRAIT MOBILE / CONTROL-ROOM THEME)
# ==============================================================================
class BgBox(BoxLayout):
    """BoxLayout with solid/rounded Material 3 background fill and optional 1px border."""

    def __init__(self, bg_hex=eng.C_CARD, border_hex=None, radius_dp=0, **kwargs):
        super().__init__(**kwargs)
        self._bg_hex = bg_hex
        self._border_hex = border_hex
        self._radius_dp = float(radius_dp)
        with self.canvas.before:
            self._bg_col = Color(*rgba(bg_hex))
            if self._radius_dp > 0:
                self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(self._radius_dp)])
            else:
                self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._bd_col = None
            self._bd_line = None
            if border_hex:
                self._bd_col = Color(*rgba(border_hex))
                if self._radius_dp > 0:
                    self._bd_line = Line(
                        rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)),
                        width=1.0,
                    )
                else:
                    self._bd_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

    def _sync_bg(self, *_a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self._bd_line is not None:
            if self._radius_dp > 0:
                self._bd_line.rounded_rectangle = (
                    self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)
                )
            else:
                self._bd_line.rectangle = (self.x, self.y, self.width, self.height)

    def set_bg(self, hex_color):
        self._bg_hex = hex_color
        self._bg_col.rgba = rgba(hex_color)


class BgGrid(GridLayout):
    """GridLayout with solid/rounded background fill and optional 1px border."""

    def __init__(self, bg_hex=eng.C_CARD, border_hex=None, radius_dp=0, **kwargs):
        super().__init__(**kwargs)
        self._radius_dp = float(radius_dp)
        with self.canvas.before:
            self._bg_col = Color(*rgba(bg_hex))
            if self._radius_dp > 0:
                self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(self._radius_dp)])
            else:
                self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._bd_col = None
            self._bd_line = None
            if border_hex:
                self._bd_col = Color(*rgba(border_hex))
                if self._radius_dp > 0:
                    self._bd_line = Line(
                        rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)),
                        width=1.0,
                    )
                else:
                    self._bd_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

    def _sync_bg(self, *_a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self._bd_line is not None:
            if self._radius_dp > 0:
                self._bd_line.rounded_rectangle = (
                    self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)
                )
            else:
                self._bd_line.rectangle = (self.x, self.y, self.width, self.height)

    def set_bg(self, hex_color):
        self._bg_col.rgba = rgba(hex_color)


class WrapLabel(Label):
    """Auto-wrapping label with optional rounded background, safe inside ScrollView."""

    def __init__(
        self,
        text="",
        fg_hex=eng.C_TEXT,
        bg_hex=None,
        border_hex=None,
        font_sp=11.5,
        bold=False,
        halign="left",
        valign="middle",
        pad_x=6,
        pad_y=4,
        min_h=24,
        monospace=False,
        radius_dp=5,
        **kwargs,
    ):
        super().__init__(
            text=text,
            color=rgba(fg_hex),
            font_size=sp(font_sp),
            bold=bold,
            halign=halign,
            valign=valign,
            size_hint_y=None,
            padding=(dp(pad_x), dp(pad_y)),
            **kwargs,
        )
        if monospace:
            mono_font = _resolve_mono_font()
            if mono_font:
                self.font_name = mono_font
        self._min_h = dp(min_h)
        self._pad_y = dp(pad_y)
        self._radius_dp = float(radius_dp)
        self._bg_col = None
        self._bg_rect = None
        self._bd_line = None
        if bg_hex is not None or border_hex is not None:
            with self.canvas.before:
                self._bg_col = Color(*rgba(bg_hex or eng.C_CARD))
                if self._radius_dp > 0:
                    self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(self._radius_dp)])
                else:
                    self._bg_rect = Rectangle(pos=self.pos, size=self.size)
                if border_hex:
                    Color(*rgba(border_hex))
                    if self._radius_dp > 0:
                        self._bd_line = Line(
                            rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)),
                            width=1.0,
                        )
                    else:
                        self._bd_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)
            self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        self.bind(width=self._on_w, texture_size=self._on_tex)
        self.height = self._min_h

    def _sync_canvas(self, *_a):
        if self._bg_rect is not None:
            self._bg_rect.pos = self.pos
            self._bg_rect.size = self.size
        if self._bd_line is not None:
            if self._radius_dp > 0:
                self._bd_line.rounded_rectangle = (
                    self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)
                )
            else:
                self._bd_line.rectangle = (self.x, self.y, self.width, self.height)

    def _on_w(self, _inst, w):
        self.text_size = (max(w, dp(20)), None)

    def _on_tex(self, _inst, tsize):
        self.height = max(self._min_h, tsize[1] + self._pad_y)

    def set_colors(self, fg_hex=None, bg_hex=None):
        if fg_hex is not None:
            self.color = rgba(fg_hex)
        if bg_hex is not None and self._bg_col is not None:
            self._bg_col.rgba = rgba(bg_hex)


class FlatButton(Button):
    """Modern Material 3 rounded Android button with optional crisp border & tactile press."""

    def __init__(
        self,
        text="",
        bg_hex=eng.C_SLATE,
        fg_hex="#FFFFFF",
        font_sp=11,
        bold=True,
        height_dp=36,
        radius_dp=8,
        border_hex=None,
        on_press_cb=None,
        **kwargs,
    ):
        super().__init__(
            text=text,
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=rgba(fg_hex),
            font_size=sp(font_sp),
            bold=bold,
            halign="center",
            valign="middle",
            **kwargs,
        )
        self._bg_rgba = rgba(bg_hex)
        self._radius_dp = float(radius_dp)
        if "size_hint_y" not in kwargs:
            self.size_hint_y = None
            self.height = dp(height_dp)
        with self.canvas.before:
            self._bg_col = Color(*self._bg_rgba)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(self._radius_dp)])
            self._bd_col = Color(*(rgba(border_hex) if border_hex else (0, 0, 0, 0)))
            self._bd_line = Line(
                rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(self._radius_dp)),
                width=1.05,
            )
        self.bind(pos=self._sync_btn, size=self._sync_btn, state=self._sync_state)
        if on_press_cb is not None:
            self.bind(on_release=lambda _inst: on_press_cb())

    def _sync_btn(self, *_a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (
            self.x + 0.5, self.y + 0.5, max(1.0, self.width - 1.0), max(1.0, self.height - 1.0), dp(self._radius_dp)
        )
        self.text_size = (max(self.width - dp(6), dp(20)), self.height)

    def _sync_state(self, *_a):
        r, g, b, a = self._bg_rgba
        if self.state == "down":
            self._bg_col.rgba = (r * 0.80, g * 0.80, b * 0.80, a)
        else:
            self._bg_col.rgba = (r, g, b, a)

    def set_style(self, bg_hex=None, fg_hex=None, text=None, border_hex=None):
        if bg_hex is not None:
            self._bg_rgba = rgba(bg_hex)
            self._sync_state()
        if fg_hex is not None:
            self.color = rgba(fg_hex)
        if text is not None:
            self.text = text
        if border_hex is not None:
            self._bd_col.rgba = rgba(border_hex) if border_hex else (0, 0, 0, 0)


class HelpCircleButton(Button):
    """Compact circular '?' button for instant plain-English inline help."""

    def __init__(self, on_press_cb=None, size_dp=24, bg_hex="#FFFFFF", fg_hex=eng.C_NAVY, **kwargs):
        super().__init__(
            text="?",
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=rgba(fg_hex),
            font_size=sp(11.5),
            bold=True,
            size_hint=(None, None),
            size=(dp(size_dp), dp(size_dp)),
            **kwargs,
        )
        self._bg_rgba = rgba(bg_hex, 0.90)
        with self.canvas.before:
            self._bg_col = Color(*self._bg_rgba)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(size_dp * 0.5)])
        self.bind(pos=self._sync, size=self._sync, state=self._sync_state)
        if on_press_cb is not None:
            self.bind(on_release=lambda _inst: on_press_cb())

    def _sync(self, *_a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [self.height * 0.5]

    def _sync_state(self, *_a):
        r, g, b, a = self._bg_rgba
        self._bg_col.rgba = (r * 0.80, g * 0.80, b * 0.80, a) if self.state == "down" else (r, g, b, a)


class KpiTileButton(Button):
    """Tappable rounded KPI tile with traffic-light accent bar & tap-to-explain popup."""

    def __init__(self, title, on_press_cb=None, **kwargs):
        super().__init__(
            text="",
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            **kwargs,
        )
        self._bg_hex = eng.C_CARD
        self._accent_hex = "#94A3B8"
        with self.canvas.before:
            self._bg_col = Color(*rgba(self._bg_hex))
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            self._bar_col = Color(*rgba(self._accent_hex))
            self._bar_rect = RoundedRectangle(pos=self.pos, size=(self.width, dp(4)), radius=[dp(2)])
            self._bd_col = Color(*rgba("#64748B"))
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(8)), width=1.0)

        self._title_lbl = Label(
            text=title, color=rgba(eng.C_MUTED), font_size=sp(9.0), bold=True,
            halign="center", valign="middle",
        )
        self._val_lbl = Label(
            text="--", color=rgba(eng.C_NAVY), font_size=sp(10.8), bold=True,
            halign="center", valign="middle",
        )
        self.add_widget(self._title_lbl)
        self.add_widget(self._val_lbl)
        self.bind(pos=self._sync, size=self._sync, state=self._sync_state)
        if on_press_cb is not None:
            self.bind(on_release=lambda _inst: on_press_cb())

    def _sync(self, *_a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bar_rect.pos = (self.x + dp(4), self.top - dp(5))
        self._bar_rect.size = (max(dp(4), self.width - dp(8)), dp(4))
        self._bd_line.rounded_rectangle = (self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(8))
        self._title_lbl.pos = (self.x, self.y + self.height * 0.48)
        self._title_lbl.size = (self.width, self.height * 0.44)
        self._title_lbl.text_size = self._title_lbl.size
        self._val_lbl.pos = (self.x, self.y + dp(2))
        self._val_lbl.size = (self.width, self.height * 0.48)
        self._val_lbl.text_size = self._val_lbl.size

    def _sync_state(self, *_a):
        r, g, b, a = rgba(self._bg_hex)
        self._bg_col.rgba = (r * 0.90, g * 0.90, b * 0.90, a) if self.state == "down" else (r, g, b, a)

    def set_kpi(self, value_str, bg_hex, fg_hex, accent_hex):
        self._bg_hex = bg_hex
        self._accent_hex = accent_hex
        self._sync_state()
        self._bar_col.rgba = rgba(accent_hex)
        self._val_lbl.text = value_str
        self._val_lbl.color = rgba(fg_hex)


class ModernMenuButton(Button):
    """Canvas-drawn modern hamburger / close (X) menu button (DPI & font independent)."""

    def __init__(
        self,
        bg_hex="#26466D",
        active_hex="#0F766E",
        icon_hex="#FFFFFF",
        width_dp=38,
        height_dp=30,
        on_press_cb=None,
        **kwargs,
    ):
        super().__init__(
            text="",
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            size_hint=(None, None),
            size=(dp(width_dp), dp(height_dp)),
            **kwargs,
        )
        self._bg_hex = bg_hex
        self._active_hex = active_hex
        self._icon_hex = icon_hex
        self._is_open = False
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        if on_press_cb is not None:
            self.bind(on_release=lambda _inst: on_press_cb())
        self._redraw()

    def set_menu_state(self, is_open, active_hex=None):
        self._is_open = bool(is_open)
        if active_hex is not None:
            self._active_hex = active_hex
        self._redraw()

    def _redraw(self, *_a):
        self.canvas.before.clear()
        self.canvas.after.clear()
        w, h = self.width, self.height
        if w <= 2 or h <= 2:
            return
        rad = dp(7)
        base_rgba = rgba(self._active_hex if self._is_open else self._bg_hex)
        if self.state == "down":
            base_rgba = (base_rgba[0] * 0.78, base_rgba[1] * 0.78, base_rgba[2] * 0.78, 1.0)

        with self.canvas.before:
            Color(*base_rgba)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[rad])
            Color(1.0, 1.0, 1.0, 0.34 if self._is_open else 0.22)
            Line(
                rounded_rectangle=(
                    self.x + 0.5,
                    self.y + 0.5,
                    max(1.0, w - 1.0),
                    max(1.0, h - 1.0),
                    rad,
                ),
                width=1.0,
            )

        cx, cy = self.center_x, self.center_y
        iw = min(w * 0.48, dp(18))
        ih = min(h * 0.44, dp(12.5))
        with self.canvas.after:
            Color(*rgba(self._icon_hex))
            if not self._is_open:
                bh = dp(2.2)
                br = bh * 0.5
                x0 = cx - iw * 0.5
                # Sleek 3-bar Material-style hamburger icon
                RoundedRectangle(pos=(x0, cy + ih * 0.5 - bh * 0.5), size=(iw, bh), radius=[br])
                RoundedRectangle(pos=(x0, cy - bh * 0.5), size=(iw, bh), radius=[br])
                RoundedRectangle(pos=(x0, cy - ih * 0.5 - bh * 0.5), size=(iw * 0.72, bh), radius=[br])
            else:
                r = min(iw, ih) * 0.46
                Line(points=[cx - r, cy - r, cx + r, cy + r], width=dp(1.6), cap="round")
                Line(points=[cx - r, cy + r, cx + r, cy - r], width=dp(1.6), cap="round")


class ModePillButton(Button):
    """Modern rounded mode pill with vector chevron indicator."""

    def __init__(
        self,
        text="BASIC",
        bg_hex="#0F766E",
        fg_hex="#FFFFFF",
        font_sp=9.5,
        width_dp=78,
        height_dp=28,
        on_press_cb=None,
        **kwargs,
    ):
        super().__init__(
            text=text,
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=rgba(fg_hex),
            font_size=sp(font_sp),
            bold=True,
            halign="left",
            valign="middle",
            padding=(dp(9), dp(0)),
            size_hint=(None, None),
            size=(dp(width_dp), dp(height_dp)),
            **kwargs,
        )
        self._bg_hex = bg_hex
        self._fg_hex = fg_hex
        self._is_open = False
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        if on_press_cb is not None:
            self.bind(on_release=lambda _inst: on_press_cb())
        self._redraw()

    def set_pill(self, text=None, bg_hex=None, fg_hex=None, is_open=None):
        if text is not None:
            self.text = text
        if bg_hex is not None:
            self._bg_hex = bg_hex
        if fg_hex is not None:
            self._fg_hex = fg_hex
            self.color = rgba(fg_hex)
        if is_open is not None:
            self._is_open = bool(is_open)
        self._redraw()

    def _redraw(self, *_a):
        self.text_size = (max(self.width - dp(12), dp(20)), self.height)
        self.canvas.before.clear()
        self.canvas.after.clear()
        w, h = self.width, self.height
        if w <= 2 or h <= 2:
            return
        rad = h * 0.5
        base_rgba = rgba(self._bg_hex)
        if self.state == "down":
            base_rgba = (base_rgba[0] * 0.80, base_rgba[1] * 0.80, base_rgba[2] * 0.80, 1.0)

        with self.canvas.before:
            Color(*base_rgba)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[rad])
            Color(1.0, 1.0, 1.0, 0.28)
            Line(
                rounded_rectangle=(
                    self.x + 0.5,
                    self.y + 0.5,
                    max(1.0, w - 1.0),
                    max(1.0, h - 1.0),
                    rad,
                ),
                width=1.0,
            )

        cx = self.right - dp(12)
        cy = self.center_y
        dx = dp(3.4)
        dy = dp(2.1)
        pts = (
            [cx - dx, cy - dy, cx, cy + dy, cx + dx, cy - dy]
            if self._is_open
            else [cx - dx, cy + dy, cx, cy - dy, cx + dx, cy + dy]
        )
        with self.canvas.after:
            Color(*rgba(self._fg_hex))
            Line(points=pts, width=dp(1.4), cap="round", joint="round")


class BadgeLabel(Label):
    """Rounded Material 3 status pill for card headers (100.0%, N2%, Synced, etc.)."""

    def __init__(self, text="--", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=78, **kwargs):
        super().__init__(
            text=text,
            color=rgba(fg_hex),
            font_size=sp(10.2),
            bold=True,
            size_hint=(None, None),
            size=(dp(width_dp), dp(22)),
            halign="center",
            valign="middle",
            **kwargs,
        )
        with self.canvas.before:
            self._bg_col = Color(*rgba(bg_hex))
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(11)])
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_a):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [self.height * 0.5]
        self.text_size = self.size

    def set_badge(self, text, bg_hex=None, fg_hex=None):
        self.text = text
        if bg_hex is not None:
            self._bg_col.rgba = rgba(bg_hex)
        if fg_hex is not None:
            self.color = rgba(fg_hex)


class StyledInput(TextInput):
    """Friendly daylight input field with yellow editable tint & active blue focus ring."""

    def __init__(
        self,
        multiline=False,
        height_dp=34,
        halign="right",
        font_sp=12,
        readonly=False,
        numeric=False,
        **kwargs,
    ):
        if numeric and not multiline and not readonly:
            kwargs.setdefault("input_type", "number")
            kwargs.setdefault("input_filter", "float")
        super().__init__(
            multiline=multiline,
            write_tab=False,
            background_normal="",
            background_active="",
            background_color=rgba("#E5E7EB" if readonly else eng.C_INPUT),
            foreground_color=rgba(eng.C_MUTED if readonly else eng.C_INP_FG),
            cursor_color=rgba(eng.C_BLUE),
            font_size=sp(font_sp),
            halign=halign,
            padding=(dp(6), dp(7) if not multiline else dp(5)),
            size_hint_y=None,
            height=dp(height_dp),
            readonly=readonly,
            **kwargs,
        )
        with self.canvas.after:
            self._bd_col = Color(*rgba("#94A3B8"))
            self._bd = Line(
                rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(6)),
                width=1.0,
            )
        self.bind(pos=self._sync_bd, size=self._sync_bd, focus=self._sync_focus)

    def _sync_bd(self, *_a):
        self._bd.rounded_rectangle = (self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(6))

    def _sync_focus(self, _inst, focused):
        self._bd_col.rgba = rgba(eng.C_BLUE if focused else "#94A3B8")
        self._bd.width = 1.6 if focused else 1.0

    def set_enabled(self, enabled):
        self.disabled = not enabled
        self.background_color = rgba(eng.C_INPUT if enabled else "#E5E7EB")
        self.foreground_color = rgba(eng.C_INP_FG if enabled else eng.C_MUTED)


class StyledSpinner(Spinner):
    """Clean rounded portrait-friendly dropdown selector."""

    def __init__(self, text="", values=(), height_dp=34, font_sp=11.5, **kwargs):
        super().__init__(
            text=text,
            values=tuple(values),
            background_normal="",
            background_down="",
            background_color=rgba(eng.C_INPUT),
            color=rgba(eng.C_INP_FG),
            font_size=sp(font_sp),
            bold=True,
            size_hint_y=None,
            height=dp(height_dp),
            **kwargs,
        )
        if self._dropdown is not None:
            self._dropdown.max_height = dp(300)
            self._dropdown.bar_width = dp(8)
            self._dropdown.scroll_type = ["bars", "content"]
            self._dropdown.scroll_timeout = 250
            self._dropdown.scroll_distance = dp(8)
            self._dropdown.do_scroll_x = False
        with self.canvas.after:
            Color(*rgba("#94A3B8"))
            self._bd = Line(
                rounded_rectangle=(self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(6)),
                width=1.0,
            )
        self.bind(pos=self._sync_bd, size=self._sync_bd)

    def _sync_bd(self, *_a):
        self._bd.rounded_rectangle = (self.x, self.y, max(1.0, self.width), max(1.0, self.height), dp(6))


class Card(BgBox):
    """Modern rounded Material 3 card with optional '?' help button & plain-English hint."""

    def __init__(self, title, header_bg=eng.C_SLATE, help_cb=None, hint_text=None, **kwargs):
        super().__init__(
            orientation="vertical",
            bg_hex=eng.C_CARD,
            border_hex=eng.C_CARD_BD,
            radius_dp=10,
            size_hint_y=None,
            **kwargs,
        )
        self.bind(minimum_height=self.setter("height"))

        self.header = BgBox(
            orientation="horizontal",
            bg_hex=header_bg,
            radius_dp=8,
            size_hint_y=None,
            height=dp(32),
            padding=(dp(8), dp(4)),
            spacing=dp(5),
        )
        self.title_lbl = Label(
            text=title,
            color=rgba("#FFFFFF"),
            font_size=sp(11.3),
            bold=True,
            halign="left",
            valign="middle",
        )
        self.title_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        self.header.add_widget(self.title_lbl)
        if help_cb is not None:
            self.header.add_widget(HelpCircleButton(on_press_cb=help_cb, size_dp=22))
        self.add_widget(self.header)

        self.hint_lbl = None
        if hint_text:
            self.hint_lbl = WrapLabel(
                text=hint_text,
                fg_hex="#1E3A8A",
                bg_hex="#E0F2FE",
                font_sp=10.0,
                pad_x=8,
                pad_y=4,
                min_h=22,
                radius_dp=0,
            )
            self.add_widget(self.hint_lbl)

        self.body = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=(dp(7), dp(7)),
            spacing=dp(5),
        )
        self.body.bind(minimum_height=self.body.setter("height"))
        self.add_widget(self.body)

    def set_hint_visible(self, visible):
        if self.hint_lbl is None:
            return
        if visible:
            if self.hint_lbl.parent is None:
                self.add_widget(self.hint_lbl, index=1)
        else:
            if self.hint_lbl.parent is not None:
                self.remove_widget(self.hint_lbl)


class CollapsibleCard(BgBox):
    """Rounded fold/unfold card container for Ops 52 & Parameters sections."""

    def __init__(self, title, expanded=True, accent=eng.C_SLATE, **kwargs):
        super().__init__(
            orientation="vertical",
            bg_hex=eng.C_CARD,
            border_hex=eng.C_CARD_BD,
            radius_dp=10,
            size_hint_y=None,
            **kwargs,
        )
        self.bind(minimum_height=self.setter("height"))
        self.title_text = title
        self.expanded = bool(expanded)

        self.hdr_btn = FlatButton(
            text=self._fmt_title(),
            bg_hex=accent,
            fg_hex="#FFFFFF",
            font_sp=11.3,
            bold=True,
            height_dp=34,
            radius_dp=8,
            on_press_cb=self.toggle,
        )
        self.hdr_btn.halign = "left"
        self.hdr_btn.padding = (dp(8), dp(2))
        self.add_widget(self.hdr_btn)

        self.body = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=(dp(6), dp(6)),
            spacing=dp(4),
        )
        self.body.bind(minimum_height=self.body.setter("height"))
        if self.expanded:
            self.add_widget(self.body)

    def _fmt_title(self):
        return f"{'[-]' if self.expanded else '[+]'}  {self.title_text}"

    def set_expanded(self, state):
        state = bool(state)
        if state == self.expanded:
            return
        self.expanded = state
        self.hdr_btn.text = self._fmt_title()
        if state:
            if self.body.parent is None:
                self.add_widget(self.body)
        else:
            if self.body.parent is not None:
                self.remove_widget(self.body)

    def toggle(self):
        self.set_expanded(not self.expanded)


def make_scroll_container():
    """Create a smooth touch-scrolling ScrollView + vertical BoxLayout."""
    sv = ScrollView(
        do_scroll_x=False,
        do_scroll_y=True,
        bar_width=dp(5),
        scroll_type=["bars", "content"],
    )
    inner = BoxLayout(
        orientation="vertical",
        size_hint_y=None,
        padding=(dp(5), dp(5)),
        spacing=dp(6),
    )
    inner.bind(minimum_height=inner.setter("height"))
    sv.add_widget(inner)
    return sv, inner


def scroll_to_widget(scroll_view, target_widget):
    """Smoothly jump a ScrollView to any descendant card."""
    if scroll_view is None or target_widget is None:
        return
    try:
        scroll_view.scroll_to(target_widget, padding=dp(8), animate=True)
    except Exception:
        pass


# ==============================================================================
# MAIN KIVY APPLICATION SHELL
# ==============================================================================
class BFMasterKivyApp(App):
    """Unified Blast Furnace Master Engineering Suite (Kivy Android APK)."""

    def build(self):
        try:
            return self._build_ui()
        except Exception:
            import traceback
            tb = traceback.format_exc()
            try:
                log_dir = os.path.dirname(os.path.realpath(__file__))
                with open(os.path.join(log_dir, "bf_crash_log.txt"), "w", encoding="utf-8") as fh:
                    fh.write(f"engine: {getattr(eng, '__file__', 'unknown')}\n\n{tb}")
            except Exception:
                pass
            err_root = BgBox(orientation="vertical", bg_hex="#FFFFFF", padding=dp(10), spacing=dp(8))
            err_root.add_widget(WrapLabel(
                "STARTUP ERROR (Check engine.py / main.py sync)",
                fg_hex="#FFFFFF", bg_hex=eng.C_RED, font_sp=13, bold=True, pad_x=8, pad_y=6, min_h=34,
            ))
            sv = ScrollView(do_scroll_x=False, do_scroll_y=True)
            sv.add_widget(WrapLabel(
                f"engine loaded from:\n{getattr(eng, '__file__', 'unknown')}\n\n{tb}",
                fg_hex="#1A202C", bg_hex="#FEF2F2", font_sp=10.5, pad_x=6, pad_y=6, min_h=80,
            ))
            err_root.add_widget(sv)
            return err_root

    def _build_ui(self):
        self.title = f"BF Master Suite v{eng.APP_VERSION}"
        self._request_android_permissions()
        eng.set_android_data_dir(self.user_data_dir)

        # Auto-load unified single-file defaults on startup
        self.config_path = eng.get_default_config_path()
        self.data, self._loaded_saved, self.config_path = eng.load_unified_data(self.config_path)

        # Debounce & lifecycle guards
        self._updating = True
        self._recalc_ev = None
        self._status_ev = None
        self._busy_running = False
        self._last_exported_pdf = None

        # Cached calculation snapshots
        self._last_cfg = None
        self._last_burden = None
        self._last_bf52 = None
        self._last_health = None
        self._blt_data = None
        self._blt_error = None
        self._baseline_blt = None
        self._baseline_name = ""
        self._last_report = ""

        # Unified ReactiveVar Registries (Zero hardcoded constants)
        self.meta_vars = {}
        self.hm_vars = {}
        self.mmix_vars = {}
        self.flux_adv_vars = {}
        self.blast_vars = {}
        self.abp_vars = {}
        self.assay_vars = {}
        self.blt_vars = {}
        self.param_vars = {}
        self.solver_vars = {}
        self.mat_vars = {}
        self.mat_name_vars = {}

        # Dynamic Widget Registries populated by Tabs 1-6
        self.kpi_boxes = {}
        self.tab_buttons = {}
        self.mat_name_lbls = {}
        self.mat_info_lbls = {}
        self.sub_badges = {}
        self.coke_entry_widgets = {}
        self.cat_wet_lbls = {}
        self.res_lbls = {}
        self.blend_lbls = {}
        self.jump_targets = {}
        self.bf52_val_lbls = {}
        self.bf52_unit_lbls = {}
        self.bf52_cards = []
        self.param_cards = []
        self.chart_buttons = []
        self.current_chart = 0
        self.active_rm_cat = "Sinter"
        self.preset_var = ReactiveVar("", on_change=None)
        self.ui_mode = self.data.get("meta", {}).get("ui_mode", "basic")
        if self.ui_mode not in eng.UI_MODES:
            self.ui_mode = "basic"
        self.simple_hints = bool(self.data.get("meta", {}).get("simple_hints", True))
        self._top_menu_open = False
        self._allowed_charts = list(eng.UI_MODE_META[self.ui_mode]["charts"])
        self._hint_cards = []
        self._tab_guide_strips = []
        self._coach_action_id = "export_pdf"

        self._init_all_vars()

        # Root Portrait Shell (Top Header + Tappable KPI Strip + Main Screen + Bottom Thumb Nav)
        root = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        root.add_widget(self._build_header(self._loaded_saved))
        root.add_widget(self._build_kpi_bar())

        self.sm = ScreenManager(transition=NoTransition())
        self.screens = {}
        for tab_id in ("burden", "rm3x", "ops52", "blt", "charts", "solve", "units", "params"):
            scr = Screen(name=tab_id)
            self.sm.add_widget(scr)
            self.screens[tab_id] = scr
        root.add_widget(self.sm)
        root.add_widget(self._build_tab_bar())

        # Build Tabs 1-8
        self._build_tab1(self.screens["burden"])
        self._build_tab2(self.screens["rm3x"])
        self._build_tab3(self.screens["ops52"])
        self._build_tab4(self.screens["blt"])
        self._build_tab5(self.screens["charts"])
        self._build_tab8_solvers(self.screens["solve"])
        self._build_tab7_units(self.screens["units"])
        self._build_tab6(self.screens["params"])

        self._apply_simple_hints(self.simple_hints, announce=False)
        self._apply_ui_mode(self.ui_mode, announce=False, close_menu=True)
        self._switch_tab("burden")
        self._updating = False
        Clock.schedule_once(self._startup_compute, 0.20)
        return root

    def _request_android_permissions(self):
        if platform == "android":
            try:
                from android.permissions import Permission, request_permissions
                request_permissions([
                    Permission.WRITE_EXTERNAL_STORAGE,
                    Permission.READ_EXTERNAL_STORAGE,
                ])
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Popups (Kivy replacements for tkinter.messagebox)
    # ------------------------------------------------------------------
    def show_info(self, title, message):
        self._show_msg_popup(title, message, accent=eng.C_BLUE)

    def show_error(self, title, message):
        self._show_msg_popup(title, message, accent=eng.C_RED)

    def _show_msg_popup(self, title, message, accent=eng.C_NAVY):
        box = BgBox(orientation="vertical", bg_hex=eng.C_CARD, padding=dp(10), spacing=dp(8))
        sv = ScrollView(do_scroll_x=False, do_scroll_y=True)
        lbl = WrapLabel(text=str(message), fg_hex=eng.C_TEXT, font_sp=12, pad_x=4, pad_y=4)
        sv.add_widget(lbl)
        box.add_widget(sv)
        pop = Popup(
            title=str(title),
            content=box,
            size_hint=(0.92, None),
            height=dp(260),
            title_color=rgba("#FFFFFF"),
            separator_color=rgba(accent),
        )
        btn = FlatButton(text="OK", bg_hex=accent, height_dp=38, on_press_cb=pop.dismiss)
        box.add_widget(btn)
        pop.open()

    def show_confirm(self, title, message, on_yes):
        box = BgBox(orientation="vertical", bg_hex=eng.C_CARD, padding=dp(10), spacing=dp(8))
        lbl = WrapLabel(text=str(message), fg_hex=eng.C_TEXT, font_sp=12, pad_x=4, pad_y=4)
        box.add_widget(lbl)
        row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        pop = Popup(
            title=str(title),
            content=box,
            size_hint=(0.90, None),
            height=dp(210),
            title_color=rgba("#FFFFFF"),
            separator_color=rgba(eng.C_AMBER),
        )
        def _do_yes():
            pop.dismiss()
            on_yes()
        row.add_widget(FlatButton(text="CANCEL", bg_hex="#64748B", height_dp=38, on_press_cb=pop.dismiss))
        row.add_widget(FlatButton(text="CONFIRM", bg_hex=eng.C_RED, height_dp=38, on_press_cb=_do_yes))
        box.add_widget(row)
        pop.open()

    def show_pdf_export_popup(self, title, message, pdf_path):
        """Export confirmation popup with 1-tap Android Share button."""
        self._last_exported_pdf = pdf_path
        box = BgBox(orientation="vertical", bg_hex=eng.C_CARD, padding=dp(10), spacing=dp(8))
        sv = ScrollView(do_scroll_x=False, do_scroll_y=True)
        lbl = WrapLabel(text=str(message), fg_hex=eng.C_TEXT, font_sp=12, pad_x=4, pad_y=4)
        sv.add_widget(lbl)
        box.add_widget(sv)
        pop = Popup(
            title=str(title),
            content=box,
            size_hint=(0.92, None),
            height=dp(265),
            title_color=rgba("#FFFFFF"),
            separator_color=rgba(eng.C_PURPLE),
        )
        row = GridLayout(cols=2, size_hint_y=None, height=dp(38), spacing=dp(8))

        def _do_share():
            pop.dismiss()
            self._share_pdf_path(pdf_path)

        row.add_widget(FlatButton(text="SHARE PDF", bg_hex=eng.C_GREEN, height_dp=38, on_press_cb=_do_share))
        row.add_widget(FlatButton(text="OK", bg_hex=eng.C_BLUE, height_dp=38, on_press_cb=pop.dismiss))
        box.add_widget(row)
        pop.open()

    def _share_pdf_path(self, pdf_path):
        if not pdf_path or not os.path.exists(pdf_path):
            self.show_error("No PDF Ready", "Export a Burden PDF or Master Shift PDF first.")
            return
        ok, msg = eng.share_file_android(pdf_path, mime_type="application/pdf", title="Share Blast Furnace PDF")
        if ok:
            self._set_status(msg, "#86EFAC", 3.0)
        else:
            self.show_info("PDF Share", msg)

    def _run_busy(self, title, message, work_fn):
        """Show a busy dialog & yield one frame before running heavy CPU/PDF work."""
        if self._busy_running:
            return
        self._busy_running = True
        self._set_status(message, "#FDE68A", 0.0)
        box = BgBox(orientation="vertical", bg_hex=eng.C_CARD, padding=dp(12), spacing=dp(8))
        box.add_widget(
            WrapLabel(
                str(message), fg_hex=eng.C_NAVY, font_sp=12, bold=True,
                halign="center", pad_x=6, pad_y=8, min_h=48,
            )
        )
        pop = Popup(
            title=str(title),
            content=box,
            size_hint=(0.82, None),
            height=dp(150),
            auto_dismiss=False,
            title_color=rgba("#FFFFFF"),
            separator_color=rgba(eng.C_BLUE),
        )
        pop.open()

        def _exec(_dt):
            try:
                work_fn()
            finally:
                try:
                    pop.dismiss()
                except Exception:
                    pass
                self._busy_running = False

        Clock.schedule_once(_exec, 0.06)


    # ------------------------------------------------------------------
    # Persistent Top Header + Collapsible Mode Menu, KPI Strip & Tab Bar
    # ------------------------------------------------------------------
    def _tier_allows(self, req_tier, mode=None):
        cur = mode or self.ui_mode
        return eng.TIER_RANK.get(cur, 0) >= eng.TIER_RANK.get(req_tier, 0)

    def _rebuild_tiered_box(self, container, items, mode=None):
        """Show only widgets permitted in the active mode (zero blank gaps)."""
        if container is None:
            return
        container.clear_widgets()
        for w, req_tier in items:
            if self._tier_allows(req_tier, mode):
                container.add_widget(w)

    def _rebuild_tiered_grid(self, grid, items, mode=None, max_cols=None, row_h_dp=32, spacing_dp=3, pad_y_dp=6):
        """Rebuild a GridLayout with mode-permitted children and exact dynamic height."""
        if grid is None:
            return 0
        grid.clear_widgets()
        visible = [w for w, req_tier in items if self._tier_allows(req_tier, mode)]
        n = len(visible)
        if n == 0:
            grid.height = 0
            return 0
        cols = min(n, max_cols) if max_cols else n
        grid.cols = max(1, cols)
        for w in visible:
            grid.add_widget(w)
        rows = int(math.ceil(n / float(grid.cols)))
        grid.height = dp(rows * row_h_dp + max(0, rows - 1) * spacing_dp + pad_y_dp)
        return n

    def _build_header(self, loaded):
        hdr = BgBox(
            orientation="vertical",
            bg_hex=eng.C_NAVY,
            border_hex="#334155",
            size_hint_y=None,
            padding=(dp(6), dp(5)),
            spacing=dp(4),
        )
        hdr.bind(minimum_height=hdr.setter("height"))
        self.hdr_box = hdr

        # Compact Top Row: Modern Menu Icon | Title | Mode Pill | (+LOG, Health in Pro/Expert)
        top_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(5))
        self.hdr_top_row = top_row

        self.hdr_menu_btn = ModernMenuButton(
            bg_hex="#26466D",
            active_hex=eng.UI_MODE_META[self.ui_mode]["accent"],
            width_dp=38,
            height_dp=30,
            on_press_cb=self._toggle_top_menu,
        )
        self.hdr_title_lbl = Label(
            text=f"BF MASTER v{eng.APP_VERSION}",
            color=rgba("#FFFFFF"),
            font_size=sp(12.2),
            bold=True,
            halign="left",
            valign="middle",
        )
        self.hdr_title_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))

        self.hdr_mode_pill = ModePillButton(
            text=eng.UI_MODE_META[self.ui_mode]["label"],
            bg_hex=eng.UI_MODE_META[self.ui_mode]["accent"],
            font_sp=9.5,
            width_dp=78,
            height_dp=28,
            on_press_cb=self._toggle_top_menu,
        )
        self.hdr_log_btn = FlatButton(
            text="+ LOG",
            bg_hex="#0E7490",
            font_sp=9.6,
            height_dp=28,
            size_hint_x=None,
            width=dp(50),
            on_press_cb=self.on_log_shift_snapshot,
        )
        self.hdr_help_btn = HelpCircleButton(
            on_press_cb=self._show_quick_start_tour,
            size_dp=28,
            bg_hex="#E0F2FE",
            fg_hex=eng.C_NAVY,
        )
        self.hdr_health_btn = FlatButton(
            text="H: --",
            bg_hex=eng.C_SLATE,
            font_sp=9.6,
            height_dp=28,
            size_hint_x=None,
            width=dp(58),
            on_press_cb=self._jump_to_advisor,
        )
        self._hdr_top_items = [
            (self.hdr_menu_btn,   "basic"),
            (self.hdr_title_lbl,  "basic"),
            (self.hdr_mode_pill,  "basic"),
            (self.hdr_help_btn,   "basic"),
            (self.hdr_log_btn,    "pro"),
            (self.hdr_health_btn, "pro"),
        ]
        self._rebuild_tiered_box(top_row, self._hdr_top_items, self.ui_mode)
        hdr.add_widget(top_row)

        # Collapsible Top Menu Drawer (Starts Collapsed by Default)
        menu = BgBox(
            orientation="vertical",
            bg_hex="#172B47",
            border_hex="#38BDF8",
            size_hint_y=None,
            padding=(dp(6), dp(6)),
            spacing=dp(5),
        )
        menu.bind(minimum_height=menu.setter("height"))
        self.top_menu_panel = menu

        m_hdr = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24), spacing=dp(4))
        m_hdr.add_widget(
            WrapLabel(
                "WORKSPACE MODE (TAP TO SWITCH)",
                fg_hex="#E2E8F0", font_sp=10.0, bold=True, pad_x=2, pad_y=1, min_h=22,
            )
        )
        m_hdr.add_widget(
            FlatButton(
                "30s GUIDE",
                bg_hex="#0284C7",
                font_sp=9.0,
                height_dp=24,
                size_hint_x=None,
                width=dp(74),
                on_press_cb=self._show_quick_start_tour,
            )
        )
        m_hdr.add_widget(
            FlatButton(
                "MODES",
                bg_hex="#334155",
                font_sp=9.0,
                height_dp=24,
                size_hint_x=None,
                width=dp(60),
                on_press_cb=self._show_mode_guide_popup,
            )
        )
        menu.add_widget(m_hdr)

        mode_row = GridLayout(cols=3, size_hint_y=None, height=dp(42), spacing=dp(4))
        self.mode_select_btns = {}
        for mid in eng.UI_MODES:
            meta = eng.UI_MODE_META[mid]
            btn = FlatButton(
                text=f"{meta['label']}\n({meta['pct']})",
                bg_hex="#334155",
                fg_hex="#E2E8F0",
                font_sp=10.0,
                height_dp=42,
                on_press_cb=lambda m=mid: self._apply_ui_mode(m, announce=True, close_menu=True),
            )
            mode_row.add_widget(btn)
            self.mode_select_btns[mid] = btn
        menu.add_widget(mode_row)

        self.menu_mode_desc = WrapLabel(
            "", fg_hex="#DBEAFE", bg_hex="#172554",
            font_sp=9.8, pad_x=5, pad_y=3, min_h=24,
        )
        menu.add_widget(self.menu_mode_desc)

        self.menu_hints_btn = FlatButton(
            text="SIMPLE HINTS & COACH: ON (TAP TO HIDE)",
            bg_hex="#0F766E",
            font_sp=9.8,
            height_dp=30,
            on_press_cb=self._toggle_simple_hints,
        )
        menu.add_widget(self.menu_hints_btn)

        self.hdr_act_row = GridLayout(cols=4, size_hint_y=None, height=dp(32), spacing=dp(4))
        self._hdr_act_items = [
            (FlatButton("SAVE DEF",   eng.C_GREEN,  font_sp=10.0, height_dp=32, on_press_cb=self.save_defaults),        "basic"),
            (FlatButton("RELOAD",     eng.C_AMBER,  font_sp=10.0, height_dp=32, on_press_cb=self.reload_defaults),      "basic"),
            (FlatButton("BURDEN PDF", eng.C_BLUE,   font_sp=10.0, height_dp=32, on_press_cb=self.on_export_burden_pdf), "basic"),
            (FlatButton("SHIFT PDF",  eng.C_PURPLE, font_sp=10.0, height_dp=32, on_press_cb=self.on_export_master_pdf), "pro"),
        ]
        menu.add_widget(self.hdr_act_row)

        init_msg = (
            f"Auto-loaded defaults ({os.path.basename(self.config_path)})"
            if loaded
            else "Loaded factory defaults | Tap top menu icon to switch Basic/Pro/Expert"
        )
        self.status_lbl = WrapLabel(
            text=init_msg, fg_hex="#CBD5E1", font_sp=9.8, pad_x=2, pad_y=1, min_h=17
        )
        hdr.add_widget(self.status_lbl)
        return hdr

    def _toggle_top_menu(self, force_state=None):
        new_state = (not self._top_menu_open) if force_state is None else bool(force_state)
        self._top_menu_open = new_state
        meta = eng.UI_MODE_META[self.ui_mode]
        self.hdr_menu_btn.set_menu_state(new_state, active_hex=meta["accent"])
        self.hdr_mode_pill.set_pill(text=meta["label"], bg_hex=meta["accent"], is_open=new_state)
        if new_state:
            if self.top_menu_panel.parent is None:
                # Insert drawer right between top_row and status_lbl
                self.hdr_box.add_widget(self.top_menu_panel, index=1)
        else:
            if self.top_menu_panel.parent is not None:
                self.hdr_box.remove_widget(self.top_menu_panel)

    def _show_mode_guide_popup(self):
        lines = [
            "3-TIER WORKSPACE MODES",
            "Switch anytime from the top menu button without losing any entered data.",
            "",
            eng.UI_MODE_META["basic"]["summary"],
            "",
            eng.UI_MODE_META["pro"]["summary"],
            "",
            eng.UI_MODE_META["expert"]["summary"],
        ]
        self.show_info("Basic / Pro / Expert Mode Guide", "\n".join(lines))

    def _show_quick_start_tour(self):
        self.show_info("How To Use (30-Second Guide)", eng.QUICK_START_TOUR_TEXT)

    def _show_card_help(self, help_key):
        title, body = eng.CARD_SIMPLE_HELP.get(
            help_key, ("Quick Help", "Edit yellow boxes to update live furnace calculations.")
        )
        self.show_info(title, body)

    def _show_kpi_explainer(self, kpi_key):
        info = eng.KPI_PLAIN_HELP.get(kpi_key)
        if not info:
            return
        cur_val = self.kpi_boxes[kpi_key]._val_lbl.text if kpi_key in self.kpi_boxes else "--"
        msg = (
            f"Current Value: {cur_val}\n\n"
            f"What is this?\n{info['what']}\n\n"
            f"What is GOOD?\n{info['good']}\n\n"
            f"How to adjust it:\n{info['fix']}"
        )
        jump_tab = info.get("jump_tab")
        box = BgBox(orientation="vertical", bg_hex=eng.C_CARD, padding=dp(10), spacing=dp(8))
        sv = ScrollView(do_scroll_x=False, do_scroll_y=True)
        sv.add_widget(WrapLabel(text=msg, fg_hex=eng.C_TEXT, font_sp=11.8, pad_x=4, pad_y=4))
        box.add_widget(sv)
        pop = Popup(
            title=info["title"],
            content=box,
            size_hint=(0.92, None),
            height=dp(300),
            title_color=rgba("#FFFFFF"),
            separator_color=rgba(eng.C_BLUE),
        )
        can_jump = bool(jump_tab and jump_tab in eng.UI_MODE_META[self.ui_mode]["tabs"])
        row = GridLayout(cols=2 if can_jump else 1, size_hint_y=None, height=dp(38), spacing=dp(8))
        if can_jump:
            def _go():
                pop.dismiss()
                self._switch_tab(jump_tab)
                if kpi_key == "b2":
                    Clock.schedule_once(lambda _dt: scroll_to_widget(self.tab1_scroll, self.jump_targets.get("flux_adv")), 0.05)
                elif kpi_key == "health" and self._tier_allows("pro"):
                    self._select_tab5_subtab("advisor")
            row.add_widget(FlatButton("GO TO FIX", bg_hex=eng.C_GREEN, height_dp=38, on_press_cb=_go))
        row.add_widget(FlatButton("GOT IT", bg_hex=eng.C_BLUE, height_dp=38, on_press_cb=pop.dismiss))
        box.add_widget(row)
        pop.open()

    def _toggle_simple_hints(self):
        self._apply_simple_hints(not self.simple_hints, announce=True)

    def _apply_simple_hints(self, enabled, announce=False):
        self.simple_hints = bool(enabled)
        if "simple_hints" in self.meta_vars:
            self.meta_vars["simple_hints"].set(self.simple_hints, notify=False)
        if hasattr(self, "menu_hints_btn"):
            if self.simple_hints:
                self.menu_hints_btn.set_style(bg_hex="#0F766E", text="SIMPLE HINTS & COACH: ON (TAP TO HIDE)")
            else:
                self.menu_hints_btn.set_style(bg_hex="#475569", text="SIMPLE HINTS & COACH: OFF (TAP TO SHOW)")
        for card in self._hint_cards:
            try:
                card.set_hint_visible(self.simple_hints)
            except Exception:
                pass
        for parent_box, strip in self._tab_guide_strips:
            try:
                if self.simple_hints:
                    if strip.parent is None:
                        parent_box.add_widget(strip, index=len(parent_box.children))
                else:
                    if strip.parent is not None:
                        parent_box.remove_widget(strip)
            except Exception:
                pass
        if hasattr(self, "_t1_parent") and hasattr(self, "_t1_card_items"):
            self._rebuild_tab1_cards()
        if announce:
            self._set_status(
                "Simple Hints & Smart Coach ON" if self.simple_hints else "Compact Expert View (Hints hidden)",
                "#86EFAC", 2.6,
            )

    def _add_tab_guide_strip(self, parent_box, tab_key):
        txt = eng.TAB_SIMPLE_GUIDES.get(tab_key, "")
        if not txt:
            return None
        strip = WrapLabel(
            text=txt,
            fg_hex="#0F3D5E",
            bg_hex="#E0F2FE",
            border_hex="#7DD3FC",
            font_sp=10.2,
            bold=True,
            pad_x=7,
            pad_y=5,
            min_h=28,
            radius_dp=8,
        )
        parent_box.add_widget(strip)
        self._tab_guide_strips.append((parent_box, strip))
        return strip

    def _build_kpi_bar(self):
        bar = BgGrid(
            cols=6,
            bg_hex=eng.C_KPI_BAR,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(48),
            padding=(dp(3), dp(4)),
            spacing=dp(3),
        )
        self.kpi_bar = bar
        self._kpi_items = []
        kpis = [
            ("hm_day",    "Iron t/d ?", "basic"),
            ("b2",        "Slag B2 ?",  "basic"),
            ("fuel_rate", "Fuel ?",     "basic"),
            ("raft",      "Flame ?",    "basic"),
            ("dci",       "DCI ?",      "pro"),
            ("health",    "Score ?",    "pro"),
        ]
        for key, title, req_tier in kpis:
            tile = KpiTileButton(
                title=title,
                on_press_cb=lambda k=key: self._show_kpi_explainer(k),
            )
            bar.add_widget(tile)
            self.kpi_boxes[key] = tile
            self._kpi_items.append((tile, req_tier))
        return bar

    def _build_tab_bar(self):
        """Thumb-zone Bottom Navigation Dock (Deep Midnight Ribbon + Glowing Active Pill)."""
        bar = BgGrid(
            cols=4,
            bg_hex=eng.C_DARK,
            border_hex="#334155",
            size_hint_y=None,
            height=dp(72),
            padding=(dp(4), dp(5)),
            spacing=dp(4),
        )
        self.tab_bar = bar
        self._tab_items = []
        tabs = [
            ("burden", "Burden",    "basic"),
            ("rm3x",   "Materials", "basic"),
            ("ops52",  "Blast",     "basic"),
            ("blt",    "BLT Sim",   "pro"),
            ("charts", "Charts",    "basic"),
            ("solve",  "Solvers",   "expert"),
            ("units",  "Units",     "pro"),
            ("params", "Settings",  "basic"),
        ]
        for tid, label, req_tier in tabs:
            btn = FlatButton(
                text=label,
                bg_hex=eng.C_DOCK_PILL,
                fg_hex="#E2E8F0",
                border_hex=eng.C_DOCK_BD,
                font_sp=10.2,
                height_dp=32,
                radius_dp=10,
                on_press_cb=lambda k=tid: self._switch_tab(k),
            )
            bar.add_widget(btn)
            self.tab_buttons[tid] = btn
            self._tab_items.append((btn, req_tier))
        return bar

    def _switch_tab(self, tab_id):
        allowed_tabs = eng.UI_MODE_META[self.ui_mode]["tabs"]
        if tab_id not in allowed_tabs:
            tab_id = allowed_tabs[0]
        self.sm.current = tab_id
        for tid, btn in self.tab_buttons.items():
            if tid == tab_id:
                btn.set_style(bg_hex=eng.C_DOCK_ACT, fg_hex="#FFFFFF", border_hex=eng.C_DOCK_ACT_BD)
            else:
                btn.set_style(bg_hex=eng.C_DOCK_PILL, fg_hex="#E2E8F0", border_hex=eng.C_DOCK_BD)
        if tab_id == "charts" and hasattr(self, "_on_enter_charts_tab"):
            self._on_enter_charts_tab()
        elif tab_id == "solve" and hasattr(self, "_on_enter_solvers_tab"):
            self._on_enter_solvers_tab()
        elif tab_id == "units" and hasattr(self, "_on_enter_units_tab"):
            self._on_enter_units_tab()

    def _apply_ui_mode(self, mode, announce=True, close_menu=True):
        """Apply Basic (56%), Pro (76%), or Expert (100%) visibility across the entire app."""
        if mode not in eng.UI_MODES:
            mode = "basic"
        self.ui_mode = mode
        if "ui_mode" in self.meta_vars:
            self.meta_vars["ui_mode"].set(mode, notify=False)
        meta = eng.UI_MODE_META[mode]
        self._allowed_charts = list(meta["charts"])

        # 1. Top Header, Collapsible Menu & Action Row
        self._rebuild_tiered_box(self.hdr_top_row, self._hdr_top_items, mode)
        menu_open_now = bool(self._top_menu_open and not close_menu)
        self.hdr_menu_btn.set_menu_state(menu_open_now, active_hex=meta["accent"])
        self.hdr_mode_pill.set_pill(text=meta["label"], bg_hex=meta["accent"], fg_hex="#FFFFFF", is_open=menu_open_now)
        for mid, btn in self.mode_select_btns.items():
            mm = eng.UI_MODE_META[mid]
            if mid == mode:
                btn.set_style(bg_hex=mm["accent"], fg_hex="#FFFFFF")
            else:
                btn.set_style(bg_hex="#334155", fg_hex="#CBD5E1")
        self.menu_mode_desc.text = f"{meta['label']} ({meta['pct']}): {meta['tagline']}"
        self._rebuild_tiered_grid(self.hdr_act_row, self._hdr_act_items, mode, max_cols=4, row_h_dp=32, spacing_dp=4, pad_y_dp=0)

        # 2. KPI Bar (4 tappable KPIs in Basic, 6 in Pro/Expert)
        self._rebuild_tiered_grid(self.kpi_bar, self._kpi_items, mode, max_cols=6, row_h_dp=42, spacing_dp=3, pad_y_dp=8)

        # 3. Bottom Thumb Navigation Bar (5 tabs 1-row in Basic, 7-8 tabs 2-row in Pro/Expert)
        tab_cols = 5 if mode == "basic" else 4
        self._rebuild_tiered_grid(self.tab_bar, self._tab_items, mode, max_cols=tab_cols, row_h_dp=32, spacing_dp=4, pad_y_dp=10)

        # 4. Tab 1 (Burden): Jump bar, Coach & PCI/Link cards
        if hasattr(self, "_t1_jbar_items"):
            j_cols = 5 if mode == "basic" else 3
            self._rebuild_tiered_grid(self._t1_jbar, self._t1_jbar_items, mode, max_cols=j_cols, row_h_dp=30, spacing_dp=3, pad_y_dp=6)
        if hasattr(self, "_t1_card_items"):
            self._rebuild_tab1_cards(mode)

        # 5. Tab 2 (RM 3x): Supplementary Oxide Assays (Expert only)
        if hasattr(self, "_t2_card_items"):
            self._rebuild_tiered_box(self._t2_parent, self._t2_card_items, mode)

        # 6. Tab 3 (Ops 52): Nav bar, link row, ABP card & 7 formula sections
        if hasattr(self, "_t3_nav_items"):
            self._rebuild_tiered_grid(self._t3_nav_row, self._t3_nav_items, mode, max_cols=4, row_h_dp=30, spacing_dp=3, pad_y_dp=6)
        if hasattr(self, "_t3_lnk_items"):
            self._rebuild_tiered_grid(self._t3_lnk_row, self._t3_lnk_items, mode, max_cols=3, row_h_dp=34, spacing_dp=4, pad_y_dp=0)
        if hasattr(self, "_t3_parent_items"):
            self._rebuild_tiered_box(self._t3_parent, self._t3_parent_items, mode)
        if hasattr(self, "_t3_res_title"):
            self._t3_res_title.text = {
                "basic":  "3. LIVE CORE BLAST, TOP GAS & TUYERE FORMULAS",
                "pro":    "3. LIVE PROCESS, ABP & HEARTH FORMULAS",
                "expert": "3. LIVE 52 PROCESS, HEARTH & O2 BALANCE RESULTS",
            }[mode]

        # 7. Tab 4 (BLT Sim): Presets card & button (Expert only)
        if hasattr(self, "_t4_top_items"):
            self._rebuild_tiered_grid(self._t4_top_row, self._t4_top_items, mode, max_cols=4, row_h_dp=30, spacing_dp=3, pad_y_dp=6)
        if hasattr(self, "_t4_parent_items"):
            self._rebuild_tiered_box(self._t4_parent, self._t4_parent_items, mode)
        if hasattr(self, "_t4_res_body_items"):
            self._rebuild_tiered_box(self._t4_res_body, self._t4_res_body_items, mode)

        # 8. Tab 5 (Charts): Sub-tabs, allowed chart grid, legend & bottom bars
        if hasattr(self, "_t5_sub_items"):
            n_ch = len(self._allowed_charts)
            self._tab5_sub_btns["charts"].text = f"{n_ch} Charts"
            self._rebuild_tiered_grid(self._t5_sub_bar, self._t5_sub_items, mode, max_cols=4, row_h_dp=30, spacing_dp=2, pad_y_dp=4)
        if hasattr(self, "_t5_chart_grid"):
            ch_items = [(self.chart_buttons[i], "basic") for i in self._allowed_charts]
            ch_cols = 2 if mode == "basic" else 5
            self._rebuild_tiered_grid(self._t5_chart_grid, ch_items, mode, max_cols=ch_cols, row_h_dp=28, spacing_dp=2, pad_y_dp=2)
        if hasattr(self, "_t5_legend_lbl"):
            self._t5_legend_lbl.text = {
                "basic":  "Basic Charts: Slag Fluidity Window & Fuel/Carbon Split",
                "pro":    "Pro Charts: Core BLT Physics (5) + ABP, Slag, Fuel & Trend (4)",
                "expert": "Expert Charts: All 10 BLT Physics + All 5 Process & Trend Charts",
            }[mode]
        if hasattr(self, "_t5_exp_items"):
            exp_items = [
                (w, t) for w, t, only_basic in self._t5_exp_items
                if (only_basic and mode == "basic") or (not only_basic and self._tier_allows(t, mode))
            ]
            self._t5_exp_bar.clear_widgets()
            self._t5_exp_bar.cols = max(1, len(exp_items))
            for w, _ in exp_items:
                self._t5_exp_bar.add_widget(w)
        if hasattr(self, "_t5_rpt_btn_items"):
            self._rebuild_tiered_grid(self._t5_rpt_btn_row, self._t5_rpt_btn_items, mode, max_cols=4, row_h_dp=34, spacing_dp=3, pad_y_dp=0)

        # 9. Tab 6 (Params): Parameter cards & Export buttons
        if hasattr(self, "_t6_parent_items"):
            self._rebuild_tiered_box(self._t6_parent, self._t6_parent_items, mode)
        if hasattr(self, "_t6_exp_grid_items"):
            self._rebuild_tiered_grid(self._t6_exp_grid, self._t6_exp_grid_items, mode, max_cols=2, row_h_dp=36, spacing_dp=4, pad_y_dp=2)
        if hasattr(self, "_t6_exp_body_items"):
            self._rebuild_tiered_box(self._t6_exp_body, self._t6_exp_body_items, mode)

        # 10. Tab 7 (Units): Sub-tabs (2 in Pro, 4 in Expert)
        if hasattr(self, "_t7_sub_items"):
            self._rebuild_tiered_grid(self._t7_sub_bar, self._t7_sub_items, mode, max_cols=4, row_h_dp=30, spacing_dp=2, pad_y_dp=4)

        # 11. Safe Active Screen / Sub-Tab / Chart Fallbacks when switching down
        if self.sm.current not in meta["tabs"]:
            self._switch_tab("burden")
        if hasattr(self, "_tab5_active") and self._tab5_active not in meta["tab5_subs"]:
            self._select_tab5_subtab("charts", render_now=False)
        if self.current_chart not in self._allowed_charts:
            self.current_chart = self._allowed_charts[0]
            if self.lbl_chart_title is not None:
                self.lbl_chart_title.text = eng.CHART_NAMES[self.current_chart]
            self._style_chart_buttons(self.current_chart)
            self._chart_dirty = True
        if hasattr(self, "_uc_active_sub") and self._uc_active_sub not in meta["units_subs"]:
            self._select_units_subtab("conv", render_now=False)

        if close_menu:
            self._toggle_top_menu(force_state=False)

        if not self._updating:
            if self.sm.current == "charts" and self._tab5_active == "charts":
                self._render_current_chart()
            if announce:
                self._set_status(f"Mode: {meta['label']} ({meta['pct']} features) — {meta['tagline']}", "#86EFAC", 3.5)

    def _set_kpi(self, key, value_str, state="neutral"):
        if key not in self.kpi_boxes:
            return
        bg, fg, acc = {
            "ok":   (eng.C_OK_BG,   eng.C_OK_FG,   "#16A34A"),
            "warn": (eng.C_WARN_BG, eng.C_WARN_FG, "#D97706"),
            "err":  (eng.C_ERR_BG,  eng.C_ERR_FG,  "#DC2626"),
        }.get(state, (eng.C_CARD, eng.C_NAVY, "#3B82F6"))
        self.kpi_boxes[key].set_kpi(value_str, bg, fg, acc)

    def _set_status(self, text, color_hex="#CBD5E1", auto_clear_s=0.0):
        if self._status_ev is not None:
            self._status_ev.cancel()
            self._status_ev = None
        self.status_lbl.text = str(text)
        self.status_lbl.color = rgba(color_hex)
        if auto_clear_s > 0.0:
            self._status_ev = Clock.schedule_once(
                lambda _dt: self._set_status(
                    f"Unified save: {os.path.basename(self.config_path)}", "#CBD5E1", 0.0
                ),
                auto_clear_s,
            )

    def _jump_to_advisor(self):
        if not self._tier_allows("pro"):
            return
        self._switch_tab("charts")
        if hasattr(self, "_select_tab5_subtab"):
            self._select_tab5_subtab("advisor")

    # ------------------------------------------------------------------
    # Shared Form Layout Helpers
    # ------------------------------------------------------------------
    def _make_kv_grid(self, pairs, cols=4, halign="right", numeric=True):
        """Build a compact 2-pair-per-row (label, input) grid for portrait phones."""
        g = GridLayout(cols=cols, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g.bind(minimum_height=g.setter("height"))
        inputs = {}
        for lbl, var_obj, key in pairs:
            lb = WrapLabel(text=lbl, fg_hex=eng.C_TEXT, font_sp=11, bold=True, pad_x=2, pad_y=2, min_h=30)
            ti = StyledInput(halign=halign, height_dp=30, font_sp=11.5, numeric=numeric)
            var_obj.bind_input(ti)
            g.add_widget(lb)
            g.add_widget(ti)
            inputs[key] = ti
        return g, inputs

    # ------------------------------------------------------------------
    # Unified Reactive Variable Initialization & State Collection
    # ------------------------------------------------------------------
    def _make_var(self, initial, is_bool=False, trigger_recalc=True):
        cb = (lambda _v: self._schedule_recalc()) if trigger_recalc else None
        return ReactiveVar(initial, is_bool=is_bool, on_change=cb)

    def _init_all_vars(self):
        for k, v in self.data["meta"].items():
            self.meta_vars[k] = self._make_var(v, is_bool=(k == "simple_hints"))
        for k, v in self.data["hm_targets"].items():
            self.hm_vars[k] = self._make_var(v)
        for k, v in self.data["metallic_mix"].items():
            self.mmix_vars[k] = self._make_var(v)
        for k, v in self.data["flux_advisor"].items():
            self.flux_adv_vars[k] = self._make_var(v)
        for k, v in self.data["blast"].items():
            self.blast_vars[k] = self._make_var(v)
        for k, v in self.data["abp"].items():
            self.abp_vars[k] = self._make_var(v)
        for k, v in self.data["assays"].items():
            self.assay_vars[k] = self._make_var(v)
        for k, v in self.data["blt"].items():
            self.blt_vars[k] = self._make_var(v, is_bool=(k == "sync_with_burden"))
        for k, v in self.data["params"].items():
            self.param_vars[k] = self._make_var(v, is_bool=(k == "cas_adj"))
        for k, dv in (("blt_round_flat_pct", 4.4), ("blt_round_cycle_pct", 3.1)):
            if k not in self.param_vars:
                self.param_vars[k] = self._make_var(dv)
        for k, v in self.data.get("solvers", eng.DEFAULT_DATA["solvers"]).items():
            self.solver_vars[k] = self._make_var(v, trigger_recalc=False)

        mat_fields = (
            "sub_pct", "wet_kg", "moist", "ash", "fc", "fe", "cao", "mgo",
            "sio2", "al2o3", "mn", "p", "s", "alk", "d1", "in_burden",
        )
        for item in self.data["materials"]:
            mid = item["id"]
            nv = ReactiveVar(item["name"], on_change=lambda _v, m_id=mid: self._sync_material_name(m_id))
            self.mat_name_vars[mid] = nv
            self.mat_name_lbls[mid] = []
            self.mat_vars[mid] = {f: self._make_var(item[f]) for f in mat_fields}

    def _sync_material_name(self, mid):
        new_name = self.mat_name_vars[mid].get().strip() or mid
        for lbl in self.mat_name_lbls.get(mid, []):
            try:
                lbl.text = new_name
            except Exception:
                pass
        if not self._updating:
            self._schedule_recalc()

    def _collect_state(self):
        """Assemble the complete Single-Source-of-Truth config dict from all ReactiveVars."""
        cfg = copy.deepcopy(eng.DEFAULT_DATA)
        cfg["meta"]["plant_name"] = self.meta_vars["plant_name"].get().strip() or eng.DEFAULT_DATA["meta"]["plant_name"]
        cfg["meta"]["ui_mode"] = self.ui_mode if self.ui_mode in eng.UI_MODES else "basic"
        cfg["meta"]["simple_hints"] = bool(self.simple_hints)
        cfg["meta"]["coke_mode"] = self.meta_vars["coke_mode"].get()
        for k in ("total_metallic_kg", "charge_rate_hr", "pci_rate_kg_thm", "total_met_coke_kg"):
            cfg["meta"][k] = eng.safe_float(self.meta_vars[k].get(), eng.DEFAULT_DATA["meta"][k])

        for k in cfg["hm_targets"]:
            cfg["hm_targets"][k] = eng.safe_float(self.hm_vars[k].get(), eng.DEFAULT_DATA["hm_targets"][k])
        for k in cfg["metallic_mix"]:
            cfg["metallic_mix"][k] = eng.safe_float(self.mmix_vars[k].get(), 0.0)
        for k in cfg["flux_advisor"]:
            cfg["flux_advisor"][k] = eng.safe_float(self.flux_adv_vars[k].get(), eng.DEFAULT_DATA["flux_advisor"][k])
        for k in cfg["blast"]:
            cfg["blast"][k] = eng.safe_float(self.blast_vars[k].get(), eng.DEFAULT_DATA["blast"][k])
        for k in cfg["abp"]:
            cfg["abp"][k] = self.abp_vars[k].get().strip()
        for k in cfg["assays"]:
            cfg["assays"][k] = eng.safe_float(self.assay_vars[k].get(), eng.DEFAULT_DATA["assays"][k])

        for k in cfg["blt"]:
            if k == "sync_with_burden":
                cfg["blt"][k] = bool(self.blt_vars[k].get())
            elif k in ("coke_chart", "fer_chart", "bunker_order", "hopper_layers"):
                cfg["blt"][k] = self.blt_vars[k].get().strip()
            else:
                cfg["blt"][k] = eng.safe_float(self.blt_vars[k].get(), eng.DEFAULT_DATA["blt"][k])

        for k in cfg["params"]:
            if k == "cas_adj":
                cfg["params"][k] = bool(self.param_vars[k].get())
            else:
                cfg["params"][k] = eng.safe_float(self.param_vars[k].get(), eng.DEFAULT_DATA["params"][k])

        solver_str_keys = ("blt_tune_mode", "blt_sl_list", "tlock_mode", "stop_mode", "tuy_ring_spec", "avg_mode", "avg_log_text")
        for k in cfg["solvers"]:
            if k not in self.solver_vars:
                continue
            if k in solver_str_keys:
                cfg["solvers"][k] = self.solver_vars[k].get()
            elif k == "stop_step_charges":
                cfg["solvers"][k] = int(round(eng.safe_float(self.solver_vars[k].get(), eng.DEFAULT_DATA["solvers"][k])))
            else:
                cfg["solvers"][k] = eng.safe_float(self.solver_vars[k].get(), eng.DEFAULT_DATA["solvers"][k])

        for item in cfg["materials"]:
            mid = item["id"]
            item["name"] = self.mat_name_vars[mid].get().strip() or item["name"]
            for fk, v_obj in self.mat_vars[mid].items():
                if fk == "in_burden":
                    item[fk] = 1 if eng.safe_float(v_obj.get(), 1.0) >= 0.5 else 0
                else:
                    item[fk] = eng.safe_float(v_obj.get(), 0.0)

        return cfg

    def _push_data_to_vars(self, data):
        """Load any config dict back into all ReactiveVars cleanly."""
        self._updating = True
        try:
            for k, v in data["meta"].items():
                if k in self.meta_vars:
                    self.meta_vars[k].set(v, notify=False)
            for k, v in data["hm_targets"].items():
                if k in self.hm_vars:
                    self.hm_vars[k].set(v, notify=False)
            for k, v in data["metallic_mix"].items():
                if k in self.mmix_vars:
                    self.mmix_vars[k].set(v, notify=False)
            for k, v in data["flux_advisor"].items():
                if k in self.flux_adv_vars:
                    self.flux_adv_vars[k].set(v, notify=False)
            for k, v in data["blast"].items():
                if k in self.blast_vars:
                    self.blast_vars[k].set(v, notify=False)
            for k, v in data["abp"].items():
                if k in self.abp_vars:
                    self.abp_vars[k].set(v, notify=False)
            for k, v in data["assays"].items():
                if k in self.assay_vars:
                    self.assay_vars[k].set(v, notify=False)
            for k, v in data["blt"].items():
                if k in self.blt_vars:
                    self.blt_vars[k].set(v, notify=False)
            for k, v in data["params"].items():
                if k in self.param_vars:
                    self.param_vars[k].set(v, notify=False)
            for k, v in data.get("solvers", {}).items():
                if k in self.solver_vars:
                    self.solver_vars[k].set(v, notify=False)
            for item in data["materials"]:
                mid = item["id"]
                if mid in self.mat_name_vars:
                    self.mat_name_vars[mid].set(item["name"], notify=False)
                    self._sync_material_name(mid)
                if mid in self.mat_vars:
                    for fk, v_obj in self.mat_vars[mid].items():
                        if fk in item:
                            v_obj.set(item[fk], notify=False)
        finally:
            self._updating = False

        if hasattr(self, "_refresh_coke_mode_ui"):
            self._refresh_coke_mode_ui()
        if hasattr(self, "_on_bunker_mode_change"):
            self._on_bunker_mode_change(trigger_recalc=False)
        loaded_hints = bool(data.get("meta", {}).get("simple_hints", True))
        if hasattr(self, "_apply_simple_hints"):
            self._apply_simple_hints(loaded_hints, announce=False)
        loaded_mode = data.get("meta", {}).get("ui_mode", self.ui_mode)
        if loaded_mode in eng.UI_MODES and hasattr(self, "_apply_ui_mode"):
            self._apply_ui_mode(loaded_mode, announce=False, close_menu=True)

    # ------------------------------------------------------------------
    # Live Debounced Engine Recalculation & Persistence Actions
    # ------------------------------------------------------------------
    def _schedule_recalc(self, delay_s=0.14):
        if self._updating:
            return
        if self._recalc_ev is not None:
            self._recalc_ev.cancel()
        self._recalc_ev = Clock.schedule_once(self._run_debounced_recalc, delay_s)

    def _run_debounced_recalc(self, _dt):
        self._recalc_ev = None
        if not self._updating:
            self.recalculate_all()

    def _startup_compute(self, _dt):
        self.recalculate_all()
        if hasattr(self, "run_blt_simulation"):
            self.run_blt_simulation(switch_to_charts=False, silent=True)

    def _update_top_kpis(self, cfg, r, bf52_res, health):
        p = cfg["params"]
        v = bf52_res.get("vals", {})
        b2_ok = p["b2_min"] <= r["b2"] <= p["b2_max"]
        raft = v.get("r01")
        raft_st = "neutral"
        if raft is not None and math.isfinite(raft):
            raft_st = "ok" if (p["raft_min_c"] <= raft <= p["raft_max_c"]) else "err"
        dci = v.get("r31")
        dci_st = "neutral"
        if dci is not None and math.isfinite(dci):
            dci_st = "ok" if dci >= 30.0 else ("warn" if dci >= 10.0 else "err")

        self._set_kpi("hm_day", f"{r['hm_day']:,.0f}", "neutral")
        self._set_kpi("b2", f"{r['b2']:.3f}", "ok" if b2_ok else "err")
        self._set_kpi("fuel_rate", f"{r['fuel_rate']:.1f}", "neutral")
        self._set_kpi("raft", eng.fmt_num(raft, 0), raft_st)
        self._set_kpi("dci", eng.fmt_num(dci, 1), dci_st)
        self._set_kpi("health", f"{health['score']}", health["color_state"])

        h_bg = {"ok": eng.C_GREEN, "warn": eng.C_AMBER, "err": eng.C_RED}.get(health["color_state"], eng.C_SLATE)
        self.hdr_health_btn.set_style(bg_hex=h_bg, text=f"H: {health['score']}")

    def recalculate_all(self):
        cfg = self._collect_state()
        burden_res = eng.compute_burden(cfg)
        bf52_res = eng.compute_bf52(cfg, burden_res)
        health = eng.compute_furnace_health(cfg, burden_res, bf52_res, blt_data=self._blt_data)

        self._last_cfg = cfg
        self._last_burden = burden_res
        self._last_bf52 = bf52_res
        self._last_health = health

        self._update_top_kpis(cfg, burden_res, bf52_res, health)
        if hasattr(self, "_update_tab1_ui"):
            self._update_tab1_ui(cfg, burden_res, bf52_res, self._blt_data)
        if hasattr(self, "_update_tab2_ui"):
            self._update_tab2_ui(cfg, burden_res)
        if hasattr(self, "_update_tab3_ui"):
            self._update_tab3_ui(cfg, burden_res, bf52_res)
        if hasattr(self, "_update_tab4_ui"):
            self._update_tab4_ui(cfg, burden_res, bf52_res, self._blt_data)
        if hasattr(self, "_update_tab5_ui"):
            self._update_tab5_ui(cfg, burden_res, bf52_res, health, self._blt_data)
        if hasattr(self, "_update_tab6_ui"):
            self._update_tab6_ui(cfg)
        if hasattr(self, "_update_units_live_bridge") and self.sm.current == "units":
            self._update_units_live_bridge()

    def save_defaults(self):
        try:
            cfg = self._collect_state()
            path = eng.save_unified_data(cfg, self.config_path)
            self.config_path = path
            self._set_status(f"Saved ALL defaults -> {os.path.basename(path)}", "#86EFAC", 3.5)
            self.show_info(
                "Defaults Saved",
                f"Saved all 8 tabs (Burden, RM 3x, Ops 52, ABP, BLT, Solvers & Params) to:\n{path}\n\n"
                "They will auto-load next time you open the app.",
            )
        except Exception as exc:
            self.show_error("Save Error", str(exc))

    def reload_defaults(self):
        data, loaded, path = eng.load_unified_data(self.config_path)
        self.config_path = path
        self._push_data_to_vars(data)
        self.recalculate_all()
        if hasattr(self, "run_blt_simulation"):
            self.run_blt_simulation(switch_to_charts=False, silent=True)
        msg = "Reloaded saved defaults" if loaded else "No saved file found; loaded factory defaults"
        self._set_status(msg, "#86EFAC" if loaded else "#FDE68A", 3.0)

    def reset_factory_defaults(self):
        def _do_reset():
            self._push_data_to_vars(copy.deepcopy(eng.DEFAULT_DATA))
            self.recalculate_all()
            if hasattr(self, "run_blt_simulation"):
                self.run_blt_simulation(switch_to_charts=False, silent=True)
            self._set_status("Reset all values to factory defaults", "#FDE68A", 3.5)

        self.show_confirm(
            "Reset Factory Defaults",
            "Reset ALL inputs across Burden, RM 3x, Ops 52, BLT & Params back to factory defaults?\n"
            "(Does not overwrite your saved file until you press SAVE DEF.)",
            _do_reset,
        )

# --- Continued in Main 2/7 (indented methods inside BFMasterKivyApp) ---

    # ==========================================================================
    # MAIN 2/7: TAB 1 UI - BURDEN, 3x BLENDS, PCI (kg/hr), FLUX & LIVE RESULTS
    # ==========================================================================
    def _build_tab1(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        # Fixed Quick-Jump Ribbon
        jbar = BgGrid(
            cols=3,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(68),
            padding=(dp(4), dp(3)),
            spacing=dp(4),
        )
        wrap.add_widget(jbar)

        self._t1_jbar = jbar
        self.tab1_scroll, parent = make_scroll_container()
        self._t1_parent = parent
        wrap.add_widget(self.tab1_scroll)

        # 0. Live Smart Furnace Coach Card (Shows plain-English next step + 1-tap fix!)
        c_coach = Card(
            "FURNACE COACH — WHAT TO DO NEXT",
            header_bg="#0F766E",
            help_cb=self._show_quick_start_tour,
        )
        self._t1_coach_card = c_coach
        self._coach_badge = BadgeLabel("READY", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=92)
        c_coach.header.add_widget(self._coach_badge)
        parent.add_widget(c_coach)

        # 4-Step Progress Strip
        st_row = GridLayout(cols=4, size_hint_y=None, height=dp(26), spacing=dp(4))
        self._coach_step_lbls = []
        for s_txt in ("1.Mix", "2.Grades", "3.Slag", "4.Blast"):
            sl = WrapLabel(
                s_txt, fg_hex=eng.C_OK_FG, bg_hex=eng.C_OK_BG,
                font_sp=9.5, bold=True, halign="center", pad_x=2, pad_y=2, min_h=24, radius_dp=10,
            )
            st_row.add_widget(sl)
            self._coach_step_lbls.append(sl)
        c_coach.body.add_widget(st_row)

        self._coach_headline = WrapLabel(
            "Checking your furnace numbers...",
            fg_hex=eng.C_NAVY, font_sp=11.5, bold=True, pad_x=2, pad_y=2, min_h=22,
        )
        c_coach.body.add_widget(self._coach_headline)

        self._coach_detail = WrapLabel(
            "Yellow boxes are editable. Tap any top KPI box to learn what it means.",
            fg_hex=eng.C_MUTED, font_sp=10.3, pad_x=2, pad_y=1, min_h=22,
        )
        c_coach.body.add_widget(self._coach_detail)

        self._coach_action_btn = FlatButton(
            "EXPORT 1-PAGE BURDEN PDF",
            bg_hex=eng.C_GREEN,
            font_sp=11.0,
            height_dp=38,
            on_press_cb=self._run_coach_action,
        )
        c_coach.body.add_widget(self._coach_action_btn)

        # 1. Charge Setup, PCI (kg/tHM) & Hot Metal Targets
        c_setup = Card(
            "STEP 1: CHARGE SETUP, PCI & HM TARGETS",
            help_cb=lambda: self._show_card_help("t1_setup"),
            hint_text="Type how much metal & coal goes into one batch. Yellow = edit, White = auto!",
        )
        self._hint_cards.append(c_setup)
        self.jump_targets["setup"] = c_setup
        parent.add_widget(c_setup)

        setup_pairs = [
            ("Metallic (kg)", self.meta_vars["total_metallic_kg"], "total_metallic_kg"),
            ("Rate (ch/hr)",  self.meta_vars["charge_rate_hr"],    "charge_rate_hr"),
            ("PCI (kg/tHM)",  self.meta_vars["pci_rate_kg_thm"],   "pci_rate_kg_thm"),
            ("Target Si%",    self.hm_vars["si_pct"],              "si_pct"),
            ("Target [S]%",   self.hm_vars["s_pct"],               "s_pct"),
            ("Target C%",     self.hm_vars["c_pct"],               "c_pct"),
            ("HM Temp (C)",   self.hm_vars["temp_c"],              "temp_c"),
        ]
        g_setup, _ = self._make_kv_grid(setup_pairs, cols=4, halign="right")
        c_setup.body.add_widget(g_setup)

        pci_bar = BgBox(
            orientation="horizontal",
            bg_hex=eng.C_ACCENT,
            size_hint_y=None,
            height=dp(30),
            padding=(dp(6), dp(2)),
        )
        pci_bar.add_widget(
            WrapLabel(
                text="PCI (W kg/h | /ch):",
                fg_hex=eng.C_NAVY,
                font_sp=11,
                bold=True,
                pad_x=2,
                pad_y=2,
                min_h=24,
            )
        )
        self.pci_ch_badge = WrapLabel(
            text="--",
            fg_hex=eng.C_NAVY,
            font_sp=11.5,
            bold=True,
            halign="right",
            pad_x=2,
            pad_y=2,
            min_h=24,
        )
        pci_bar.add_widget(self.pci_ch_badge)
        c_setup.body.add_widget(pci_bar)

        # 2. Metallic Burden Mix (%)
        c_mix = Card(
            "STEP 2: METAL MIX % (MUST EQUAL 100%)",
            help_cb=lambda: self._show_card_help("t1_mix"),
            hint_text="Split your metallic charge across Sinter, Ore & Pellet so the badge stays Green (100%).",
        )
        self._hint_cards.append(c_mix)
        self.mix_badge = BadgeLabel("100.0%", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=68)
        c_mix.header.add_widget(self.mix_badge)
        parent.add_widget(c_mix)

        mix_hdr = GridLayout(cols=3, size_hint_y=None, height=dp(24), spacing=dp(4))
        mix_hdr.add_widget(WrapLabel("Category", fg_hex=eng.C_MUTED, font_sp=10.5, bold=True, min_h=22))
        mix_hdr.add_widget(WrapLabel("Mix %", fg_hex=eng.C_MUTED, font_sp=10.5, bold=True, halign="center", min_h=22))
        mix_hdr.add_widget(WrapLabel("Wet (kg)", fg_hex=eng.C_MUTED, font_sp=10.5, bold=True, halign="right", min_h=22))
        c_mix.body.add_widget(mix_hdr)

        for cat in ("Sinter", "Iron Ore", "Pellet", "Manganese", "DRI"):
            row = GridLayout(cols=3, size_hint_y=None, height=dp(32), spacing=dp(4))
            row.add_widget(WrapLabel(cat, fg_hex=eng.C_TEXT, font_sp=11.5, bold=True, min_h=30))
            ti = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
            self.mmix_vars[cat].bind_input(ti)
            row.add_widget(ti)
            wl = WrapLabel("0.0 kg", fg_hex=eng.C_NAVY, font_sp=11, halign="right", min_h=30)
            row.add_widget(wl)
            self.cat_wet_lbls[cat] = wl
            c_mix.body.add_widget(row)

        c_mix.body.add_widget(
            FlatButton(
                "NORMALIZE MIX -> 100%",
                bg_hex=eng.C_SLATE,
                height_dp=32,
                on_press_cb=self.normalize_metallic_mix,
            )
        )

        # 3. 3-Type Sub-Blends (Sinter / Iron Ore / Pellet)
        c_blends = Card(
            "STEP 3: PICK STOCKPILE GRADES (3 TYPES)",
            help_cb=lambda: self._show_card_help("t1_blends"),
            hint_text="Using only 1 stockpile? Leave Grade-1 at 100% and others at 0%.",
        )
        self._hint_cards.append(c_blends)
        self.jump_targets["blends"] = c_blends
        parent.add_widget(c_blends)

        for cat in ("Sinter", "Iron Ore", "Pellet"):
            sh = BgBox(
                orientation="horizontal",
                bg_hex=eng.C_ACCENT,
                size_hint_y=None,
                height=dp(26),
                padding=(dp(6), dp(2)),
            )
            sh.add_widget(
                WrapLabel(
                    f"{cat.upper()} (% of {cat})",
                    fg_hex=eng.C_NAVY,
                    font_sp=10.5,
                    bold=True,
                    pad_x=2,
                    pad_y=1,
                    min_h=22,
                )
            )
            badge = BadgeLabel("100.0%", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=64)
            sh.add_widget(badge)
            self.sub_badges[cat] = badge
            c_blends.body.add_widget(sh)

            for item in [m for m in self.data["materials"] if m["cat"] == cat]:
                mid = item["id"]
                row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(4))
                nl = WrapLabel(item["name"], fg_hex=eng.C_TEXT, font_sp=11, size_hint_x=0.44, min_h=30)
                self.mat_name_lbls[mid].append(nl)
                row.add_widget(nl)

                ti = StyledInput(halign="right", height_dp=30, font_sp=11.5, size_hint_x=0.26, numeric=True)
                self.mat_vars[mid]["sub_pct"].bind_input(ti)
                row.add_widget(ti)

                il = WrapLabel("0.0 kg", fg_hex=eng.C_NAVY, font_sp=10.5, halign="right", size_hint_x=0.30, min_h=30)
                self.mat_info_lbls[mid] = il
                row.add_widget(il)
                c_blends.body.add_widget(row)

            bl_line = WrapLabel(
                "Blend: --",
                fg_hex=eng.C_SLATE,
                bg_hex=eng.C_ZEBRA,
                font_sp=10,
                pad_x=5,
                pad_y=3,
                min_h=22,
            )
            self.blend_lbls[cat] = bl_line
            c_blends.body.add_widget(bl_line)

        c_blends.body.add_widget(
            FlatButton(
                "NORMALIZE ALL 3x SUB-BLENDS -> 100%",
                bg_hex=eng.C_SLATE,
                height_dp=32,
                on_press_cb=self.normalize_sub_blends,
            )
        )

        # 4. Met Coke (3x), Fluxes, Nut Coke & Auto-Linked PCI
        c_ck = Card(
            "STEP 4: COKE & FLUX WEIGHTS (kg/ch)",
            help_cb=lambda: self._show_card_help("t1_coke"),
            hint_text="Enter coke & flux kg per batch. Not sure about flux? Use Auto Flux Helper below!",
        )
        self._hint_cards.append(c_ck)
        self.jump_targets["coke_flux"] = c_ck
        self.sub_badges["Met Coke"] = BadgeLabel("5,950 kg", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=92)
        c_ck.header.add_widget(self.sub_badges["Met Coke"])
        parent.add_widget(c_ck)

        cm_row = BgBox(
            orientation="horizontal",
            bg_hex=eng.C_ACCENT,
            size_hint_y=None,
            height=dp(38),
            padding=(dp(4), dp(3)),
            spacing=dp(4),
        )
        cm_row.add_widget(WrapLabel("Mode:", fg_hex=eng.C_NAVY, font_sp=11, bold=True, size_hint_x=0.20, min_h=30))
        spn_cm = StyledSpinner(
            text=self.meta_vars["coke_mode"].get(),
            values=("By kg", "By %"),
            height_dp=30,
            font_sp=11,
            size_hint_x=0.30,
        )
        self.meta_vars["coke_mode"].bind_spinner(spn_cm)
        spn_cm.bind(text=lambda _i, _t: self._refresh_coke_mode_ui())
        cm_row.add_widget(spn_cm)

        cm_row.add_widget(
            WrapLabel("Tot kg:", fg_hex=eng.C_NAVY, font_sp=11, bold=True, halign="right", size_hint_x=0.22, min_h=30)
        )
        self.tot_coke_entry = StyledInput(halign="right", height_dp=30, font_sp=11.5, size_hint_x=0.28, numeric=True)
        self.meta_vars["total_met_coke_kg"].bind_input(self.tot_coke_entry)
        cm_row.add_widget(self.tot_coke_entry)
        c_ck.body.add_widget(cm_row)

        # Each Met Coke row uses a dedicated swappable slot so wet_kg & sub_pct never cross-bind
        for item in [m for m in self.data["materials"] if m["cat"] == "Met Coke"]:
            mid = item["id"]
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(4))
            nl = WrapLabel(item["name"], fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.38, min_h=30)
            self.mat_name_lbls[mid].append(nl)
            row.add_widget(nl)

            slot = BoxLayout(size_hint_x=0.26, size_hint_y=None, height=dp(30))
            ti_kg = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
            ti_pct = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
            self.mat_vars[mid]["wet_kg"].bind_input(ti_kg)
            self.mat_vars[mid]["sub_pct"].bind_input(ti_pct)
            self.coke_entry_widgets[mid] = (slot, ti_kg, ti_pct)
            row.add_widget(slot)

            il = WrapLabel("0.0", fg_hex=eng.C_NAVY, font_sp=10, halign="right", size_hint_x=0.36, min_h=30)
            self.mat_info_lbls[mid] = il
            row.add_widget(il)
            c_ck.body.add_widget(row)

        bl_ck = WrapLabel(
            "Blend Coke: --",
            fg_hex=eng.C_SLATE,
            bg_hex=eng.C_ZEBRA,
            font_sp=10,
            pad_x=5,
            pad_y=3,
            min_h=22,
        )
        self.blend_lbls["Met Coke"] = bl_ck
        c_ck.body.add_widget(bl_ck)

        for mid in ("limestone", "dolomite", "quartzite", "nut_coke"):
            item = next(m for m in self.data["materials"] if m["id"] == mid)
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(4))
            nl = WrapLabel(item["name"], fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.38, min_h=30)
            self.mat_name_lbls[mid].append(nl)
            row.add_widget(nl)

            ti = StyledInput(halign="right", height_dp=30, font_sp=11.5, size_hint_x=0.26, numeric=True)
            self.mat_vars[mid]["wet_kg"].bind_input(ti)
            row.add_widget(ti)

            il = WrapLabel("0.0 dry", fg_hex=eng.C_NAVY, font_sp=10.5, halign="right", size_hint_x=0.36, min_h=30)
            self.mat_info_lbls[mid] = il
            row.add_widget(il)
            c_ck.body.add_widget(row)

        pci_row = BgBox(
            orientation="horizontal",
            bg_hex=eng.C_ACCENT,
            size_hint_y=None,
            height=dp(30),
            padding=(dp(6), dp(2)),
        )
        pci_row.add_widget(
            WrapLabel("PCI (from kg/tHM)", fg_hex=eng.C_NAVY, font_sp=11, bold=True, size_hint_x=0.45, min_h=24)
        )
        self.pci_auto_lbl = WrapLabel(
            "--", fg_hex=eng.C_NAVY, font_sp=11, bold=True, halign="right", size_hint_x=0.55, min_h=24
        )
        pci_row.add_widget(self.pci_auto_lbl)
        c_ck.body.add_widget(pci_row)

        self._refresh_coke_mode_ui()

        # 5. Live Result Cards
        c_hm = self._build_result_card(parent, "LIVE RESULT: HOT METAL", [
            ("HM / Charge (kg | t)", "hm_kg_t"),
            ("Net Metallic Yield",   "net_yield"),
            ("HM Fe / Mn / P (%)",   "hm_comp"),
            ("Si / Mn / P / S (kg)", "hm_kgs"),
        ])
        self.jump_targets["results"] = c_hm
        c_slag = self._build_result_card(parent, "LIVE RESULT: SLAG & BASICITY", [
            ("Slag / Chrg | Vol",     "slag_wt_vol"),
            ("CaO / MgO (%)",         "slag_cm"),
            ("SiO2 / Al2O3 (%)",      "slag_sa"),
            ("MnO / S in Slag (%)",   "slag_ms"),
            ("Basicity B2 / B3 / B4", "slag_b234"),
            ("Al2O3/SiO2 | MgO/Al",   "slag_ratios"),
            ("Partition Ratio Ls",    "slag_ls"),
        ])
        c_fuel = self._build_result_card(parent, "LIVE RESULT: FUEL, CARBON & LOADS", [
            ("Met / Nut Coke (Dry)", "cokes_dry"),
            ("Total Coke / PCI Dry", "totcoke_pci"),
            ("Fuel / Carbon Rate",   "fuel_carb"),
            ("Total C / Chrg (kg)",  "tot_c"),
            ("Ore/Coke | Fe/C",      "ratios"),
            ("Coke Moist | Flux",    "cmoist_flux"),
            ("Alkali / S / Moist",   "loads"),
            ("Total Wet Cons.",      "wet_cons"),
        ])
        c_pci = self._build_result_card(parent, "LIVE RESULT: PCI INJECTION (ALL CALCULATIONS)", [
            ("Wet Inj (kg/hr | t/hr)",  "pci_wet_hr"),
            ("Dry Inj (kg/hr | t/hr)",  "pci_dry_hr"),
            ("Wet / Dry (kg/charge)",   "pci_kg_ch"),
            ("Wet / Dry (kg/tHM)",      "pci_kg_thm"),
            ("Daily Wet / Dry (t/d)",   "pci_daily"),
            ("Moist (kg/hr | kg/ch)",   "pci_moist"),
            ("Carbon (kg/hr | kg/ch)",  "pci_c"),
            ("Ash (kg/hr | kg/ch)",     "pci_ash"),
            ("Sulphur (kg/hr | kg/ch)", "pci_s"),
            ("Alkali (kg/hr | kg/ch)",  "pci_alk"),
            ("Slag Ox (Si/Al/Ca/Mg)",   "pci_oxides"),
            ("Share: Fuel / C / S (%)", "pci_shares"),
            ("Per Tuyere (kg/h | /m)",  "pci_tuy"),
        ])
        self.jump_targets["pci"] = c_pci
        c_geom = self._build_result_card(parent, "LIVE RESULT: GEOMETRY & OUTPUT", [
            ("Vol (M / C / Tot)",     "vols"),
            ("Throat (M/C/T mm)",     "thr_layers"),
            ("Belly (M/C/T mm)",      "bel_layers"),
            ("Tuyere Chrg | Time",    "tuy_res"),
            ("Daily HM / Slag (t/d)", "daily_out"),
        ])

        # 6. Flux Auto-Advisor (Exact 2x2 B2 & MgO Solver)
        c_fa = Card(
            "AUTO FLUX HELPER (MAGIC SLAG BALANCE)",
            header_bg=eng.C_BLUE,
            help_cb=lambda: self._show_card_help("t1_flux"),
            hint_text="Pick your target Slag B2 & MgO%, then tap AUTO-FIX FLUX to balance slag automatically!",
        )
        self._hint_cards.append(c_fa)
        self.jump_targets["flux_adv"] = c_fa
        parent.add_widget(c_fa)

        g_fa, _ = self._make_kv_grid([
            ("Target B2:",   self.flux_adv_vars["target_b2"],  "target_b2"),
            ("Target MgO%:", self.flux_adv_vars["target_mgo"], "target_mgo"),
        ], cols=4, halign="right")
        c_fa.body.add_widget(g_fa)

        self.flux_adv_lbl = WrapLabel(
            "--", fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=11, bold=True, pad_x=6, pad_y=5, min_h=38,
        )
        c_fa.body.add_widget(self.flux_adv_lbl)

        fa_btns = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36), spacing=dp(4))
        fa_btns.add_widget(
            FlatButton(
                "APPLY FLUX VALUES",
                bg_hex=eng.C_BLUE,
                height_dp=36,
                size_hint_x=0.62,
                on_press_cb=self.apply_flux_recommendation,
            )
        )
        fa_btns.add_widget(
            FlatButton(
                "MID QC TARGET",
                bg_hex=eng.C_SLATE,
                height_dp=36,
                size_hint_x=0.38,
                on_press_cb=self.set_flux_targets_mid_qc,
            )
        )
        c_fa.body.add_widget(fa_btns)

        # 7. Read-Only Cross-Engine Status Bridge
        c_lnk = self._build_result_card(parent, "LINKED BLAST, HEARTH & BLT STATUS (READ-ONLY)", [
            ("RAFT | Tuyere Vel",    "lnk_raft_vel"),
            ("Eta CO | Perm-K",      "lnk_eta_perm"),
            ("Deadman DCI | SPWR",   "lnk_dci_spwr"),
            ("BLT O/C (C / M / W)",  "lnk_blt_oc"),
            ("BLT Drift | ASC Trim", "lnk_blt_drift"),
        ])
        lnk_btns = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        lnk_btns.add_widget(
            FlatButton(
                "OPEN OPS 52 (BLAST/ABP)",
                bg_hex=eng.C_SLATE,
                height_dp=34,
                on_press_cb=lambda: self._switch_tab("ops52"),
            )
        )
        lnk_btns.add_widget(
            FlatButton(
                "OPEN BLT SIMULATOR",
                bg_hex=eng.C_PURPLE,
                height_dp=34,
                on_press_cb=lambda: self._switch_tab("blt"),
            )
        )
        c_lnk.body.add_widget(lnk_btns)

        self._t1_card_items = [
            (c_coach,  "coach"),
            (c_setup,  "basic"),
            (c_mix,    "basic"),
            (c_blends, "basic"),
            (c_ck,     "basic"),
            (c_hm,     "basic"),
            (c_slag,   "basic"),
            (c_fuel,   "basic"),
            (c_pci,    "pro"),
            (c_geom,   "basic"),
            (c_fa,     "basic"),
            (c_lnk,    "pro"),
        ]

        # Populate Tiered Quick-Jump Buttons
        jumps = [
            ("Charge",    "setup",     "basic"),
            ("Blends",    "blends",    "basic"),
            ("Coke/Flux", "coke_flux", "basic"),
            ("Results",   "results",   "basic"),
            ("PCI Calc",  "pci",       "pro"),
            ("Flux",      "flux_adv",  "basic"),
        ]
        self._t1_jbar_items = []
        for lbl, tkey, req_tier in jumps:
            jb = FlatButton(
                lbl,
                bg_hex=eng.C_JUMP_BTN,
                fg_hex="#FFFFFF",
                font_sp=10.2,
                height_dp=29,
                on_press_cb=lambda k=tkey: scroll_to_widget(self.tab1_scroll, self.jump_targets.get(k)),
            )
            jbar.add_widget(jb)
            self._t1_jbar_items.append((jb, req_tier))

    def _rebuild_tab1_cards(self, mode=None):
        if not hasattr(self, "_t1_parent") or not hasattr(self, "_t1_card_items"):
            return
        m = mode or self.ui_mode
        self._t1_parent.clear_widgets()
        for w, req_tier in self._t1_card_items:
            if req_tier == "coach":
                if self.simple_hints:
                    self._t1_parent.add_widget(w)
            elif self._tier_allows(req_tier, m):
                self._t1_parent.add_widget(w)

    def _run_coach_action(self):
        aid = self._coach_action_id
        if aid == "norm_mix":
            self.normalize_metallic_mix()
        elif aid == "norm_sub":
            self.normalize_sub_blends()
        elif aid == "fix_flux":
            self.apply_flux_recommendation()
        elif aid == "goto_blast":
            self._switch_tab("ops52")
        elif aid == "goto_blt":
            self._switch_tab("blt")
        elif aid == "goto_advisor":
            self._jump_to_advisor()
        elif aid == "export_pdf":
            self.on_export_burden_pdf()

    def _build_result_card(self, parent, title, rows):
        card = Card(title, header_bg=eng.C_RES_HDR)
        parent.add_widget(card)
        for idx, (lbl, key) in enumerate(rows):
            bg = eng.C_CARD if idx % 2 == 0 else eng.C_ZEBRA
            row = BgBox(
                orientation="horizontal",
                bg_hex=bg,
                size_hint_y=None,
                height=dp(26),
                padding=(dp(4), dp(1)),
                spacing=dp(4),
            )
            row.add_widget(
                WrapLabel(lbl, fg_hex=eng.C_MUTED, font_sp=10.5, bold=True, size_hint_x=0.50, pad_x=2, pad_y=2, min_h=24)
            )
            vl = WrapLabel(
                "--", fg_hex=eng.C_NAVY, font_sp=11, bold=True, halign="right", size_hint_x=0.50, pad_x=2, pad_y=2, min_h=24
            )
            row.add_widget(vl)
            self.res_lbls[key] = vl
            card.body.add_widget(row)
        return card

    def _refresh_coke_mode_ui(self):
        mode = self.meta_vars["coke_mode"].get()
        if hasattr(self, "tot_coke_entry"):
            self.tot_coke_entry.set_enabled(mode == "By %")
        for _mid, (slot, ti_kg, ti_pct) in self.coke_entry_widgets.items():
            target = ti_pct if mode == "By %" else ti_kg
            if target.parent is not slot:
                slot.clear_widgets()
                slot.add_widget(target)
        if not self._updating:
            if hasattr(self, "_show_rm_editor") and self.active_rm_cat == "Met Coke":
                self._show_rm_editor("Met Coke")
            self._schedule_recalc(0.05)

    def normalize_metallic_mix(self):
        cats = ("Sinter", "Iron Ore", "Pellet", "Manganese", "DRI")
        vals = [max(0.0, eng.safe_float(self.mmix_vars[c].get())) for c in cats]
        total = sum(vals)
        if total <= 0.0:
            self._set_status("Cannot normalize: Metallic mix total is 0%", "#FCA5A5", 3.0)
            return
        scaled = [round(v / total * 100.0, 2) for v in vals]
        idx_max = max(range(len(scaled)), key=lambda i: scaled[i])
        scaled[idx_max] = round(scaled[idx_max] + (100.0 - sum(scaled)), 2)
        self._updating = True
        for cat, sv in zip(cats, scaled):
            self.mmix_vars[cat].set(f"{sv:.2f}", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status("Normalized metallic mix to 100.0%", "#86EFAC", 2.5)

    def normalize_sub_blends(self):
        cats = ("Sinter", "Iron Ore", "Pellet")
        if self.meta_vars["coke_mode"].get() == "By %":
            cats = ("Sinter", "Iron Ore", "Pellet", "Met Coke")
        self._updating = True
        changed = []
        for cat in cats:
            items = [m for m in self.data["materials"] if m["cat"] == cat]
            vals = [max(0.0, eng.safe_float(self.mat_vars[m["id"]]["sub_pct"].get())) for m in items]
            total = sum(vals)
            if total <= 0.0:
                continue
            scaled = [round(v / total * 100.0, 2) for v in vals]
            idx_max = max(range(len(scaled)), key=lambda i: scaled[i])
            scaled[idx_max] = round(scaled[idx_max] + (100.0 - sum(scaled)), 2)
            for m, sv in zip(items, scaled):
                self.mat_vars[m["id"]]["sub_pct"].set(f"{sv:.2f}", notify=False)
            changed.append(cat)
        self._updating = False
        self.recalculate_all()
        msg = f"Normalized: {', '.join(changed)}" if changed else "Sub-blends sum to 0%"
        self._set_status(msg, "#86EFAC" if changed else "#FCA5A5", 2.6)

    def set_flux_targets_mid_qc(self):
        b2_lo = eng.safe_float(self.param_vars["b2_min"].get(), 1.08)
        b2_hi = eng.safe_float(self.param_vars["b2_max"].get(), 1.20)
        mg_lo = eng.safe_float(self.param_vars["mgo_min"].get(), 6.50)
        mg_hi = eng.safe_float(self.param_vars["mgo_max"].get(), 9.50)
        self._updating = True
        self.flux_adv_vars["target_b2"].set(f"{(b2_lo + b2_hi) * 0.5:.3f}", notify=False)
        self.flux_adv_vars["target_mgo"].set(f"{(mg_lo + mg_hi) * 0.5:.2f}", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status("Flux targets set to QC window midpoint", "#86EFAC", 2.4)

    def apply_flux_recommendation(self):
        if not self._last_burden:
            return
        fr = self._last_burden["flux_rec"]
        self._updating = True
        self.mat_vars["limestone"]["wet_kg"].set(f"{round(fr['ls'], 1)}", notify=False)
        self.mat_vars["dolomite"]["wet_kg"].set(f"{round(fr['dol'], 1)}", notify=False)
        self.mat_vars["quartzite"]["wet_kg"].set(f"{round(fr['qtz'], 1)}", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status(
            f"Applied Flux -> LS:{fr['ls']:.0f} Dol:{fr['dol']:.0f} Qtz:{fr['qtz']:.0f} kg",
            "#86EFAC",
            3.2,
        )

    def _update_tab1_ui(self, cfg, r, bf52_res, blt_data=None):
        """Push live Smart Coach, Burden, PCI, Flux Advisor & read-only Ops52/BLT values to Tab 1."""
        p = cfg["params"]
        pc = r["pci"]

        # 0. Update Live Smart Furnace Coach Card
        if hasattr(self, "_coach_headline") and self._last_health is not None:
            coach = eng.build_smart_coach(cfg, r, bf52_res, self._last_health, blt_data=blt_data, ui_mode=self.ui_mode)
            self._coach_action_id = coach["action_id"]
            st = coach["status"]
            c_hdr, b_bg, b_fg, btn_bg = {
                "ok":   ("#0F766E", eng.C_OK_BG,   eng.C_OK_FG,   eng.C_GREEN),
                "warn": ("#B45309", eng.C_WARN_BG, eng.C_WARN_FG, eng.C_AMBER),
                "err":  ("#B91C1C", eng.C_ERR_BG,  eng.C_ERR_FG,  eng.C_RED),
            }.get(st, ("#0F766E", eng.C_OK_BG, eng.C_OK_FG, eng.C_BLUE))
            self._t1_coach_card.header.set_bg(c_hdr)
            self._coach_badge.set_badge(coach["badge"], b_bg, b_fg)
            self._coach_headline.text = coach["headline"]
            self._coach_detail.text = coach["detail"]
            self._coach_action_btn.set_style(bg_hex=btn_bg, text=coach["action_label"])
            for sl, (ok_flag, s_name) in zip(self._coach_step_lbls, coach["steps"]):
                sl.text = f"OK {s_name}" if ok_flag else f"! {s_name}"
                sl.set_colors(
                    fg_hex=eng.C_OK_FG if ok_flag else eng.C_ERR_FG,
                    bg_hex=eng.C_OK_BG if ok_flag else eng.C_ERR_BG,
                )

        self.pci_ch_badge.text = f"{pc['wet_kg_hr']:,.0f} kg/h | {pc['wet_kg_ch']:,.0f} kg/ch"
        self.pci_auto_lbl.text = f"{pc['wet_kg_ch']:,.1f}w | {pc['dry_kg_ch']:,.1f}d kg/ch"

        ok_mix = abs(r["mix_sum"] - 100.0) < 0.05
        self.mix_badge.set_badge(
            f"{r['mix_sum']:.1f}%",
            eng.C_OK_BG if ok_mix else eng.C_ERR_BG,
            eng.C_OK_FG if ok_mix else eng.C_ERR_FG,
        )
        tot_met = eng.safe_float(cfg["meta"]["total_metallic_kg"])
        for cat in ("Sinter", "Iron Ore", "Pellet", "Manganese", "DRI"):
            self.cat_wet_lbls[cat].text = f"{tot_met * eng.safe_float(cfg['metallic_mix'][cat]) / 100.0:,.1f} kg"

        for cat in ("Sinter", "Iron Ore", "Pellet"):
            ss = r["sub_sums"][cat]
            ok_s = abs(ss - 100.0) < 0.05
            self.sub_badges[cat].set_badge(
                f"{ss:.1f}%",
                eng.C_OK_BG if ok_s else eng.C_ERR_BG,
                eng.C_OK_FG if ok_s else eng.C_ERR_FG,
            )
            b = r["blends"][cat]
            if cat == "Sinter":
                txt = (
                    f"Blend: Fe {b['fe']:.2f}% | CaO {b['cao']:.2f}% | "
                    f"SiO2 {b['sio2']:.2f}% | B2 {b['b2']:.2f} | Al2O3 {b['al2o3']:.2f}%"
                )
            else:
                txt = f"Blend: Fe {b['fe']:.2f}% | SiO2 {b['sio2']:.2f}% | Al2O3 {b['al2o3']:.2f}% | M {b['moist']:.2f}%"
            self.blend_lbls[cat].text = txt

        if cfg["meta"]["coke_mode"] == "By %":
            cs = r["sub_sums"]["Met Coke"]
            ok_c = abs(cs - 100.0) < 0.05
            self.sub_badges["Met Coke"].set_badge(
                f"{r['grp_wet']['Met Coke']:,.0f} kg ({cs:.0f}%)",
                eng.C_OK_BG if ok_c else eng.C_ERR_BG,
                eng.C_OK_FG if ok_c else eng.C_ERR_FG,
            )
        else:
            self.sub_badges["Met Coke"].set_badge(
                f"{r['grp_wet']['Met Coke']:,.0f} kg", eng.C_OK_BG, eng.C_OK_FG
            )

        bc = r["blends"]["Met Coke"]
        self.blend_lbls["Met Coke"].text = (
            f"Blend: FC {bc['fc']:.2f}% | Ash {bc['ash']:.2f}% | Moist {bc['moist']:.2f}% | S {bc['s']:.2f}%"
        )

        for item in cfg["materials"]:
            mid = item["id"]
            if mid not in self.mat_info_lbls:
                continue
            pm = r["per_mat"][mid]
            if item["cat"] in ("Sinter", "Iron Ore", "Pellet"):
                self.mat_info_lbls[mid].text = f"{pm['wet']:,.1f} kg"
            elif item["cat"] == "Met Coke":
                if cfg["meta"]["coke_mode"] == "By %":
                    self.mat_info_lbls[mid].text = f"{pm['wet']:,.0f}w | {pm['dry']:,.0f}d"
                else:
                    self.mat_info_lbls[mid].text = f"{pm['dry']:,.0f}d ({pm.get('eff_coke_pct', 0.0):.1f}%)"
            else:
                self.mat_info_lbls[mid].text = f"{pm['dry']:,.1f} kg dry"

        # Hot Metal
        self.res_lbls["hm_kg_t"].text = f"{r['hm_kg']:,.1f} kg ({r['hm_ton']:.3f} t)"
        self.res_lbls["net_yield"].text = f"{r['net_yield']:.2f} %"
        self.res_lbls["hm_comp"].text = f"{r['fe_hm_pct']:.2f} / {r['mn_hm_pct']:.2f} / {r['p_hm_pct']:.3f}"
        self.res_lbls["hm_kgs"].text = f"{r['si_hm_kg']:.1f}/{r['mn_hm_kg']:.1f}/{r['p_hm_kg']:.1f}/{r['s_hm_kg']:.2f}"

        # Slag & Basicity with live QC colors
        b2_ok = p["b2_min"] <= r["b2"] <= p["b2_max"]
        mgo_ok = p["mgo_min"] <= r["mgo_pct"] <= p["mgo_max"]
        al_ok = r["al2o3_pct"] <= p["al2o3_max"]
        s_ok = r["s_slag_pct"] <= p["s_slag_max"]
        self.res_lbls["slag_wt_vol"].text = f"{r['slag_kg']:,.0f} kg | {r['slag_vol']:.1f} kg/t"
        self.res_lbls["slag_cm"].text = f"{r['cao_pct']:.2f}% / {r['mgo_pct']:.2f}%"
        self.res_lbls["slag_cm"].set_colors(fg_hex=eng.C_OK_FG if mgo_ok else eng.C_ERR_FG)
        self.res_lbls["slag_sa"].text = f"{r['sio2_pct']:.2f}% / {r['al2o3_pct']:.2f}%"
        self.res_lbls["slag_sa"].set_colors(fg_hex=eng.C_NAVY if al_ok else eng.C_ERR_FG)
        self.res_lbls["slag_ms"].text = f"{r['mno_pct']:.2f}% / {r['s_slag_pct']:.2f}%"
        self.res_lbls["slag_ms"].set_colors(fg_hex=eng.C_OK_FG if s_ok else eng.C_ERR_FG)
        self.res_lbls["slag_b234"].text = f"{r['b2']:.3f} / {r['b3']:.3f} / {r['b4']:.3f}"
        self.res_lbls["slag_b234"].set_colors(fg_hex=eng.C_OK_FG if b2_ok else eng.C_ERR_FG)
        self.res_lbls["slag_ratios"].text = f"{r['al_si']:.3f} | {r['mgo_al2o3']:.2f}"
        self.res_lbls["slag_ls"].text = f"Ls = {r['ls']:.1f}"

        # Fuel, Carbon & Impurity Loads
        self.res_lbls["cokes_dry"].text = f"{r['only_coke']:.2f} / {r['nut_coke']:.2f} kg/t"
        self.res_lbls["totcoke_pci"].text = f"{r['tot_coke']:.2f} / {r['pci_rate']:.2f} kg/t"
        self.res_lbls["fuel_carb"].text = f"{r['fuel_rate']:.2f} / {r['carbon_rate']:.2f} kg/t"
        self.res_lbls["tot_c"].text = f"{r['tot']['c']:,.2f} kg"
        self.res_lbls["ratios"].text = f"{r['ore_coke']:.2f} | {r['fe_c']:.2f}"
        self.res_lbls["cmoist_flux"].text = f"{r['avg_coke_moist']:.2f}% | {r['flux_rate']:.1f} kg/t"
        self.res_lbls["loads"].text = f"{r['alk_load']:.2f}/{r['s_load']:.2f}/{r['moist_load']:.1f} kg/t"
        self.res_lbls["loads"].set_colors(fg_hex=eng.C_NAVY if r["alk_load"] <= p["alk_max"] else eng.C_WARN_FG)
        self.res_lbls["wet_cons"].text = f"{r['wet_cons']:,.1f} kg/tHM"

        # Complete PCI Card
        self.res_lbls["pci_wet_hr"].text = f"{pc['wet_kg_hr']:,.1f} | {pc['wet_t_hr']:.3f} t/h"
        self.res_lbls["pci_dry_hr"].text = f"{pc['dry_kg_hr']:,.1f} | {pc['dry_t_hr']:.3f} t/h"
        self.res_lbls["pci_kg_ch"].text = f"{pc['wet_kg_ch']:,.1f} / {pc['dry_kg_ch']:,.1f} kg"
        self.res_lbls["pci_kg_thm"].text = f"{pc['rate_wet_thm']:.2f} / {pc['rate_dry_thm']:.2f}"
        self.res_lbls["pci_daily"].text = f"{pc['wet_t_day']:.1f} / {pc['dry_t_day']:.1f} t/d"
        self.res_lbls["pci_moist"].text = f"{pc['moist_kg_hr']:.1f} | {pc['moist_kg_ch']:.1f} kg"
        self.res_lbls["pci_c"].text = f"{pc['c_kg_hr']:,.1f} | {pc['c_kg_ch']:,.1f} kg"
        self.res_lbls["pci_ash"].text = f"{pc['ash_kg_hr']:,.1f} | {pc['ash_kg_ch']:.1f} kg"
        self.res_lbls["pci_s"].text = f"{pc['s_kg_hr']:.1f} | {pc['s_kg_ch']:.2f} kg"
        self.res_lbls["pci_alk"].text = f"{pc['alk_kg_hr']:.1f} | {pc['alk_kg_ch']:.2f} kg"
        self.res_lbls["pci_oxides"].text = (
            f"{pc['sio2_kg_ch']:.1f}/{pc['al2o3_kg_ch']:.1f}/{pc['cao_kg_ch']:.1f}/{pc['mgo_kg_ch']:.1f}"
        )
        self.res_lbls["pci_shares"].text = (
            f"{pc['fuel_share_pct']:.1f}% / {pc['c_share_pct']:.1f}% / {pc['s_share_pct']:.1f}%"
        )
        self.res_lbls["pci_tuy"].text = (
            f"{pc['per_tuy_kg_hr']:,.1f} | {pc['per_tuy_kg_min']:.2f}"
            if pc["per_tuy_kg_hr"] is not None else "Set tuyeres"
        )

        # Geometry & Output
        self.res_lbls["vols"].text = f"{r['met_vol']:.2f}/{r['coke_vol']:.2f}/{r['tot']['vol']:.2f} m3"
        self.res_lbls["thr_layers"].text = f"{r['thr_met_mm']:.0f}/{r['thr_coke_mm']:.0f}/{r['thr_tot_mm']:.0f}"
        self.res_lbls["bel_layers"].text = f"{r['bel_met_mm']:.1f}/{r['bel_coke_mm']:.1f}/{r['bel_tot_mm']:.1f}"
        self.res_lbls["tuy_res"].text = f"{r['burden_tuy']:.2f} ch | {r['res_hr']:.2f} hr"
        self.res_lbls["daily_out"].text = f"{r['hm_day']:,.0f} / {r['slag_day']:,.0f} t/d"

        # Flux Auto-Advisor text
        fr = r["flux_rec"]
        cl = r["per_mat"]["limestone"]["wet"]
        cd = r["per_mat"]["dolomite"]["wet"]
        cq = r["per_mat"]["quartzite"]["wet"]
        self.flux_adv_lbl.text = (
            f"Rec: LS {fr['ls']:.0f} ({fr['ls']-cl:+.0f}) | "
            f"Dol {fr['dol']:.0f} ({fr['dol']-cd:+.0f}) | "
            f"Qtz {fr['qtz']:.0f} ({fr['qtz']-cq:+.0f}) kg\n{fr['note']}"
        )

        # Read-only Cross-Engine Status Bridge
        v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}
        self.res_lbls["lnk_raft_vel"].text = f"{eng.fmt_num(v.get('r01'), 0)} C | {eng.fmt_num(v.get('r49'), 1)} m/s"
        self.res_lbls["lnk_eta_perm"].text = f"{eng.fmt_num(v.get('r23'), 1)}% | K={eng.fmt_num(v.get('r08'), 2)}"
        self.res_lbls["lnk_dci_spwr"].text = f"{eng.fmt_num(v.get('r31'), 1)} C | {eng.fmt_num(v.get('r50'), 0)} Nm3/t"
        if blt_data is not None:
            oc_txt = " / ".join(
                f"{z['oc']:.2f}" if math.isfinite(z["oc"]) else "--"
                for z in blt_data["zone_stats"]
            )
            di = blt_data["drift_info"]
            wall_s = " WALL!" if di.get("wall_hit") else ""
            self.res_lbls["lnk_blt_oc"].text = oc_txt
            self.res_lbls["lnk_blt_oc"].set_colors(fg_hex=eng.C_NAVY)
            self.res_lbls["lnk_blt_drift"].text = f"+{di['active_drift_m']:.2f}m | ASC {di['asc_trim']:+.1f}d{wall_s}"
            self.res_lbls["lnk_blt_drift"].set_colors(fg_hex=eng.C_ERR_FG if di.get("wall_hit") else eng.C_NAVY)
        else:
            self.res_lbls["lnk_blt_oc"].text = "Pending (Tab 4 RUN)"
            self.res_lbls["lnk_blt_oc"].set_colors(fg_hex=eng.C_MUTED)
            self.res_lbls["lnk_blt_drift"].text = "Pending (Tab 4 RUN)"
            self.res_lbls["lnk_blt_drift"].set_colors(fg_hex=eng.C_MUTED)

# --- Continued in Main 3/7 (indented methods inside BFMasterKivyApp) ---

    # ==========================================================================
    # MAIN 3/7: TAB 2 UI - 3-GRADE MATERIAL MATRIX, OTHER RM & OXIDE ASSAYS
    # ==========================================================================
    def _build_tab2(self, screen):
        self.tab2_scroll, parent = make_scroll_container()
        self._t2_parent = parent
        screen.add_widget(self.tab2_scroll)

        self.rm_cat_btns = {}
        self.active_rm_cat = "Sinter"
        self._rm_other_selected_id = eng.OTHER_IDS[0]
        self._rm_active_bindings = []      # [(ReactiveVar, widget)] for clean unbinding
        self._rm_other_bindings = []       # [(ReactiveVar, widget)] for Other RM switcher
        self._rm_other_ent_map = {}
        self._rm_other_name_ent = None
        self._rm_other_live_lbl = None
        self._rm_share_badge = None
        self.rm_blend_preview = None
        self._rm_assay_sync_lbl = None
        self._rm_ox_sum_badge = None

        # 1. Material Group Selector (3x Editable Grades + Other RM)
        c_nav = Card(
            "1. PICK A MATERIAL TO EDIT ITS RECIPE",
            help_cb=lambda: self._show_card_help("t2_rm"),
            hint_text=eng.TAB_SIMPLE_GUIDES["rm3x"],
        )
        self._hint_cards.append(c_nav)
        parent.add_widget(c_nav)

        row1 = GridLayout(cols=3, size_hint_y=None, height=dp(34), spacing=dp(4))
        for cname, label in (
            ("Sinter",   "Sinter (3x)"),
            ("Iron Ore", "Iron Ore (3x)"),
            ("Pellet",   "Pellet (3x)"),
        ):
            btn = FlatButton(
                label, bg_hex=eng.C_PILL_BG, fg_hex=eng.C_NAVY, border_hex=eng.C_PILL_BD, font_sp=11, height_dp=34,
                on_press_cb=lambda cn=cname: self._show_rm_editor(cn),
            )
            row1.add_widget(btn)
            self.rm_cat_btns[cname] = btn
        c_nav.body.add_widget(row1)

        row2 = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        for cname, label in (
            ("Met Coke", "Met Coke (3x)"),
            ("Other",    "Other RM (7)"),
        ):
            btn = FlatButton(
                label, bg_hex=eng.C_PILL_BG, fg_hex=eng.C_NAVY, border_hex=eng.C_PILL_BD, font_sp=11, height_dp=34,
                on_press_cb=lambda cn=cname: self._show_rm_editor(cn),
            )
            row2.add_widget(btn)
            self.rm_cat_btns[cname] = btn
        c_nav.body.add_widget(row2)

        # 2. Dynamic Editor Host (switches between 3-Grade Matrix & Other RM)
        self.rm_editor_host = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(6)
        )
        self.rm_editor_host.bind(minimum_height=self.rm_editor_host.setter("height"))
        parent.add_widget(self.rm_editor_host)

        self._show_rm_editor("Sinter")

        # 3. Supplementary Fuel & Burden Oxide Assays (Zero Duplicate Entry)
        c_as = Card("3. SUPPLEMENTARY ASSAYS (FOR 52-FORMULA ENGINE)")
        self._rm_ox_sum_badge = BadgeLabel(
            "Ox: 85.0%", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=76
        )
        c_as.header.add_widget(self._rm_ox_sum_badge)
        parent.add_widget(c_as)

        assay_pairs = [
            ("Coke VM (%)",      self.assay_vars["coke_vm"],        "coke_vm"),
            ("Coke H2 (%)",      self.assay_vars["coke_h2"],        "coke_h2"),
            ("PCI Coal H2 (%)",  self.assay_vars["coal_h2"],        "coal_h2"),
            ("Sinter FeO (%)",   self.assay_vars["sinter_feo_pct"], "sinter_feo_pct"),
            ("Burden Fe3O4 (%)", self.assay_vars["burden_fe3o4"],   "burden_fe3o4"),
            ("Burden Fe2O3 (%)", self.assay_vars["burden_fe2o3"],   "burden_fe2o3"),
            ("Burden FeO (%)",   self.assay_vars["burden_feo"],     "burden_feo"),
        ]
        g_as, _ = self._make_kv_grid(assay_pairs, cols=4, halign="right")
        c_as.body.add_widget(g_as)

        c_as.body.add_widget(
            WrapLabel(
                "Auto-linked from table above (no re-entry):",
                fg_hex=eng.C_MUTED, font_sp=10, pad_x=2, pad_y=1, min_h=18,
            )
        )

        self._rm_assay_sync_lbl = WrapLabel(
            "Coke Ash -- | PCI FC -- | Sinter Fe -- | Ore/Pel Fe -- | Burden TFe --",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=34,
        )
        c_as.body.add_widget(self._rm_assay_sync_lbl)

        ox_row = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        ox_row.add_widget(
            FlatButton(
                "VIEW OPS 52 FORMULAS", bg_hex=eng.C_SLATE, height_dp=34,
                on_press_cb=lambda: self._switch_tab("ops52"),
            )
        )
        ox_row.add_widget(
            FlatButton(
                "TYPICAL OXIDES (15/70/0)", bg_hex=eng.C_BLUE, height_dp=34,
                on_press_cb=self._apply_typical_burden_oxides,
            )
        )
        c_as.body.add_widget(ox_row)
        self._t2_card_items = [
            (c_nav,               "basic"),
            (self.rm_editor_host, "basic"),
            (c_as,                "expert"),
        ]

    def _unbind_rm_list(self, bind_list):
        for var_obj, widget in bind_list:
            try:
                var_obj.unbind_widget(widget)
            except Exception:
                pass
        bind_list.clear()

    def _apply_typical_burden_oxides(self):
        self._updating = True
        self.assay_vars["burden_fe3o4"].set("15.0", notify=False)
        self.assay_vars["burden_fe2o3"].set("70.0", notify=False)
        self.assay_vars["burden_feo"].set("0.0", notify=False)
        self.assay_vars["sinter_feo_pct"].set("9.00", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status("Applied typical Fe3O4/Fe2O3/FeO/Sinter-FeO assays", "#86EFAC", 2.6)

    def _copy_grade1_to_others(self, cat_name):
        """Copy Grade-1 dry analysis & densities to Grades 2 & 3 (keeps names & shares)."""
        items = [m for m in self.data["materials"] if m["cat"] == cat_name]
        if len(items) < 3:
            return
        src_id = items[0]["id"]
        copy_fields = (
            "moist", "ash", "fc", "fe", "cao", "mgo", "sio2",
            "al2o3", "mn", "p", "s", "alk", "d1", "in_burden",
        )
        self._updating = True
        for tgt in items[1:]:
            tid = tgt["id"]
            for fk in copy_fields:
                self.mat_vars[tid][fk].set(self.mat_vars[src_id][fk].get(), notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status(f"Copied {cat_name} Grade 1 analysis to Grades 2 & 3", "#86EFAC", 2.6)

    def _normalize_single_cat_share(self, cat_name):
        """Normalize share % of the currently viewed 3-grade category to 100.0%."""
        items = [m for m in self.data["materials"] if m["cat"] == cat_name]
        if not items:
            return
        vals = [max(0.0, eng.safe_float(self.mat_vars[m["id"]]["sub_pct"].get())) for m in items]
        total = sum(vals)
        if total <= 0.0:
            self._set_status(f"{cat_name} shares sum to 0% - cannot normalize", "#FCA5A5", 2.6)
            return
        scaled = [round(v / total * 100.0, 2) for v in vals]
        idx_max = max(range(len(scaled)), key=lambda i: scaled[i])
        scaled[idx_max] = round(scaled[idx_max] + (100.0 - sum(scaled)), 2)
        self._updating = True
        for m, sv in zip(items, scaled):
            self.mat_vars[m["id"]]["sub_pct"].set(f"{sv:.2f}", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status(f"Normalized {cat_name} sub-blend to 100.0%", "#86EFAC", 2.4)

    def _toggle_coke_mode_from_tab2(self):
        self.meta_vars["coke_mode"].set("By %")
        self._refresh_coke_mode_ui()

    def _show_rm_editor(self, cat_name):
        """Rebuild Tab 2 dynamic material editor cleanly without leaking bindings."""
        self.active_rm_cat = cat_name
        for cn, btn in self.rm_cat_btns.items():
            is_sel = (cn == cat_name)
            btn.set_style(
                bg_hex=eng.C_BLUE if is_sel else eng.C_PILL_BG,
                fg_hex="#FFFFFF" if is_sel else eng.C_NAVY,
                border_hex="#1E40AF" if is_sel else eng.C_PILL_BD,
            )

        self._unbind_rm_list(self._rm_active_bindings)
        self._unbind_rm_list(self._rm_other_bindings)
        self.rm_editor_host.clear_widgets()

        self._rm_share_badge = None
        self.rm_blend_preview = None
        self._rm_other_ent_map = {}
        self._rm_other_name_ent = None
        self._rm_other_live_lbl = None

        fields = [
            ("Moist%",    "moist"),
            ("Ash%",      "ash"),
            ("F.C.%",     "fc"),
            ("Fe%",       "fe"),
            ("CaO%",      "cao"),
            ("MgO%",      "mgo"),
            ("SiO2%",     "sio2"),
            ("Al2O3%",    "al2o3"),
            ("Mn%",       "mn"),
            ("P%",        "p"),
            ("S%",        "s"),
            ("Alk%",      "alk"),
            ("Bulk Dens", "d1"),
            ("Brdn(1/0)", "in_burden"),
        ]

        if cat_name in eng.MULTI_CATS:
            items = [m for m in self.data["materials"] if m["cat"] == cat_name]
            c_mat = Card(f"2. {cat_name.upper()} - 3-TYPE ANALYSIS (RENAMEABLE)")
            self._rm_share_badge = BadgeLabel(
                "--", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=78
            )
            c_mat.header.add_widget(self._rm_share_badge)
            self.rm_editor_host.add_widget(c_mat)

            # Row 0: Grade Names
            r_name = BgBox(
                orientation="horizontal", bg_hex=eng.C_ACCENT,
                size_hint_y=None, height=dp(34), padding=(dp(2), dp(2)), spacing=dp(3),
            )
            r_name.add_widget(
                WrapLabel("Grade Name", fg_hex=eng.C_NAVY, font_sp=10.5, bold=True, size_hint_x=0.28, pad_x=2, min_h=28)
            )
            for item in items:
                ti = StyledInput(halign="center", height_dp=30, font_sp=10.5, size_hint_x=0.24)
                var_obj = self.mat_name_vars[item["id"]]
                var_obj.bind_input(ti)
                self._rm_active_bindings.append((var_obj, ti))
                r_name.add_widget(ti)
            c_mat.body.add_widget(r_name)

            # Row 1: Share % or Wet kg
            coke_by_kg = (
                cat_name == "Met Coke" and self.meta_vars["coke_mode"].get() == "By kg"
            )
            s_lbl = "Wet (kg)" if coke_by_kg else "Share %"
            s_key = "wet_kg" if coke_by_kg else "sub_pct"
            r_sh = BgBox(
                orientation="horizontal", bg_hex=eng.C_ZEBRA,
                size_hint_y=None, height=dp(34), padding=(dp(2), dp(2)), spacing=dp(3),
            )
            r_sh.add_widget(
                WrapLabel(s_lbl, fg_hex=eng.C_INP_FG, font_sp=10.5, bold=True, size_hint_x=0.28, pad_x=2, min_h=28)
            )
            for item in items:
                ti = StyledInput(halign="right", height_dp=30, font_sp=11, size_hint_x=0.24, numeric=True)
                var_obj = self.mat_vars[item["id"]][s_key]
                var_obj.bind_input(ti)
                self._rm_active_bindings.append((var_obj, ti))
                r_sh.add_widget(ti)
            c_mat.body.add_widget(r_sh)

            # Rows 2..16: Chemical analysis & densities
            for idx_f, (flbl, fkey) in enumerate(fields):
                bg = eng.C_CARD if idx_f % 2 == 0 else eng.C_ZEBRA
                row = BgBox(
                    orientation="horizontal", bg_hex=bg,
                    size_hint_y=None, height=dp(32), padding=(dp(2), dp(1)), spacing=dp(3),
                )
                row.add_widget(
                    WrapLabel(flbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.28, pad_x=2, min_h=28)
                )
                for item in items:
                    ti = StyledInput(halign="right", height_dp=29, font_sp=11, size_hint_x=0.24, numeric=True)
                    var_obj = self.mat_vars[item["id"]][fkey]
                    var_obj.bind_input(ti)
                    self._rm_active_bindings.append((var_obj, ti))
                    row.add_widget(ti)
                c_mat.body.add_widget(row)

            # Quick Grade Utilities
            util_row = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
            util_row.add_widget(
                FlatButton(
                    "COPY G1 -> G2 & G3", bg_hex=eng.C_SLATE, height_dp=34,
                    on_press_cb=lambda cn=cat_name: self._copy_grade1_to_others(cn),
                )
            )
            if coke_by_kg:
                util_row.add_widget(
                    FlatButton(
                        "SWITCH COKE TO BY %", bg_hex=eng.C_BLUE, height_dp=34,
                        on_press_cb=self._toggle_coke_mode_from_tab2,
                    )
                )
            else:
                util_row.add_widget(
                    FlatButton(
                        f"NORM {cat_name.upper()} -> 100%", bg_hex=eng.C_BLUE, height_dp=34,
                        on_press_cb=lambda cn=cat_name: self._normalize_single_cat_share(cn),
                    )
                )
            c_mat.body.add_widget(util_row)

            # Weighted Blend Preview Card
            c_bl = Card(f"WEIGHTED {cat_name.upper()} BLEND SUMMARY (DRY BASIS)")
            self.rm_blend_preview = WrapLabel(
                "--", fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
                font_sp=10.5, bold=True, pad_x=6, pad_y=5, min_h=52,
            )
            c_bl.body.add_widget(self.rm_blend_preview)
            self.rm_editor_host.add_widget(c_bl)

        else:
            # Other RM (Limestone, Dolomite, Quartzite, Nut Coke, PCI, Mn Ore, DRI)
            c_sel = Card("2. SELECT FLUX / NUT COKE / PCI / OTHER RM")
            self.rm_editor_host.add_widget(c_sel)

            o_items = [m for m in self.data["materials"] if m["id"] in eng.OTHER_IDS]
            o_ids = [m["id"] for m in o_items]
            o_labels = [
                f"{self.mat_name_vars[m['id']].get().strip() or m['name']}  ({m['cat']})"
                for m in o_items
            ]
            label_to_id = dict(zip(o_labels, o_ids))

            if self._rm_other_selected_id not in o_ids:
                self._rm_other_selected_id = o_ids[0]
            sel_idx = o_ids.index(self._rm_other_selected_id)

            r_sp = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
            r_sp.add_widget(WrapLabel("Material:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.28, min_h=30))
            spn = StyledSpinner(
                text=o_labels[sel_idx], values=o_labels, height_dp=32, font_sp=11, size_hint_x=0.72
            )
            r_sp.add_widget(spn)
            c_sel.body.add_widget(r_sp)

            r_nm = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
            r_nm.add_widget(WrapLabel("Label:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.28, min_h=30))
            name_ent = StyledInput(halign="left", height_dp=30, font_sp=11.5, size_hint_x=0.72)
            r_nm.add_widget(name_ent)
            self._rm_other_name_ent = name_ent
            c_sel.body.add_widget(r_nm)

            self._rm_other_live_lbl = WrapLabel(
                "Wet: -- | Dry: -- | Active Charge Contribution",
                fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
                font_sp=10.5, pad_x=6, pad_y=4, min_h=36,
            )
            c_sel.body.add_widget(self._rm_other_live_lbl)

            c_ed = Card("CHEMICAL ANALYSIS & BULK DENSITY (DRY BASIS)")
            self.rm_editor_host.add_widget(c_ed)

            g_ed = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
            g_ed.bind(minimum_height=g_ed.setter("height"))
            ent_map = {}
            for flbl, fkey in fields:
                g_ed.add_widget(
                    WrapLabel(flbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, pad_y=2, min_h=30)
                )
                ent = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
                g_ed.add_widget(ent)
                ent_map[fkey] = ent
            c_ed.body.add_widget(g_ed)
            self._rm_other_ent_map = ent_map

            def _bind_selected_other(selected_label):
                mid = label_to_id.get(selected_label, self._rm_other_selected_id)
                self._rm_other_selected_id = mid
                self._unbind_rm_list(self._rm_other_bindings)

                # Re-instantiate clean inputs? No—rebind cleanly by swapping callbacks
                # Since TextInput.bind keeps old handlers, rebuild the 2 dynamic rows cleanly:
                self._rebind_other_rm_inputs(mid)
                if not self._updating and self._last_cfg and self._last_burden:
                    self._update_tab2_ui(self._last_cfg, self._last_burden)

            spn.bind(text=lambda _inst, txt: _bind_selected_other(txt))
            self._rebind_other_rm_inputs(self._rm_other_selected_id)

        self.tab2_scroll.scroll_y = 1.0
        if not self._updating and self._last_cfg and self._last_burden:
            self._update_tab2_ui(self._last_cfg, self._last_burden)

    def _rebind_other_rm_inputs(self, mid):
        """
        Safely route Other-RM TextInputs to the selected material ID without
        accumulating duplicate text-change callbacks across spinner switches.
        """
        self._unbind_rm_list(self._rm_other_bindings)
        self._rm_other_selected_id = mid

        # Replace name input with a fresh bound StyledInput inside its parent row
        if self._rm_other_name_ent is not None and self._rm_other_name_ent.parent is not None:
            parent_row = self._rm_other_name_ent.parent
            parent_row.remove_widget(self._rm_other_name_ent)
            fresh_nm = StyledInput(halign="left", height_dp=30, font_sp=11.5, size_hint_x=0.72)
            v_nm = self.mat_name_vars[mid]
            v_nm.bind_input(fresh_nm)
            self._rm_other_bindings.append((v_nm, fresh_nm))
            parent_row.add_widget(fresh_nm)
            self._rm_other_name_ent = fresh_nm

        # Replace each analysis input cleanly inside the 4-column grid
        if self._rm_other_ent_map:
            first_ent = next(iter(self._rm_other_ent_map.values()))
            grid = first_ent.parent
            if grid is not None:
                grid.clear_widgets()
                fields = [
                    ("Moist%",    "moist"),   ("Ash%",      "ash"),
                    ("F.C.%",     "fc"),      ("Fe%",       "fe"),
                    ("CaO%",      "cao"),     ("MgO%",      "mgo"),
                    ("SiO2%",     "sio2"),    ("Al2O3%",    "al2o3"),
                    ("Mn%",       "mn"),      ("P%",        "p"),
                    ("S%",        "s"),       ("Alk%",      "alk"),
                    ("Bulk Dens", "d1"),      ("Brdn(1/0)", "in_burden"),
                ]
                new_map = {}
                for flbl, fkey in fields:
                    grid.add_widget(
                        WrapLabel(flbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, pad_y=2, min_h=30)
                    )
                    ent = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
                    v_obj = self.mat_vars[mid][fkey]
                    v_obj.bind_input(ent)
                    self._rm_other_bindings.append((v_obj, ent))
                    grid.add_widget(ent)
                    new_map[fkey] = ent
                self._rm_other_ent_map = new_map

    def _update_tab2_ui(self, cfg, r):
        """Sync Tab 2 weighted blend banner, share badge, Other-RM readout & oxide assays."""
        cat = self.active_rm_cat

        if self._rm_share_badge is not None:
            if cat == "Met Coke" and cfg["meta"]["coke_mode"] == "By kg":
                self._rm_share_badge.set_badge(
                    f"{r['grp_wet']['Met Coke']:,.0f} kg", eng.C_OK_BG, eng.C_OK_FG
                )
            elif cat in r["sub_sums"]:
                ss = r["sub_sums"][cat]
                ok_s = abs(ss - 100.0) < 0.05
                self._rm_share_badge.set_badge(
                    f"{ss:.1f}%",
                    eng.C_OK_BG if ok_s else eng.C_ERR_BG,
                    eng.C_OK_FG if ok_s else eng.C_ERR_FG,
                )

        if self.rm_blend_preview is not None and cat in r["blends"]:
            b = r["blends"][cat]
            self.rm_blend_preview.text = (
                f"{cat}: Wet {b['wet']:,.1f} kg | Dry {b['dry']:,.1f} kg | Moist {b['moist']:.2f}%\n"
                f"Fe {b['fe']:.2f}% | CaO {b['cao']:.2f}% | MgO {b['mgo']:.2f}% | "
                f"SiO2 {b['sio2']:.2f}% | Al2O3 {b['al2o3']:.2f}%\n"
                f"B2 {b['b2']:.2f} | Ash {b['ash']:.2f}% | FC {b['fc']:.2f}% | "
                f"S {b['s']:.2f}% | Alk {b['alk']:.2f}%"
            )

        if self._rm_other_live_lbl is not None:
            pm = r["per_mat"].get(self._rm_other_selected_id)
            if pm:
                src_note = (
                    " (from Tab 1 PCI kg/tHM)"
                    if self._rm_other_selected_id == "pci_1"
                    else (
                        " (from Tab 1 Mix %)"
                        if self._rm_other_selected_id in ("mn_ore", "dri_1")
                        else ""
                    )
                )
                self._rm_other_live_lbl.text = (
                    f"Charge Wet: {pm['wet']:,.1f} kg | Dry: {pm['dry']:,.1f} kg{src_note}\n"
                    f"Fe {pm['fe_kg']:.1f} | CaO {pm['cao_kg']:.1f} | MgO {pm['mgo_kg']:.1f} | "
                    f"SiO2 {pm['sio2_kg']:.1f} | Al {pm['al2o3_kg']:.1f} | S {pm['s_kg']:.2f} kg"
                )

        if self._rm_assay_sync_lbl is not None:
            ck_ash = r["blends"]["Met Coke"]["ash"]
            pci_fc = eng.safe_float(r["mats_by_id"]["pci_1"]["fc"])
            sn_fe = r["blends"]["Sinter"]["fe"]
            op_fe = r["bridge"]["ore_pellet_fe_pct"]
            tfe = r["burden_tfe_pct"]
            self._rm_assay_sync_lbl.text = (
                f"Coke Ash: {ck_ash:.2f}% | PCI FC: {pci_fc:.2f}% | Sinter Fe: {sn_fe:.2f}%\n"
                f"Ore+Pel Fe: {op_fe:.2f}% | Burden TFe: {tfe:.2f}%"
            )

        if self._rm_ox_sum_badge is not None:
            ox_sum = (
                eng.safe_float(cfg["assays"].get("burden_fe3o4"))
                + eng.safe_float(cfg["assays"].get("burden_fe2o3"))
                + eng.safe_float(cfg["assays"].get("burden_feo"))
            )
            if 50.0 <= ox_sum <= 100.5:
                bg, fg = eng.C_OK_BG, eng.C_OK_FG
            elif ox_sum > 100.5:
                bg, fg = eng.C_ERR_BG, eng.C_ERR_FG
            else:
                bg, fg = eng.C_WARN_BG, eng.C_WARN_FG
            self._rm_ox_sum_badge.set_badge(f"Ox: {ox_sum:.1f}%", bg, fg)

# --- Continued in Main 4/7 (indented methods inside BFMasterKivyApp) ---

    # ==========================================================================
    # MAIN 4/7: TAB 3 UI - UNIFIED BLAST/TOP-GAS, 15-SLOT ABP & 52 FORMULAS
    # ==========================================================================
    def _build_tab3(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        self._bf52_all_expanded = True
        self._tab3_jumps = {}
        self._ops_n2_badge = None
        self._ops_abp_badge = None
        self._ops_abp_sum_lbl = None
        self._ops_bridge_lbl = None
        self._ops_toggle_btn = None

        # Fixed Quick-Jump & Section Fold Ribbon
        nav_row = BgGrid(
            cols=4,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(36),
            padding=(dp(4), dp(3)),
            spacing=dp(4),
        )
        self._t3_nav_row = nav_row
        b_t3_bl = FlatButton(
            "Blast/Gas", bg_hex=eng.C_JUMP_BTN, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: scroll_to_widget(self.tab3_scroll, self._tab3_jumps.get("blast")),
        )
        b_t3_abp = FlatButton(
            "ABP (15)", bg_hex=eng.C_JUMP_BTN, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: scroll_to_widget(self.tab3_scroll, self._tab3_jumps.get("abp")),
        )
        b_t3_res = FlatButton(
            "Results", bg_hex=eng.C_JUMP_BTN, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: scroll_to_widget(self.tab3_scroll, self._tab3_jumps.get("results")),
        )
        self._ops_toggle_btn = FlatButton(
            "Fold All", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=30,
            on_press_cb=self._toggle_all_bf52_cards,
        )
        self._t3_nav_items = [
            (b_t3_bl,              "basic"),
            (b_t3_abp,             "pro"),
            (b_t3_res,             "basic"),
            (self._ops_toggle_btn, "basic"),
        ]
        for w, _ in self._t3_nav_items:
            nav_row.add_widget(w)
        wrap.add_widget(nav_row)

        self.tab3_scroll, parent = make_scroll_container()
        self._t3_parent = parent
        wrap.add_widget(self.tab3_scroll)

        # 1. Unified Blast, Pressure & Top Gas Inputs (Single Source of Truth)
        c_bl = Card(
            "1. HOT AIR (BLAST) & TOP GAS INPUTS",
            help_cb=lambda: self._show_card_help("t3_blast"),
            hint_text=eng.TAB_SIMPLE_GUIDES["ops52"],
        )
        self._hint_cards.append(c_bl)
        self._tab3_jumps["blast"] = c_bl
        self._ops_n2_badge = BadgeLabel(
            "N2: --", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=72
        )
        c_bl.header.add_widget(self._ops_n2_badge)
        parent.add_widget(c_bl)

        blast_pairs = [
            ("Cold Blast(Nm3/h)", self.blast_vars["cold_blast_nm3hr"], "cold_blast_nm3hr"),
            ("Steam (t/hr)",      self.blast_vars["steam_tph"],        "steam_tph"),
            ("Atm Hum (g/Nm3)",   self.blast_vars["atm_hum_gnm3"],     "atm_hum_gnm3"),
            ("HBT (deg C)",       self.blast_vars["hbt_c"],            "hbt_c"),
            ("O2 Flow (Nm3/hr)",  self.blast_vars["o2_flow_nm3hr"],    "o2_flow_nm3hr"),
            ("HBP (bar g)",       self.blast_vars["hbp_bar"],          "hbp_bar"),
            ("TGP (bar g)",       self.blast_vars["tgp_bar"],          "tgp_bar"),
            ("Top Temp (deg C)",  self.blast_vars["top_temp_c"],       "top_temp_c"),
            ("BFG / Blast Ratio", self.blast_vars["bfg_ratio"],        "bfg_ratio"),
            ("Top Gas CO (%)",    self.blast_vars["tg_co"],            "tg_co"),
            ("Top Gas CO2 (%)",   self.blast_vars["tg_co2"],           "tg_co2"),
            ("Top Gas H2 (%)",    self.blast_vars["tg_h2"],            "tg_h2"),
        ]
        g_bl, _ = self._make_kv_grid(blast_pairs, cols=4, halign="right")
        c_bl.body.add_widget(g_bl)

        c_bl.body.add_widget(
            WrapLabel(
                "Auto-linked from Burden / RM 3x / BLT / Params (no re-entry):",
                fg_hex=eng.C_MUTED, font_sp=10, pad_x=2, pad_y=1, min_h=18,
            )
        )
        self._ops_bridge_lbl = WrapLabel(
            "PCI -- | HM -- | B2 -- | Coke/Coal/Ore --",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=36,
        )
        c_bl.body.add_widget(self._ops_bridge_lbl)

        lnk_row = GridLayout(cols=3, size_hint_y=None, height=dp(34), spacing=dp(4))
        self._t3_lnk_row = lnk_row
        self._t3_lnk_items = [
            (FlatButton("RIST CHART",     bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=34, on_press_cb=lambda: self._open_chart_from_tab3(10)), "expert"),
            (FlatButton("ABP CHART",      bg_hex=eng.C_BLUE,   font_sp=10.5, height_dp=34, on_press_cb=lambda: self._open_chart_from_tab3(11)), "pro"),
            (FlatButton("RM 3x (TAB 2)",  bg_hex=eng.C_SLATE,  font_sp=10.5, height_dp=34, on_press_cb=lambda: self._switch_tab("rm3x")),       "basic"),
        ]
        for w, _ in self._t3_lnk_items:
            lnk_row.add_widget(w)
        c_bl.body.add_widget(lnk_row)

        # 2. Above-Burden Probe (ABP) Thermocouple Grid (2P + 1C + 12M)
        c_abp = Card("2. ABOVE-BURDEN PROBE ABP (deg C; BLANK IGNORED)")
        self._tab3_jumps["abp"] = c_abp
        self._ops_abp_badge = BadgeLabel(
            "Active: --", bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG, width_dp=84
        )
        c_abp.header.add_widget(self._ops_abp_badge)
        parent.add_widget(c_abp)

        # Periphery (P1, P2) + Center (C1) 3-column row
        pc_grid = GridLayout(cols=3, size_hint_y=None, height=dp(58), spacing=dp(4))
        for lbl, key, lcol in (
            ("Periphery P1", "p1", "#991B1B"),
            ("Center C1",    "c1", eng.C_BLUE),
            ("Periphery P2", "p2", "#991B1B"),
        ):
            cell = BgBox(
                orientation="vertical", bg_hex=eng.C_ZEBRA, border_hex="#CBD5E1",
                padding=(dp(4), dp(3)), spacing=dp(2),
            )
            cell.add_widget(
                WrapLabel(lbl, fg_hex=lcol, font_sp=10, bold=True, halign="center", pad_x=1, pad_y=1, min_h=18)
            )
            ti = StyledInput(halign="center", height_dp=30, font_sp=11.5, numeric=True)
            self.abp_vars[key].bind_input(ti)
            cell.add_widget(ti)
            pc_grid.add_widget(cell)
        c_abp.body.add_widget(pc_grid)

        # Middle Probes (M1 - M12) in compact 3 x 4 portrait grid
        c_abp.body.add_widget(
            WrapLabel(
                "Middle Zone Thermocouples (M1 - M12):",
                fg_hex=eng.C_MUTED, font_sp=10, pad_x=2, pad_y=1, min_h=18,
            )
        )
        m_grid = GridLayout(
            cols=3, size_hint_y=None, spacing=dp(4),
            row_default_height=dp(36), row_force_default=True,
        )
        m_grid.bind(minimum_height=m_grid.setter("height"))
        for i in range(1, 13):
            cell = BgBox(
                orientation="horizontal", bg_hex=eng.C_ZEBRA, border_hex="#CBD5E1",
                padding=(dp(4), dp(3)), spacing=dp(3),
            )
            cell.add_widget(
                WrapLabel(
                    f"M{i}", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True,
                    size_hint_x=0.34, pad_x=1, pad_y=1, min_h=28,
                )
            )
            ti = StyledInput(halign="center", height_dp=29, font_sp=11.5, size_hint_x=0.66, numeric=True)
            self.abp_vars[f"m{i}"].bind_input(ti)
            cell.add_widget(ti)
            m_grid.add_widget(cell)
        c_abp.body.add_widget(m_grid)

        self._ops_abp_sum_lbl = WrapLabel(
            "Avg: -- | P: -- | M: -- | C: -- | dP: --",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=28,
        )
        c_abp.body.add_widget(self._ops_abp_sum_lbl)

        abp_btns = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        abp_btns.add_widget(
            FlatButton(
                "CLEAR M5-M12 SLOTS", bg_hex=eng.C_AMBER, font_sp=10.5, height_dp=34,
                on_press_cb=self._clear_extra_abp_slots,
            )
        )
        abp_btns.add_widget(
            FlatButton(
                "RESET SAMPLE ABP", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=34,
                on_press_cb=self._reset_sample_abp,
            )
        )
        c_abp.body.add_widget(abp_btns)

        # 3. All 52 Live Formula Result Cards (7 Collapsible Sections, 2-Tile Grid)
        res_hdr = BgBox(
            orientation="horizontal", bg_hex=eng.C_NAVY,
            size_hint_y=None, height=dp(30), padding=(dp(7), dp(3)),
        )
        self._t3_res_title = WrapLabel(
            "3. LIVE 52 PROCESS, HEARTH & O2 BALANCE RESULTS",
            fg_hex="#FFFFFF", font_sp=11.5, bold=True, pad_x=2, pad_y=1, min_h=24,
        )
        res_hdr.add_widget(self._t3_res_title)
        self._tab3_jumps["results"] = res_hdr
        parent.add_widget(res_hdr)

        self.bf52_cards = []
        self.bf52_val_lbls = {}
        self.bf52_unit_lbls = {}

        for sec_idx, (sec_title, items) in enumerate(eng.BF52_RESULT_SECTIONS):
            accent = eng.C_SLATE if sec_idx % 2 == 0 else eng.C_RES_HDR
            cc = CollapsibleCard(sec_title, expanded=True, accent=accent)
            parent.add_widget(cc)
            self.bf52_cards.append(cc)

            grid = GridLayout(
                cols=2, size_hint_y=None, spacing=dp(4),
                row_default_height=dp(52), row_force_default=True,
            )
            grid.bind(minimum_height=grid.setter("height"))

            for idx, (key, label, unit, _dec) in enumerate(items):
                r_i = idx // 2
                tile_bg = eng.C_ZEBRA if (r_i % 2 == 0) else eng.C_CARD
                tile = BgBox(
                    orientation="vertical", bg_hex=tile_bg, border_hex="#CBD5E1",
                    padding=(dp(5), dp(3)), spacing=dp(2),
                )
                tl = Label(
                    text=label, color=rgba(eng.C_MUTED), font_size=sp(10),
                    halign="left", valign="top", size_hint_y=0.48,
                )
                tl.bind(size=lambda i, s: setattr(i, "text_size", s))
                tile.add_widget(tl)

                vrow = BoxLayout(orientation="horizontal", size_hint_y=0.52, spacing=dp(2))
                vl = Label(
                    text="--", color=rgba(eng.C_NAVY), font_size=sp(11.5), bold=True,
                    halign="left", valign="middle", size_hint_x=0.58,
                )
                vl.bind(size=lambda i, s: setattr(i, "text_size", s))
                ul = Label(
                    text=unit, color=rgba(eng.C_MUTED), font_size=sp(9.5),
                    halign="right", valign="middle", size_hint_x=0.42,
                )
                ul.bind(size=lambda i, s: setattr(i, "text_size", s))
                vrow.add_widget(vl)
                vrow.add_widget(ul)
                tile.add_widget(vrow)

                grid.add_widget(tile)
                self.bf52_val_lbls[key] = vl
                self.bf52_unit_lbls[key] = ul

            cc.body.add_widget(grid)

        sec_tiers = ("basic", "pro", "expert", "basic", "pro", "expert", "basic")
        self._t3_parent_items = [
            (c_bl,    "basic"),
            (c_abp,   "pro"),
            (res_hdr, "basic"),
        ] + [(cc, sec_tiers[i]) for i, cc in enumerate(self.bf52_cards)]

    def _open_chart_from_tab3(self, chart_idx):
        """Switch directly to Tab 5 and render Rist (8) or ABP (9) chart."""
        self._switch_tab("charts")
        if hasattr(self, "_select_tab5_subtab"):
            self._select_tab5_subtab("charts")
        if hasattr(self, "show_chart"):
            self.show_chart(chart_idx)

    def _toggle_all_bf52_cards(self):
        self._bf52_all_expanded = not self._bf52_all_expanded
        for cc in self.bf52_cards:
            cc.set_expanded(self._bf52_all_expanded)
        if self._ops_toggle_btn is not None:
            self._ops_toggle_btn.text = "Fold All" if self._bf52_all_expanded else "Open All"

    def _clear_extra_abp_slots(self):
        self._updating = True
        for i in range(5, 13):
            self.abp_vars[f"m{i}"].set("", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status("Cleared ABP slots M5-M12", "#86EFAC", 2.2)

    def _reset_sample_abp(self):
        self._updating = True
        for k, val in eng.DEFAULT_DATA["abp"].items():
            self.abp_vars[k].set(str(val), notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status("Restored sample ABP readings", "#86EFAC", 2.2)

    def _color_for_bf52(self, key, val, params):
        """Match Tab 3 metric colors cleanly to Part 5 Diagnostic Engine windows."""
        if val is None or not math.isfinite(val):
            return eng.C_MUTED
        if key == "r01":
            lo = eng.safe_float(params.get("raft_min_c", 1950.0), 1950.0)
            hi = eng.safe_float(params.get("raft_max_c", 2250.0), 2250.0)
            if val < lo or val > hi:
                return eng.C_ERR_FG
            if (hi - lo) >= 160.0 and (val < lo + 40.0 or val > hi - 40.0):
                return eng.C_WARN_FG
            return eng.C_OK_FG
        if key == "r31":
            return eng.C_OK_FG if val >= 30.0 else (eng.C_WARN_FG if val >= 10.0 else eng.C_ERR_FG)
        if key == "r22":
            return eng.C_OK_FG if val >= 1.60 else (eng.C_WARN_FG if val >= 1.35 else eng.C_ERR_FG)
        if key == "r49":
            if val < 160.0 or val > 275.0:
                return eng.C_ERR_FG
            if val < 185.0 or val > 250.0:
                return eng.C_WARN_FG
            return eng.C_OK_FG
        if key == "r23":
            return eng.C_OK_FG if val >= 46.0 else (eng.C_WARN_FG if val >= 42.0 else eng.C_ERR_FG)
        if key == "r44":
            if val < 0.68 or val > 0.92:
                return eng.C_ERR_FG
            if val < 0.72 or val > 0.88:
                return eng.C_WARN_FG
            return eng.C_OK_FG
        if key == "r11":
            return eng.C_OK_FG if val <= 1.00 else (eng.C_WARN_FG if val <= 1.25 else eng.C_ERR_FG)
        if key == "r12":
            return eng.C_OK_FG if val >= 1.40 else (eng.C_WARN_FG if val >= 1.15 else eng.C_ERR_FG)
        if key == "r_n2":
            if val <= 0.0 or val > 75.0:
                return eng.C_ERR_FG
            if val < 35.0 or val > 65.0:
                return eng.C_WARN_FG
            return eng.C_OK_FG
        return eng.C_NAVY

    def _update_tab3_ui(self, cfg, r, bf52_res):
        """Push live Blast/Top-Gas checks, ABP summary, bridge strip & all 52 formula tiles."""
        vals = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}
        abp = bf52_res.get("abp_profile", {}) if isinstance(bf52_res, dict) else {}
        abp_cnt = bf52_res.get("abp_counts", {}) if isinstance(bf52_res, dict) else {}
        p = cfg["params"]

        # 1. Top Gas N2% balance badge
        if self._ops_n2_badge is not None:
            tg_n2 = vals.get("r_n2")
            if tg_n2 is None or not math.isfinite(tg_n2):
                self._ops_n2_badge.set_badge("N2: --", eng.C_WARN_BG, eng.C_WARN_FG)
            elif 35.0 <= tg_n2 <= 65.0:
                self._ops_n2_badge.set_badge(f"N2: {tg_n2:.1f}%", eng.C_OK_BG, eng.C_OK_FG)
            elif 0.0 < tg_n2 <= 75.0:
                self._ops_n2_badge.set_badge(f"N2: {tg_n2:.1f}%", eng.C_WARN_BG, eng.C_WARN_FG)
            else:
                self._ops_n2_badge.set_badge(f"N2: {tg_n2:.1f}%!", eng.C_ERR_BG, eng.C_ERR_FG)

        # 2. Auto-linked read-only bridge strip
        if self._ops_bridge_lbl is not None:
            pc = r["pci"]
            br = r["bridge"]
            self._ops_bridge_lbl.text = (
                f"PCI Dry: {pc['dry_t_hr']:.2f} t/h ({pc['rate_dry_thm']:.1f} kg/t) | "
                f"HM: {r['hm_day']:,.0f} t/d | B2: {r['b2']:.3f}\n"
                f"Coke: {r['tot_coke']:.1f} | Ore: {r['ore_rate_dry_thm']:.0f} kg/t | "
                f"Sin: {br['sinter_pct_eff']:.1f}% | OreThk: {r['thr_met_mm']/1000.0:.2f} m"
            )

        # 3. ABP active count badge & radial summary
        cnt_p = abp_cnt.get("p", 0)
        cnt_c = abp_cnt.get("c", 0)
        cnt_m = abp_cnt.get("m", 0)
        tot_abp = cnt_p + cnt_c + cnt_m
        if self._ops_abp_badge is not None:
            self._ops_abp_badge.set_badge(
                f"Active: {tot_abp}/15",
                eng.C_OK_BG if tot_abp >= 4 else eng.C_WARN_BG,
                eng.C_OK_FG if tot_abp >= 4 else eng.C_WARN_FG,
            )

        if self._ops_abp_sum_lbl is not None:
            p1, p2 = abp.get("p1"), abp.get("p2")
            dp_s = (
                f"{abs(p1 - p2):.0f} C"
                if (p1 is not None and p2 is not None and math.isfinite(p1) and math.isfinite(p2))
                else "--"
            )
            self._ops_abp_sum_lbl.text = (
                f"Avg: {eng.fmt_num(abp.get('avg'), 0)} C | "
                f"P: {eng.fmt_num(abp.get('p_avg'), 0)} | "
                f"M: {eng.fmt_num(abp.get('m_avg'), 0)} | "
                f"C: {eng.fmt_num(abp.get('c_avg'), 0)} | dP: {dp_s}"
            )

        # 4. Update all 52 result tiles + dynamic ABP slot unit counts
        for _sec_title, items in eng.BF52_RESULT_SECTIONS:
            for key, _label, unit, dec in items:
                vl = self.bf52_val_lbls.get(key)
                ul = self.bf52_unit_lbls.get(key)
                if vl is None:
                    continue
                val = vals.get(key)
                vl.text = eng.fmt_num(val, dec=dec)
                vl.color = rgba(self._color_for_bf52(key, val, p))
                if ul is not None:
                    if key == "r10":
                        ul.text = f"{cnt_m}/12 M"
                    elif key == "r11":
                        ul.text = f"{cnt_p}/2 P"
                    elif key == "r12":
                        ul.text = f"{cnt_c}/1 C"
                    else:
                        ul.text = unit

# --- Continued in Main 5/7 (indented methods inside BFMasterKivyApp) ---

    # ==========================================================================
    # MAIN 5/7: TAB 4 UI - BLT SIMULATOR, 8-LAYER HOPPER, PRESETS & A/B COMPARE
    # ==========================================================================
    def _build_tab4(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        self._blt_last_sig = None
        self._blt_status_badge = None
        self._blt_bridge_lbl = None
        self._blt_sl_preview_lbl = None
        self._blt_chart_meta_lbl = None
        self._blt_hopper_lbl = None
        self._blt_hopper_tw = None
        self._blt_summary_lbl = None
        self._blt_zone_cells = {}
        self._blt_rings_txt = None
        self._blt_cmp_lbl = None
        self._blt_btn_cmp = None
        self._blt_preset_spn = None
        self._blt_ab_delta_lbl = None
        self._tab4_jumps = {}

        # 0. Fixed Action & Quick-Jump Ribbon
        top_row = BgGrid(
            cols=4,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(36),
            padding=(dp(4), dp(3)),
            spacing=dp(4),
        )
        self._t4_top_row = top_row
        self._t4_top_items = [
            (FlatButton("RUN BLT", bg_hex=eng.C_GREEN,  font_sp=10.5, height_dp=30, on_press_cb=lambda: self._on_run_blt_pressed(switch_to_charts=False)), "pro"),
            (FlatButton("CHARTS",  bg_hex=eng.C_BLUE,   font_sp=10.5, height_dp=30, on_press_cb=self._open_blt_charts_tab),                                 "pro"),
            (FlatButton("HOPPER",  bg_hex=eng.C_SLATE,  font_sp=10.5, height_dp=30, on_press_cb=lambda: scroll_to_widget(self.tab4_scroll, self._tab4_jumps.get("hopper"))), "pro"),
            (FlatButton("PRESETS", bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=30, on_press_cb=lambda: scroll_to_widget(self.tab4_scroll, self._tab4_jumps.get("presets"))), "expert"),
        ]
        for w, _ in self._t4_top_items:
            top_row.add_widget(w)
        wrap.add_widget(top_row)

        self.tab4_scroll, parent = make_scroll_container()
        self._t4_parent = parent
        wrap.add_widget(self.tab4_scroll)

        # 1. Unified Read-Only Auto-Linked Inputs Strip (Zero Duplicate Entry)
        c_br = Card(
            "1. AUTO-LINKED FURNACE & CHARGE DATA",
            help_cb=lambda: self._show_card_help("t4_blt"),
            hint_text=eng.TAB_SIMPLE_GUIDES["blt"],
        )
        self._hint_cards.append(c_br)
        self._tab4_jumps["bridge"] = c_br
        self._blt_status_badge = BadgeLabel(
            "Pending", bg_hex=eng.C_WARN_BG, fg_hex=eng.C_WARN_FG, width_dp=84
        )
        c_br.header.add_widget(self._blt_status_badge)
        parent.add_widget(c_br)

        self._blt_bridge_lbl = WrapLabel(
            "WV -- | Throat -- | Rate -- | Blast -- | Coke/Fer --",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=50,
        )
        c_br.body.add_widget(self._blt_bridge_lbl)

        br_btns = GridLayout(cols=3, size_hint_y=None, height=dp(32), spacing=dp(4))
        br_btns.add_widget(
            FlatButton(
                "EDIT CHARGE", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=32,
                on_press_cb=lambda: self._switch_tab("burden"),
            )
        )
        br_btns.add_widget(
            FlatButton(
                "EDIT BLAST", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=32,
                on_press_cb=lambda: self._switch_tab("ops52"),
            )
        )
        br_btns.add_widget(
            FlatButton(
                "EDIT GEOM", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=32,
                on_press_cb=lambda: self._switch_tab("params"),
            )
        )
        c_br.body.add_widget(br_btns)

        # 2. Chute Mechanics, Stockline & Drift Controls
        c_ch = Card("2. CHUTE GEOMETRY, STOCKLINE & DRIFT")
        parent.add_widget(c_ch)

        ch_pairs = [
            ("Chute Len (m)",    self.blt_vars["chute_len"],      "chute_len"),
            ("Chute RPM",        self.blt_vars["chute_rpm"],      "chute_rpm"),
            ("Min Angle (deg)",  self.blt_vars["chute_min"],      "chute_min"),
            ("Max Angle (deg)",  self.blt_vars["chute_max"],      "chute_max"),
            ("Pivot-Zero SL(m)", self.blt_vars["pivot_zero"],     "pivot_zero"),
            ("Operating SL(m)",  self.blt_vars["op_stockline"],   "op_stockline"),
            ("Hold/Delay (min)", self.blt_vars["hold_delay_min"], "hold_delay_min"),
        ]
        g_ch, _ = self._make_kv_grid(ch_pairs, cols=4, halign="right")
        c_ch.body.add_widget(g_ch)

        self._blt_sl_preview_lbl = WrapLabel(
            "Pivot-SL: -- | Desc: -- | Drift: -- | BFG: --",
            fg_hex=eng.C_PURPLE, bg_hex="#F3E8FF",
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=38,
        )
        c_ch.body.add_widget(self._blt_sl_preview_lbl)

        # 3. Ring Charts & 8-Layer Receiving Hopper Stack
        c_hop = Card("3. RING CHARTS & RECEIVING HOPPER STACK (BOTTOM -> TOP)")
        self._tab4_jumps["hopper"] = c_hop
        parent.add_widget(c_hop)

        c_hop.body.add_widget(
            WrapLabel("Coke Rings (angle:rotations):", fg_hex=eng.C_TEXT, font_sp=11, bold=True, pad_x=2, pad_y=1, min_h=20)
        )
        ti_coke = StyledInput(multiline=True, height_dp=48, halign="left", font_sp=11.5)
        self.blt_vars["coke_chart"].bind_input(ti_coke)
        c_hop.body.add_widget(ti_coke)

        c_hop.body.add_widget(
            WrapLabel("Ferrous Rings (angle:rotations):", fg_hex=eng.C_TEXT, font_sp=11, bold=True, pad_x=2, pad_y=1, min_h=20)
        )
        ti_fer = StyledInput(multiline=True, height_dp=46, halign="left", font_sp=11.5)
        self.blt_vars["fer_chart"].bind_input(ti_fer)
        c_hop.body.add_widget(ti_fer)

        self._blt_chart_meta_lbl = WrapLabel(
            "Coke Rings: -- | Ferrous Rings: -- | Alpha/Beta: --",
            fg_hex=eng.C_SLATE, bg_hex=eng.C_ZEBRA,
            font_sp=10.5, pad_x=5, pad_y=3, min_h=24,
        )
        c_hop.body.add_widget(self._blt_chart_meta_lbl)

        # Bunker Discharge Mode
        bm_row = BgBox(
            orientation="horizontal", bg_hex=eng.C_ACCENT,
            size_hint_y=None, height=dp(38), padding=(dp(5), dp(3)), spacing=dp(4),
        )
        bm_row.add_widget(
            WrapLabel("Bunker Order:", fg_hex=eng.C_NAVY, font_sp=11, bold=True, size_hint_x=0.40, min_h=30)
        )
        spn_bunker = StyledSpinner(
            text=self.blt_vars["bunker_order"].get(),
            values=eng.BUNKER_ORDERS,
            height_dp=30,
            font_sp=11,
            size_hint_x=0.60,
        )
        self.blt_vars["bunker_order"].bind_spinner(spn_bunker)
        spn_bunker.bind(text=lambda _i, _t: self._on_bunker_mode_change())
        bm_row.add_widget(spn_bunker)
        c_hop.body.add_widget(bm_row)

        # Auto-Scale Checkbox
        chk_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30), spacing=dp(4))
        chk_sync = CheckBox(
            active=bool(self.blt_vars["sync_with_burden"].get()),
            size_hint=(None, None),
            size=(dp(30), dp(30)),
            color=rgba(eng.C_NAVY),
        )
        self.blt_vars["sync_with_burden"].bind_checkbox(chk_sync)
        chk_sync.bind(active=lambda _i, _v: self._on_bunker_mode_change())
        chk_row.add_widget(chk_sync)
        chk_row.add_widget(
            WrapLabel(
                "Auto-scale Custom Layers to Tab 1 Metallic kg",
                fg_hex=eng.C_TEXT, font_sp=10.5, pad_x=2, pad_y=2, min_h=28,
            )
        )
        c_hop.body.add_widget(chk_row)

        c_hop.body.add_widget(
            WrapLabel(
                "Hopper Layers (Bottom -> Top, e.g. S:4854, P:2210, O:1280):",
                fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, pad_y=1, min_h=20,
            )
        )
        ti_layers = StyledInput(multiline=True, height_dp=60, halign="left", font_sp=11.5)
        self.blt_vars["hopper_layers"].bind_input(ti_layers)
        self._blt_hopper_tw = ti_layers
        c_hop.body.add_widget(ti_layers)

        self._blt_hopper_lbl = WrapLabel(
            "Hopper: --",
            fg_hex=eng.C_BLUE, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=32,
        )
        c_hop.body.add_widget(self._blt_hopper_lbl)

        # Hopper Utility Buttons
        hu_row = GridLayout(cols=3, size_hint_y=None, height=dp(32), spacing=dp(4))
        hu_row.add_widget(
            FlatButton(
                "TAB1 MIX->8L", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=32,
                on_press_cb=self._build_hopper_from_tab1_mix,
            )
        )
        hu_row.add_widget(
            FlatButton(
                "SCALE TO kg", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=32,
                on_press_cb=self._scale_hopper_to_tab1_kg,
            )
        )
        hu_row.add_widget(
            FlatButton(
                "RESET 8-LAYER", bg_hex=eng.C_AMBER, font_sp=10.5, height_dp=32,
                on_press_cb=self._reset_default_8layer,
            )
        )
        c_hop.body.add_widget(hu_row)

        # Primary Run & Check Buttons
        act_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(38), spacing=dp(4))
        act_row.add_widget(
            FlatButton(
                "CALCULATE & VIEW BLT GRAPHS",
                bg_hex=eng.C_GREEN, font_sp=11, height_dp=38, size_hint_x=0.68,
                on_press_cb=lambda: self._on_run_blt_pressed(switch_to_charts=True),
            )
        )
        act_row.add_widget(
            FlatButton(
                "CHECK ONLY",
                bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=38, size_hint_x=0.32,
                on_press_cb=self._validate_blt_inputs_popup,
            )
        )
        c_hop.body.add_widget(act_row)

        # 4. Live 3-Cycle Simulation Summary & Zone Table
        c_res = Card("4. LIVE BLT RESULTS (3-CYCLE, DRIFT & ZONES)")
        self._tab4_jumps["results"] = c_res
        parent.add_widget(c_res)

        self._blt_summary_lbl = WrapLabel(
            "Press RUN BLT to execute 3-cycle Ergun gas & trajectory solver.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=50,
        )
        c_res.body.add_widget(self._blt_summary_lbl)

        # Compact 7-column Radial Zone Table
        z_tbl = GridLayout(
            cols=7, size_hint_y=None, spacing=dp(1),
            row_default_height=dp(26), row_force_default=True,
        )
        z_tbl.bind(minimum_height=z_tbl.setter("height"))
        for htxt in ("Zone", "C(t)", "F(t)", "O/C", "Pel%", "GasV", "Gas%"):
            z_tbl.add_widget(
                WrapLabel(
                    htxt, fg_hex="#FFFFFF", bg_hex=eng.C_SLATE,
                    font_sp=10, bold=True, halign="center", pad_x=1, pad_y=2, min_h=24,
                )
            )
        for ri, zname in enumerate(("Center", "Middle", "Wall")):
            row_bg = eng.C_CARD if ri % 2 == 0 else eng.C_ZEBRA
            z_tbl.add_widget(
                WrapLabel(
                    zname, fg_hex=eng.C_NAVY, bg_hex=row_bg,
                    font_sp=10, bold=True, halign="left", pad_x=3, pad_y=2, min_h=24,
                )
            )
            self._blt_zone_cells[zname] = {}
            for ckey in ("coke", "fer", "oc", "pel", "gv", "gp"):
                lbl = WrapLabel(
                    "--", fg_hex=eng.C_TEXT, bg_hex=row_bg,
                    font_sp=10, halign="center", pad_x=1, pad_y=2, min_h=24,
                )
                z_tbl.add_widget(lbl)
                self._blt_zone_cells[zname][ckey] = lbl
        c_res.body.add_widget(z_tbl)

        self._blt_ab_delta_lbl = WrapLabel(
            "A/B Delta: Off (select a preset below + CMP)",
            fg_hex=eng.C_MUTED, bg_hex=eng.C_ZEBRA,
            font_sp=10, pad_x=5, pad_y=3, min_h=24,
        )
        c_res.body.add_widget(self._blt_ab_delta_lbl)

        btn_asc_trim = FlatButton(
            "APPLY ASC TRIM TO OUTER FERROUS RING",
            bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=34,
            on_press_cb=self._apply_asc_trim_to_outer_ring,
        )
        c_res.body.add_widget(btn_asc_trim)

        self._blt_rings_txt = WrapLabel(
            "Ring landings will appear after BLT run.",
            fg_hex=eng.C_TEXT, bg_hex=eng.C_ZEBRA,
            font_sp=10, pad_x=5, pad_y=4, min_h=44, monospace=True,
        )
        c_res.body.add_widget(self._blt_rings_txt)
        self._t4_res_body = c_res.body
        self._t4_res_body_items = [
            (self._blt_summary_lbl,  "pro"),
            (z_tbl,                  "pro"),
            (self._blt_ab_delta_lbl, "expert"),
            (btn_asc_trim,           "pro"),
            (self._blt_rings_txt,    "pro"),
        ]

        # 5. Named BLT Presets & A/B Baseline Overlay
        c_pre = Card("5. BLT PRESETS & A/B COMPARE (FOR CHARTS 4-7)")
        self._tab4_jumps["presets"] = c_pre
        parent.add_widget(c_pre)

        c_pre.body.add_widget(
            WrapLabel(
                "Named presets save BLT ring/hopper setups for A/B compare. "
                "Use top SAVE DEF to save the entire app into one startup file.",
                fg_hex=eng.C_MUTED, font_sp=10, pad_x=2, pad_y=2, min_h=28,
            )
        )

        # Editable Preset Name Input + Saved Preset Picker Spinner
        p_row1 = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        p_row1.add_widget(
            WrapLabel("Name:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.20, min_h=30)
        )
        ti_pname = StyledInput(halign="left", height_dp=30, font_sp=11.5, size_hint_x=0.44, hint_text="e.g. 581m3_8L")
        self.preset_var.bind_input(ti_pname)
        p_row1.add_widget(ti_pname)

        self._blt_preset_spn = StyledSpinner(
            text="Pick Saved", values=(), height_dp=30, font_sp=10.5, size_hint_x=0.36
        )
        self._blt_preset_spn.bind(text=self._on_preset_spinner_pick)
        p_row1.add_widget(self._blt_preset_spn)
        c_pre.body.add_widget(p_row1)

        p_row2 = GridLayout(cols=4, size_hint_y=None, height=dp(34), spacing=dp(4))
        p_row2.add_widget(
            FlatButton("SAVE", bg_hex="#0F766E", font_sp=10.5, height_dp=34, on_press_cb=self.save_blt_preset_json)
        )
        p_row2.add_widget(
            FlatButton("LOAD", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=34, on_press_cb=self.load_blt_preset_json)
        )
        self._blt_btn_cmp = FlatButton(
            "CMP", bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=34, on_press_cb=self.toggle_compare_blt_preset
        )
        p_row2.add_widget(self._blt_btn_cmp)
        p_row2.add_widget(
            FlatButton("DEL", bg_hex=eng.C_RED, font_sp=10.5, height_dp=34, on_press_cb=self.delete_blt_preset_json)
        )
        c_pre.body.add_widget(p_row2)

        self._blt_cmp_lbl = WrapLabel(
            "A/B Compare: Off (pick preset + CMP)",
            fg_hex=eng.C_MUTED, bg_hex=eng.C_ZEBRA,
            font_sp=10, pad_x=5, pad_y=3, min_h=24,
        )
        c_pre.body.add_widget(self._blt_cmp_lbl)

        self._t4_parent_items = [
            (c_br,  "pro"),
            (c_ch,  "pro"),
            (c_hop, "pro"),
            (c_res, "pro"),
            (c_pre, "expert"),
        ]
        self._refresh_blt_preset_list()
        self._on_bunker_mode_change(trigger_recalc=False)

    # ------------------------------------------------------------------
    # Tab 4 Helpers, Hopper Utilities & ASC Drift Compensation
    # ------------------------------------------------------------------
    def _open_blt_charts_tab(self):
        self._switch_tab("charts")
        if hasattr(self, "_select_tab5_subtab"):
            self._select_tab5_subtab("charts")
        if hasattr(self, "show_chart"):
            self.show_chart(0 if self.current_chart >= eng.BLT_CHART_COUNT else self.current_chart)

    def _on_bunker_mode_change(self, trigger_recalc=True):
        is_custom = (self.blt_vars["bunker_order"].get().strip() == "Custom Layers")
        if self._blt_hopper_tw is not None:
            self._blt_hopper_tw.background_color = rgba(eng.C_INPUT if is_custom else "#E5E7EB")
        if trigger_recalc and not self._updating:
            self._schedule_recalc(0.08)

    def _blt_input_signature(self, cfg, burden_res):
        """Detect when any BLT-affecting input changed since the last 3-cycle run."""
        p = cfg["params"]
        bl = cfg["blast"]
        meta = cfg["meta"]
        blt = cfg["blt"]
        br = burden_res["bridge"]
        bs = br["blt_shares"]
        return (
            round(eng.safe_float(p.get("working_vol_m3")), 2),
            round(eng.safe_float(p.get("throat_dia_m")), 3),
            round(eng.safe_float(p.get("blt_round_flat_pct", 4.4)), 2),
            round(eng.safe_float(p.get("blt_round_cycle_pct", 3.1)), 2),
            round(eng.safe_float(meta.get("charge_rate_hr")), 3),
            round(eng.safe_float(bl.get("cold_blast_nm3hr")), 0),
            round(eng.safe_float(bl.get("bfg_ratio")), 3),
            round(eng.safe_float(bl.get("top_temp_c")), 1),
            round(eng.safe_float(bl.get("tgp_bar")), 3),
            round(br["coke_batch_t"], 3),
            round(br["fer_batch_t"], 3),
            round(bs["sinter_pct"], 2),
            round(bs["pellet_pct"], 2),
            round(bs["ore_pct"], 2),
            round(eng.safe_float(blt.get("chute_len")), 3),
            round(eng.safe_float(blt.get("chute_min")), 2),
            round(eng.safe_float(blt.get("chute_max")), 2),
            round(eng.safe_float(blt.get("chute_rpm")), 2),
            round(eng.safe_float(blt.get("pivot_zero")), 3),
            round(eng.safe_float(blt.get("op_stockline")), 3),
            round(eng.safe_float(blt.get("hold_delay_min")), 2),
            str(blt.get("coke_chart", "")).strip(),
            str(blt.get("fer_chart", "")).strip(),
            str(blt.get("bunker_order", "")).strip(),
            str(blt.get("hopper_layers", "")).strip(),
            bool(blt.get("sync_with_burden", True)),
        )

    def _build_hopper_from_tab1_mix(self):
        """Generate a balanced 8-layer (S-P-O-S-P-S-O-S) hopper stack from Tab 1 batch & mix."""
        cfg = self._collect_state()
        r = eng.compute_burden(cfg)
        br = r["bridge"]
        fer_kg = br["fer_batch_t"] * 1000.0
        if fer_kg <= 10.0:
            self.show_error("No Metallic Charge", "Tab 1 Metallic batch must be > 0 kg.")
            return
        bs = br["blt_shares"]
        s_kg = fer_kg * bs["sinter_pct"] / 100.0
        p_kg = fer_kg * bs["pellet_pct"] / 100.0
        o_kg = fer_kg * bs["ore_pct"] / 100.0

        s_each = (s_kg / 4.0) if s_kg >= 4.0 else 0.0
        p_each = (p_kg / 2.0) if p_kg >= 2.0 else 0.0
        o_each = (o_kg / 2.0) if o_kg >= 2.0 else 0.0

        pattern = []
        for tag, wt in (
            ("S", s_each), ("P", p_each), ("O", o_each), ("S", s_each),
            ("P", p_each), ("S", s_each), ("O", o_each), ("S", s_each),
        ):
            if wt >= 1.0:
                pattern.append([tag, int(round(wt))])

        if not pattern:
            self.show_error("Mix Error", "No Sinter, Pellet, or Iron Ore mass found in Tab 1.")
            return

        target_int = int(round(fer_kg))
        idx_max = max(range(len(pattern)), key=lambda i: pattern[i][1])
        pattern[idx_max][1] = max(1, pattern[idx_max][1] + (target_int - sum(w for _, w in pattern)))

        layer_str = ", ".join(f"{t}:{w}" for t, w in pattern)
        self._updating = True
        self.blt_vars["bunker_order"].set("Custom Layers", notify=False)
        self.blt_vars["hopper_layers"].set(layer_str, notify=False)
        self._updating = False
        self._on_bunker_mode_change(trigger_recalc=False)
        self.recalculate_all()
        self._set_status(f"Built {len(pattern)}-layer stack matching {target_int:,} kg Tab 1 mix", "#86EFAC", 3.0)

    def _scale_hopper_to_tab1_kg(self):
        """Scale existing custom hopper layer weights proportionally to Tab 1 Metallic kg."""
        cfg = self._collect_state()
        r = eng.compute_burden(cfg)
        target_kg = r["bridge"]["fer_batch_t"] * 1000.0
        if target_kg <= 10.0:
            self.show_error("No Metallic Charge", "Tab 1 Metallic batch must be > 0 kg.")
            return
        try:
            layers = eng.parse_hopper_layers(self.blt_vars["hopper_layers"].get())
        except Exception as exc:
            self.show_error("Hopper Format Error", str(exc))
            return

        tag_map = {"sinter": "S", "pellet": "P", "iron_ore": "O"}
        cur_kg = sum(kg for _, kg in layers)
        scale = target_kg / max(cur_kg, 1e-9)
        scaled = [[tag_map[k], max(1, int(round(kg * scale)))] for k, kg in layers]
        target_int = int(round(target_kg))
        idx_max = max(range(len(scaled)), key=lambda i: scaled[i][1])
        scaled[idx_max][1] = max(1, scaled[idx_max][1] + (target_int - sum(w for _, w in scaled)))

        self._updating = True
        self.blt_vars["bunker_order"].set("Custom Layers", notify=False)
        self.blt_vars["hopper_layers"].set(", ".join(f"{t}:{w}" for t, w in scaled), notify=False)
        self._updating = False
        self._on_bunker_mode_change(trigger_recalc=False)
        self.recalculate_all()
        self._set_status(f"Scaled hopper layers to {target_int:,} kg", "#86EFAC", 2.6)

    def _reset_default_8layer(self):
        self._updating = True
        self.blt_vars["bunker_order"].set(eng.DEFAULT_DATA["blt"]["bunker_order"], notify=False)
        self.blt_vars["hopper_layers"].set(eng.DEFAULT_DATA["blt"]["hopper_layers"], notify=False)
        self._updating = False
        self._on_bunker_mode_change(trigger_recalc=False)
        self.recalculate_all()
        self._set_status("Restored default 8-layer 26 t receiving hopper stack", "#86EFAC", 2.6)

    def _validate_blt_inputs_popup(self):
        cfg = self._collect_state()
        r = eng.compute_burden(cfg)
        try:
            f_cfg, coke_cfg, mix_cfg = eng.build_blt_configs_from_unified(cfg, r)
            self.show_info(
                "BLT Inputs Valid",
                f"Throat: {f_cfg['furnace_throat_dia']:.2f} m | Pivot-SL: {f_cfg['pivot_to_stockline']:.2f} m\n"
                f"Coke Rings: {len(coke_cfg['distribution_chart'])} | Ferrous Rings: {len(mix_cfg['distribution_chart'])}\n"
                f"Ferrous Batch: {mix_cfg['total_mass_kg']/1000:.2f} t ({mix_cfg['bunker_order']})\n"
                f"Auto Pellet Roll Index: {mix_cfg['pellet_roll_idx']:.2f}",
            )
        except Exception as exc:
            self.show_error("BLT Input Error", str(exc))

    def _apply_asc_trim_to_outer_ring(self):
        """1-click compensation updating outermost ferrous ring angle to hold target radius."""
        if self._blt_data is None:
            self.show_error("No BLT Run", "Run the BLT simulation first to compute ASC trim.")
            return
        di = self._blt_data["drift_info"]
        c_min = eng.safe_float(self.blt_vars["chute_min"].get(), 5.0)
        c_max = eng.safe_float(self.blt_vars["chute_max"].get(), 40.0)
        try:
            pairs = eng.parse_blt_chart(self.blt_vars["fer_chart"].get(), "Ferrous", c_min, c_max)
        except Exception as exc:
            self.show_error("Ferrous Chart Error", str(exc))
            return

        outer_idx = max(range(len(pairs)), key=lambda i: pairs[i][0])
        old_ang, old_rot = pairs[outer_idx]
        new_ang = round(max(c_min, min(c_max, float(di["asc_angle"]))), 1)
        if abs(new_ang - old_ang) < 0.05:
            self._set_status("Outer ring already matches ASC compensated angle", "#86EFAC", 2.6)
            return

        pairs[outer_idx] = (new_ang, old_rot)
        new_txt = ", ".join(f"{a:g}:{r:g}" for a, r in pairs)
        self._updating = True
        self.blt_vars["fer_chart"].set(new_txt, notify=False)
        self._updating = False
        self.run_blt_simulation(switch_to_charts=False)
        self._set_status(f"ASC trim applied: R{outer_idx+1} {old_ang:g} -> {new_ang:g} deg", "#C4B5FD", 3.4)

    # ------------------------------------------------------------------
    # BLT 3-Cycle Execution & Live Tab 4 UI Sync
    # ------------------------------------------------------------------
    def _on_run_blt_pressed(self, switch_to_charts=False):
        self._run_busy(
            "BLT 3-Cycle Solver",
            "Running 3-cycle trajectory & Ergun gas solver...",
            lambda: self.run_blt_simulation(switch_to_charts=switch_to_charts, silent=False),
        )

    def run_blt_simulation(self, switch_to_charts=False, silent=False):
        """Execute full 3-cycle BLT simulation directly from unified app state."""
        cfg = self._collect_state()
        burden_res = eng.compute_burden(cfg)
        self._last_cfg = cfg
        self._last_burden = burden_res

        sim_data, err = eng.run_blt_from_unified(cfg, burden_res)
        if err:
            self._blt_error = err
            if self._blt_status_badge is not None:
                self._blt_status_badge.set_badge("Input Err", eng.C_ERR_BG, eng.C_ERR_FG)
            if not silent:
                self.show_error("BLT Simulation Error", err)
            self._set_status(f"BLT error: {err[:48]}", "#FCA5A5", 4.0)
            return False

        self._blt_data = sim_data
        self._blt_error = None
        self._blt_last_sig = self._blt_input_signature(cfg, burden_res)

        bf52_res = eng.compute_bf52(cfg, burden_res)
        health = eng.compute_furnace_health(cfg, burden_res, bf52_res, blt_data=sim_data)
        self._last_bf52 = bf52_res
        self._last_health = health

        self._update_top_kpis(cfg, burden_res, bf52_res, health)
        self._update_tab1_ui(cfg, burden_res, bf52_res, sim_data)
        self._update_tab4_ui(cfg, burden_res, bf52_res, sim_data)
        if hasattr(self, "_update_tab5_ui"):
            self._update_tab5_ui(cfg, burden_res, bf52_res, health, sim_data)

        di = sim_data["drift_info"]
        msg = (
            f"BLT 3-cycle done | Ctr/Wal O/C "
            f"{eng.fmt_num(sim_data['zone_stats'][0]['oc'], 2)}/"
            f"{eng.fmt_num(sim_data['zone_stats'][2]['oc'], 2)} | "
            f"ASC {di['asc_trim']:+.1f}d"
        )
        self._set_status(msg, "#FCA5A5" if di.get("wall_hit") else "#86EFAC", 3.2)

        if switch_to_charts:
            self._open_blt_charts_tab()
        return True

    def _update_tab4_ui(self, cfg, r, _bf52_res, blt_data=None):
        """Update Tab 4 read-only bridge, live drift/hopper previews & BLT result tables."""
        p = cfg["params"]
        bl = cfg["blast"]
        meta = cfg["meta"]
        blt = cfg["blt"]
        br = r["bridge"]
        bs = br["blt_shares"]

        wv = eng.safe_float(p.get("working_vol_m3"))
        d_thr = eng.safe_float(p.get("throat_dia_m"))
        ch_hr = eng.safe_float(meta.get("charge_rate_hr"))
        bv = eng.safe_float(bl.get("cold_blast_nm3hr"))
        bfg_r = eng.safe_float(bl.get("bfg_ratio"), 1.35)
        t_top = eng.safe_float(bl.get("top_temp_c"), 160.0)
        p_top = eng.safe_float(bl.get("tgp_bar"), 1.2)
        coke_t = br["coke_batch_t"]
        fer_t = br["fer_batch_t"]

        if self._blt_status_badge is not None:
            cur_sig = self._blt_input_signature(cfg, r)
            if self._blt_error:
                self._blt_status_badge.set_badge("Error", eng.C_ERR_BG, eng.C_ERR_FG)
            elif blt_data is None:
                self._blt_status_badge.set_badge("Pending", eng.C_WARN_BG, eng.C_WARN_FG)
            elif self._blt_last_sig != cur_sig:
                self._blt_status_badge.set_badge("Re-run BLT", eng.C_WARN_BG, eng.C_WARN_FG)
            elif blt_data["drift_info"].get("wall_hit"):
                self._blt_status_badge.set_badge("WALL HIT!", eng.C_ERR_BG, eng.C_ERR_FG)
            else:
                self._blt_status_badge.set_badge("Synced", eng.C_OK_BG, eng.C_OK_FG)

        if self._blt_bridge_lbl is not None:
            self._blt_bridge_lbl.text = (
                f"WV: {wv:.0f} m3 | Throat: {d_thr:.2f} m | Rate: {ch_hr:.2f} ch/hr\n"
                f"Blast: {bv:,.0f} Nm3/h | BFG: {bv*bfg_r:,.0f} ({bfg_r:.2f}x) | "
                f"Top: {t_top:.0f} C, {p_top:.2f} bar\n"
                f"Coke: {coke_t:.2f} t | Ferrous: {fer_t:.2f} t "
                f"(S {bs['sinter_pct']:.0f}% / P {bs['pellet_pct']:.0f}% / O {bs['ore_pct']:.0f}%)"
            )

        if self._blt_sl_preview_lbl is not None:
            pz = eng.safe_float(blt.get("pivot_zero"), 2.3)
            op = eng.safe_float(blt.get("op_stockline"), 1.2)
            hold_m = eng.safe_float(blt.get("hold_delay_min"), 0.0)
            h_chg = eng.estimate_charge_height_m(
                d_thr, coke_t, fer_t,
                bs["sinter_pct"], bs["pellet_pct"], bs["ore_pct"],
            )
            desc_hr = ch_hr * h_chg
            desc_cm = desc_hr * 100.0 / 60.0
            drift_m = desc_hr * (hold_m / 60.0)
            t_k = max(200.0, t_top + 273.15)
            p_kpa = 101.325 + max(0.0, p_top) * 100.0
            q_act = (bv * bfg_r / 3600.0) * (t_k / 273.15) * (101.325 / p_kpa)
            area = math.pi * (d_thr ** 2) / 4.0 if d_thr > 0.0 else 1.0
            v_bfg = q_act / area
            self._blt_sl_preview_lbl.text = (
                f"Pivot-SL: {pz+op:.2f} m | Chg H: {h_chg:.2f} m | "
                f"Desc: {desc_cm:.1f} cm/m ({desc_hr:.2f} m/h)\n"
                f"Hold Drift ({hold_m:.0f}m): +{drift_m:.2f} m -> "
                f"SL {op+drift_m:.2f} m | Mean BFG: {v_bfg:.2f} m/s"
            )

        if self._blt_chart_meta_lbl is not None:
            c_min = eng.safe_float(blt.get("chute_min"), 5.0)
            c_max = eng.safe_float(blt.get("chute_max"), 40.0)
            try:
                c_pairs = eng.parse_blt_chart(blt.get("coke_chart", ""), "Coke", c_min, c_max)
                c_info = f"{len(c_pairs)}r ({sum(x[1] for x in c_pairs):g} rot)"
            except Exception:
                c_info = "ERR"
            try:
                f_pairs = eng.parse_blt_chart(blt.get("fer_chart", ""), "Ferrous", c_min, c_max)
                f_info = f"{len(f_pairs)}r ({sum(x[1] for x in f_pairs):g} rot)"
            except Exception:
                f_info = "ERR"
            c_mom = eng._parse_blt_ring_moment(blt.get("coke_chart", ""))
            f_mom = eng._parse_blt_ring_moment(blt.get("fer_chart", ""))
            ab = eng.safe_div(c_mom, f_mom)
            self._blt_chart_meta_lbl.text = f"Coke: {c_info} | Ferrous: {f_info} | Alpha/Beta: {eng.fmt_num(ab, 3)}"

        if self._blt_hopper_lbl is not None:
            mode = blt.get("bunker_order", "Custom Layers")
            if mode == "Custom Layers":
                try:
                    layers = eng.parse_hopper_layers(blt.get("hopper_layers", ""))
                    raw_kg, _, sh = eng.summarize_hopper_layers(layers)
                    roll = eng.auto_pellet_roll_index(sh["sinter"], sh["pellet"], sh["iron_ore"])
                    sync_note = (
                        f" -> Scaled to {fer_t:.2f} t"
                        if (bool(blt.get("sync_with_burden", True)) and fer_t > 0 and abs(raw_kg - fer_t * 1000.0) > 10.0)
                        else ""
                    )
                    self._blt_hopper_lbl.text = (
                        f"{len(layers)} Layers = {raw_kg/1000.0:.2f} t{sync_note} | "
                        f"S {sh['sinter']*100:.0f}% / P {sh['pellet']*100:.0f}% / O {sh['iron_ore']*100:.0f}% | "
                        f"AutoRoll: {roll:.2f}"
                    )
                    self._blt_hopper_lbl.set_colors(fg_hex=eng.C_BLUE, bg_hex=eng.C_ACCENT)
                except Exception as exc:
                    self._blt_hopper_lbl.text = f"Hopper error: {str(exc)[:66]}"
                    self._blt_hopper_lbl.set_colors(fg_hex=eng.C_ERR_FG, bg_hex=eng.C_ERR_BG)
            else:
                roll = eng.auto_pellet_roll_index(bs["sinter_pct"], bs["pellet_pct"], bs["ore_pct"])
                self._blt_hopper_lbl.text = (
                    f"Mode '{mode}' uses Tab 1 mix ({fer_t:.2f} t): "
                    f"S {bs['sinter_pct']:.0f}% / P {bs['pellet_pct']:.0f}% / O {bs['ore_pct']:.0f}% | "
                    f"AutoRoll: {roll:.2f}"
                )
                self._blt_hopper_lbl.set_colors(fg_hex=eng.C_BLUE, bg_hex=eng.C_ACCENT)

        if blt_data is None:
            return

        di = blt_data["drift_info"]
        coke = blt_data["coke_res"]
        fer = blt_data["fer_res"]
        if self._blt_summary_lbl is not None:
            w_txt = "WALL HIT!" if di.get("wall_hit") else "OK"
            self._blt_summary_lbl.text = (
                f"Mean O/C: {blt_data['mean_oc']:.2f} | "
                f"Coke Push: +{coke['coke_push_center_t']:.2f} t to Ctr | "
                f"Ret: {di['retention_hr']:.1f} hr\n"
                f"Drift ({di['drift_label']}): +{di['active_drift_m']:.2f} m | "
                f"Outer {di['angle']:.0f}d: {di['r_normal']:.2f}->{di['r_drift']:.2f} m [{w_txt}]\n"
                f"ASC Rec: {di['angle']:.1f}d -> {di['asc_angle']:.1f}d "
                f"(Trim {di['asc_trim']:+.1f} deg)"
            )
            self._blt_summary_lbl.set_colors(
                fg_hex=eng.C_ERR_FG if di.get("wall_hit") else eng.C_NAVY,
                bg_hex=eng.C_ERR_BG if di.get("wall_hit") else eng.C_ACCENT,
            )

        for zs in blt_data["zone_stats"]:
            cells = self._blt_zone_cells.get(zs["label"])
            if not cells:
                continue
            cells["coke"].text = f"{zs['coke_t']:.2f}"
            cells["fer"].text = f"{zs['fer_t']:.2f}"
            cells["oc"].text = f"{zs['oc']:.2f}" if math.isfinite(zs["oc"]) else "--"
            cells["pel"].text = f"{zs['pellet_pct']:.0f}%"
            cells["gv"].text = f"{zs['gas_vel']:.2f}"
            cells["gp"].text = f"{zs['gas_share_pct']:.0f}%"

        if self._blt_ab_delta_lbl is not None:
            if self._baseline_blt is not None:
                d_parts = []
                for zc, zb in zip(blt_data["zone_stats"], self._baseline_blt["zone_stats"]):
                    doc = (zc["oc"] - zb["oc"]) if (math.isfinite(zc["oc"]) and math.isfinite(zb["oc"])) else 0.0
                    dg = zc["gas_vel"] - zb["gas_vel"]
                    d_parts.append(f"{zc['label'][:3]} dO/C {doc:+.2f}, dV {dg:+.2f}")
                self._blt_ab_delta_lbl.text = f"A/B vs {self._baseline_name[:14]}: " + " | ".join(d_parts)
                self._blt_ab_delta_lbl.set_colors(fg_hex=eng.C_PURPLE, bg_hex="#F3E8FF")
            else:
                self._blt_ab_delta_lbl.text = "A/B Delta: Off (select a preset below + CMP)"
                self._blt_ab_delta_lbl.set_colors(fg_hex=eng.C_MUTED, bg_hex=eng.C_ZEBRA)

        if self._blt_rings_txt is not None:
            r_lines = [f"COKE ({coke['total_mass_kg']/1000:.2f}t): R# Ang  Rot  DropR  Wt(t)"]
            for rg in coke["rings"]:
                wl = "*" if rg["wall_hit"] else " "
                r_lines.append(
                    f"  R{rg['ring_no']:<2} {rg['angle']:4.0f}d {rg['rotations']:4.1f}  "
                    f"{rg['drop_radius']:4.2f}m{wl} {rg['mass_kg']/1000:4.2f}"
                )
            r_lines.append(f"FER  ({fer['total_mass_kg']/1000:.2f}t): R# Ang  DropR  S/P/O%      Wt")
            for rg in fer["rings"]:
                rs = rg["ring_shares"]
                spo = f"{rs['sinter']*100:.0f}/{rs['pellet']*100:.0f}/{rs['iron_ore']*100:.0f}"
                r_lines.append(
                    f"  R{rg['ring_no']:<2} {rg['angle']:4.0f}d {rg['drop_radius']:4.2f}m  "
                    f"{spo:<10} {rg['mass_kg']/1000:4.1f}"
                )
            self._blt_rings_txt.text = "\n".join(r_lines)

    # ------------------------------------------------------------------
    # Named BLT Presets & A/B Baseline Compare
    # ------------------------------------------------------------------
    def _on_preset_spinner_pick(self, _inst, txt):
        if txt and txt not in ("Pick Saved", "(None)"):
            self.preset_var.set(txt, notify=False)

    def _refresh_blt_preset_list(self, select_name=None):
        p_dir = eng.get_presets_dir()
        names = []
        try:
            for fname in sorted(os.listdir(p_dir)):
                if fname == eng.DEFAULT_CONFIG_FILENAME:
                    continue
                if fname.lower().endswith(".json"):
                    names.append(fname[:-5])
        except Exception:
            pass
        if self._blt_preset_spn is not None:
            self._blt_preset_spn.values = tuple(names) if names else ("(None)",)
            if select_name and select_name in names:
                self._blt_preset_spn.text = select_name
            elif names:
                self._blt_preset_spn.text = names[0]
            else:
                self._blt_preset_spn.text = "Pick Saved"
        if select_name:
            self.preset_var.set(select_name, notify=False)
        elif names and not self.preset_var.get().strip():
            self.preset_var.set(names[0], notify=False)

    def _build_blt_preset_payload(self, cfg, burden_res):
        br = burden_res["bridge"]
        bs = br["blt_shares"]
        return {
            "preset_type": "blt_v3",
            "version": 3,
            "blt": copy.deepcopy(cfg["blt"]),
            "snapshot": {
                "working_vol_m3": eng.safe_float(cfg["params"].get("working_vol_m3"), 581.0),
                "throat_dia_m": eng.safe_float(cfg["params"].get("throat_dia_m"), 5.20),
                "charge_rate_hr": eng.safe_float(cfg["meta"].get("charge_rate_hr"), 7.0),
                "cold_blast_nm3hr": eng.safe_float(cfg["blast"].get("cold_blast_nm3hr"), 130000.0),
                "bfg_ratio": eng.safe_float(cfg["blast"].get("bfg_ratio"), 1.35),
                "top_temp_c": eng.safe_float(cfg["blast"].get("top_temp_c"), 160.0),
                "tgp_bar": eng.safe_float(cfg["blast"].get("tgp_bar"), 1.20),
                "coke_batch_t": br["coke_batch_t"],
                "fer_batch_t": br["fer_batch_t"],
                "sinter_pct": bs["sinter_pct"],
                "pellet_pct": bs["pellet_pct"],
                "ore_pct": bs["ore_pct"],
            },
        }

    def _extract_blt_dict_from_payload(self, payload):
        """Support both unified v3 BLT presets and legacy blt.py v7 preset files."""
        out_blt = copy.deepcopy(eng.DEFAULT_DATA["blt"])
        snap = {}
        if isinstance(payload.get("blt"), dict):
            for k, v in payload["blt"].items():
                if k in out_blt:
                    out_blt[k] = v
            if isinstance(payload.get("snapshot"), dict):
                snap = dict(payload["snapshot"])
        elif isinstance(payload.get("fields"), dict):
            raw_f = payload["fields"]
            if "stockline" in raw_f and "pivot_zero" not in raw_f:
                old_sl = eng.safe_float(raw_f["stockline"], 3.5)
                out_blt["pivot_zero"] = 2.3
                out_blt["op_stockline"] = round(max(0.0, old_sl - 2.3), 2)
            for k in (
                "chute_len", "chute_min", "chute_max", "chute_rpm",
                "pivot_zero", "op_stockline", "hold_delay_min",
                "coke_chart", "fer_chart", "bunker_order", "hopper_layers",
            ):
                if k in raw_f:
                    out_blt[k] = raw_f[k]
            snap = {
                "working_vol_m3": eng.safe_float(raw_f.get("work_vol"), 581.0),
                "throat_dia_m": eng.safe_float(raw_f.get("throat_dia"), 5.20),
                "charge_rate_hr": eng.safe_float(raw_f.get("charges_per_hr"), 6.0),
                "cold_blast_nm3hr": eng.safe_float(raw_f.get("blast_vol"), 130000.0),
                "bfg_ratio": eng.safe_float(raw_f.get("bfg_ratio"), 1.35),
                "top_temp_c": eng.safe_float(raw_f.get("top_temp"), 160.0),
                "tgp_bar": eng.safe_float(raw_f.get("top_press"), 1.50),
                "coke_batch_t": eng.safe_float(raw_f.get("coke_qty"), 6.20),
                "fer_batch_t": eng.safe_float(raw_f.get("fer_qty"), 26.00),
                "sinter_pct": eng.safe_float(raw_f.get("sinter_pct"), 75.0),
                "pellet_pct": eng.safe_float(raw_f.get("pellet_pct"), 17.0),
                "ore_pct": eng.safe_float(raw_f.get("ore_pct"), 8.0),
            }
        else:
            raise ValueError("Unrecognized preset JSON structure.")
        if out_blt.get("bunker_order") not in eng.BUNKER_ORDERS:
            out_blt["bunker_order"] = "Custom Layers"
        return out_blt, snap

    def save_blt_preset_json(self):
        name = eng.sanitize_name(self.preset_var.get())
        if not name:
            self.show_error("Preset Name", "Enter a preset name (e.g. 581m3_8layer).")
            return
        cfg = self._collect_state()
        r = eng.compute_burden(cfg)
        try:
            eng.build_blt_configs_from_unified(cfg, r)
            payload = self._build_blt_preset_payload(cfg, r)
            p_dir = eng.get_presets_dir()
            path = os.path.join(p_dir, f"{name}.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
            self._refresh_blt_preset_list(select_name=name)
            self._set_status(f"Saved BLT preset: {name}.json", "#86EFAC", 2.8)
            self.show_info("Preset Saved", f"Saved '{name}.json' to:\n{p_dir}")
        except Exception as exc:
            self.show_error("Save Preset Error", str(exc))

    def load_blt_preset_json(self):
        name = eng.sanitize_name(self.preset_var.get())
        if not name:
            self.show_error("Load Preset", "Select or type a saved preset name.")
            return
        path = os.path.join(eng.get_presets_dir(), f"{name}.json")
        if not os.path.exists(path):
            self.show_error("Not Found", f"Preset '{name}.json' not found.")
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                payload = json.load(fh)
            blt_dict, _ = self._extract_blt_dict_from_payload(payload)
            self._updating = True
            for k, v in blt_dict.items():
                if k in self.blt_vars:
                    self.blt_vars[k].set(bool(v) if k == "sync_with_burden" else str(v), notify=False)
            self._updating = False
            self._on_bunker_mode_change(trigger_recalc=False)
            self.run_blt_simulation(switch_to_charts=False)
            self._set_status(f"Loaded BLT preset: {name}", "#86EFAC", 2.8)
        except Exception as exc:
            self.show_error("Load Preset Error", str(exc))

    def toggle_compare_blt_preset(self):
        """Load selected preset as A/B Baseline overlay on BLT charts 4-7 (or clear)."""
        name = eng.sanitize_name(self.preset_var.get())
        if self._baseline_blt is not None and (not name or name == self._baseline_name):
            self._baseline_blt = None
            self._baseline_name = ""
            if self._blt_btn_cmp is not None:
                self._blt_btn_cmp.set_style(bg_hex=eng.C_PURPLE, text="CMP")
            if self._blt_cmp_lbl is not None:
                self._blt_cmp_lbl.text = "A/B Compare: Off (pick preset + CMP)"
                self._blt_cmp_lbl.set_colors(fg_hex=eng.C_MUTED, bg_hex=eng.C_ZEBRA)
            self.recalculate_all()
            return

        if not name:
            self.show_error("Compare", "Select a saved BLT preset to compare.")
            return
        path = os.path.join(eng.get_presets_dir(), f"{name}.json")
        if not os.path.exists(path):
            self.show_error("Not Found", f"Save preset '{name}' first before comparing.")
            return

        try:
            with open(path, "r", encoding="utf-8") as fh:
                payload = json.load(fh)
            blt_dict, snap = self._extract_blt_dict_from_payload(payload)
            cfg_base = copy.deepcopy(self._collect_state())
            cfg_base["blt"].update(blt_dict)
            if snap:
                cfg_base["params"]["working_vol_m3"] = snap.get("working_vol_m3", cfg_base["params"]["working_vol_m3"])
                cfg_base["params"]["throat_dia_m"] = snap.get("throat_dia_m", cfg_base["params"]["throat_dia_m"])
                cfg_base["meta"]["charge_rate_hr"] = snap.get("charge_rate_hr", cfg_base["meta"]["charge_rate_hr"])
                cfg_base["blast"]["cold_blast_nm3hr"] = snap.get("cold_blast_nm3hr", cfg_base["blast"]["cold_blast_nm3hr"])
                cfg_base["blast"]["bfg_ratio"] = snap.get("bfg_ratio", cfg_base["blast"]["bfg_ratio"])
                cfg_base["blast"]["top_temp_c"] = snap.get("top_temp_c", cfg_base["blast"]["top_temp_c"])
                cfg_base["blast"]["tgp_bar"] = snap.get("tgp_bar", cfg_base["blast"]["tgp_bar"])
                if snap.get("fer_batch_t", 0.0) > 0.0:
                    cfg_base["meta"]["total_metallic_kg"] = snap["fer_batch_t"] * 1000.0
                if snap.get("coke_batch_t", 0.0) > 0.0:
                    cfg_base["meta"]["coke_mode"] = "By %"
                    cfg_base["meta"]["total_met_coke_kg"] = snap["coke_batch_t"] * 1000.0
                cfg_base["metallic_mix"]["Sinter"] = snap.get("sinter_pct", cfg_base["metallic_mix"]["Sinter"])
                cfg_base["metallic_mix"]["Pellet"] = snap.get("pellet_pct", cfg_base["metallic_mix"]["Pellet"])
                cfg_base["metallic_mix"]["Iron Ore"] = snap.get("ore_pct", cfg_base["metallic_mix"]["Iron Ore"])
                cfg_base["metallic_mix"]["Manganese"] = 0.0
                cfg_base["metallic_mix"]["DRI"] = 0.0
                cfg_base["blt"]["sync_with_burden"] = False if blt_dict.get("bunker_order") == "Custom Layers" else True

            r_base = eng.compute_burden(cfg_base)
            f_cfg, coke_cfg, mix_cfg = eng.build_blt_configs_from_unified(cfg_base, r_base)
            if snap and snap.get("coke_batch_t", 0.0) > 0.0:
                coke_dump_s = (sum(r for _, r in coke_cfg["distribution_chart"]) / f_cfg["chute_rpm"]) * 60.0
                coke_cfg["material_flow_rate"] = (snap["coke_batch_t"] * 1000.0) / max(coke_dump_s, 1e-6)

            self._baseline_blt = eng.run_full_blt_simulation(f_cfg, coke_cfg, mix_cfg)
            self._baseline_name = name
            if self._blt_btn_cmp is not None:
                self._blt_btn_cmp.set_style(bg_hex="#475569", text="CLR")
            if self._blt_cmp_lbl is not None:
                self._blt_cmp_lbl.text = f"A/B Base: {name} (dashed overlay) | tap CLR to stop"
                self._blt_cmp_lbl.set_colors(fg_hex=eng.C_PURPLE, bg_hex="#F3E8FF")
            self.recalculate_all()
            self._open_blt_charts_tab()
            if hasattr(self, "show_chart"):
                self.show_chart(5)
            self._set_status(f"A/B Compare active vs '{name}'", "#C4B5FD", 3.0)
        except Exception as exc:
            self.show_error("Compare Error", str(exc))

    def delete_blt_preset_json(self):
        name = eng.sanitize_name(self.preset_var.get())
        if not name:
            return
        path = os.path.join(eng.get_presets_dir(), f"{name}.json")
        if not os.path.exists(path):
            self.show_error("Not Found", f"Preset '{name}.json' does not exist.")
            return

        def _do_delete():
            try:
                os.remove(path)
                if name == self._baseline_name:
                    self._baseline_blt = None
                    self._baseline_name = ""
                    if self._blt_btn_cmp is not None:
                        self._blt_btn_cmp.set_style(bg_hex=eng.C_PURPLE, text="CMP")
                    if self._blt_cmp_lbl is not None:
                        self._blt_cmp_lbl.text = "A/B Compare: Off (pick preset + CMP)"
                        self._blt_cmp_lbl.set_colors(fg_hex=eng.C_MUTED, bg_hex=eng.C_ZEBRA)
                self.preset_var.set("", notify=False)
                self._refresh_blt_preset_list()
                self.recalculate_all()
                self._set_status(f"Deleted preset '{name}.json'", "#CBD5E1", 2.4)
            except Exception as exc:
                self.show_error("Delete Error", str(exc))

        self.show_confirm("Delete Preset", f"Delete saved preset '{name}.json'?", _do_delete)

# --- Continued in Main 6/7 (indented methods inside BFMasterKivyApp) ---

    # ==========================================================================
    # MAIN 6/7: TAB 5 UI - 15 CHARTS, HEALTH ADVISOR, WHAT-IF & SHIFT REPORT
    # ==========================================================================
    def _build_tab5(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        self._chart_dirty = True
        self._tab5_active = "charts"
        self._tab5_sub_btns = {}
        self._wi_ev = None
        self._wi_resetting = False
        self._wi_sliders = {}
        self._wi_delta_lbls = {}
        self._wi_metric_cells = {}
        self._wi_note_lbl = None
        self._wi_last_sim_cfg = None
        self._adv_score_box = None
        self._adv_score_lbl = None
        self._adv_grade_lbl = None
        self._adv_counts_lbl = None
        self._adv_actions_lbl = None
        self._adv_rows = []
        self._rpt_meta_lbl = None
        self._rpt_lbl = None
        self.chart_img = None
        self.lbl_chart_title = None

        # Sub-Tab Ribbon (Crisp White Ribbon + Outlined Pills + Cobalt Active State)
        sub_bar = BgGrid(
            cols=4,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(36),
            padding=(dp(3), dp(3)),
            spacing=dp(3),
        )
        self._t5_sub_bar = sub_bar
        self._t5_sub_items = []
        for sid, title, req_tier in (
            ("charts",  "15 Charts", "basic"),
            ("advisor", "Advisor",   "pro"),
            ("whatif",  "What-If",   "pro"),
            ("report",  "Report",    "basic"),
        ):
            btn = FlatButton(
                title, bg_hex=eng.C_PILL_BG, fg_hex=eng.C_NAVY, border_hex=eng.C_PILL_BD, font_sp=10.5, height_dp=30,
                on_press_cb=lambda k=sid: self._select_tab5_subtab(k),
            )
            sub_bar.add_widget(btn)
            self._tab5_sub_btns[sid] = btn
            self._t5_sub_items.append((btn, req_tier))
        wrap.add_widget(sub_bar)

        self.tab5_sm = ScreenManager(transition=NoTransition())
        self.tab5_screens = {}
        for sid in ("charts", "advisor", "whatif", "report"):
            scr = Screen(name=sid)
            self.tab5_sm.add_widget(scr)
            self.tab5_screens[sid] = scr
        wrap.add_widget(self.tab5_sm)

        self._build_tab5_charts(self.tab5_screens["charts"])
        self._build_tab5_advisor(self.tab5_screens["advisor"])
        self._build_tab5_whatif(self.tab5_screens["whatif"])
        self._build_tab5_report(self.tab5_screens["report"])

        self._select_tab5_subtab("charts", render_now=False)

    def _select_tab5_subtab(self, sub_id, render_now=True):
        if sub_id not in eng.UI_MODE_META[self.ui_mode]["tab5_subs"]:
            sub_id = "charts"
        self._tab5_active = sub_id
        self.tab5_sm.current = sub_id
        for sid, btn in self._tab5_sub_btns.items():
            if sid == sub_id:
                btn.set_style(bg_hex=eng.C_BLUE, fg_hex="#FFFFFF", border_hex="#1E40AF")
            else:
                btn.set_style(bg_hex=eng.C_PILL_BG, fg_hex=eng.C_NAVY, border_hex=eng.C_PILL_BD)

        if not render_now:
            return
        if sub_id == "charts" and self._chart_dirty:
            self._render_current_chart()
        elif sub_id == "whatif":
            self._run_what_if_update()
        elif sub_id == "report":
            self._refresh_shift_report_text()

    def _on_enter_charts_tab(self):
        if self._tab5_active == "charts" and self._chart_dirty:
            self._render_current_chart()
        elif self._tab5_active == "whatif":
            self._run_what_if_update()
        elif self._tab5_active == "report":
            self._refresh_shift_report_text()

    # ------------------------------------------------------------------
    # Sub-Tab A: Unified 12-Chart Viewer (Headless Agg -> Kivy Image)
    # ------------------------------------------------------------------
    def _build_tab5_charts(self, screen):
        box = BgBox(orientation="vertical", bg_hex=eng.C_BG, padding=(dp(3), dp(3)), spacing=dp(3))
        screen.add_widget(box)
        self._add_tab_guide_strip(box, "charts")

        # Prev / Title / Next Ribbon (Soft Cobalt Banner + Crisp Border)
        nav1 = BgBox(
            orientation="horizontal", bg_hex="#DBEAFE", border_hex="#60A5FA", radius_dp=8,
            size_hint_y=None, height=dp(36), padding=(dp(3), dp(3)), spacing=dp(4),
        )
        nav1.add_widget(
            FlatButton(
                "<", bg_hex=eng.C_BLUE, font_sp=13, height_dp=30,
                size_hint_x=None, width=dp(42),
                on_press_cb=lambda: self.switch_chart(-1),
            )
        )
        self.lbl_chart_title = Label(
            text=eng.CHART_NAMES[0],
            color=rgba("#1E3A8A"),
            font_size=sp(11.5),
            bold=True,
            halign="center",
            valign="middle",
        )
        self.lbl_chart_title.bind(size=lambda i, s: setattr(i, "text_size", s))
        nav1.add_widget(self.lbl_chart_title)
        nav1.add_widget(
            FlatButton(
                ">", bg_hex=eng.C_BLUE, font_sp=13, height_dp=30,
                size_hint_x=None, width=dp(42),
                on_press_cb=lambda: self.switch_chart(1),
            )
        )
        box.add_widget(nav1)

        # Dynamic Chart Selector Grid (2 in Basic, 9 in Pro, 15 in Expert)
        nav2 = GridLayout(
            cols=5, size_hint_y=None, height=dp(88), spacing=dp(2)
        )
        self._t5_chart_grid = nav2
        self.chart_buttons = []
        for i, short_lbl in enumerate(eng.CHART_SHORT):
            is_blt = i < eng.BLT_CHART_COUNT
            base_bg = "#E0F2FE" if is_blt else "#F3E8FF"
            base_fg = "#0C4A6E" if is_blt else "#5B21B6"
            base_bd = "#7DD3FC" if is_blt else "#C4B5FD"
            btn = FlatButton(
                short_lbl, bg_hex=base_bg, fg_hex=base_fg, border_hex=base_bd, font_sp=9.5, height_dp=28,
                on_press_cb=lambda idx=i: self.show_chart(idx),
            )
            nav2.add_widget(btn)
            self.chart_buttons.append(btn)
        box.add_widget(nav2)

        self._t5_legend_lbl = WrapLabel(
            "Blue: BLT Physics (1-10)  |  Purple: Process & Shift Trend (11-15)",
            fg_hex=eng.C_MUTED, font_sp=9.5, halign="center", pad_x=2, pad_y=1, min_h=16,
        )
        box.add_widget(self._t5_legend_lbl)

        # Rendered Matplotlib PNG Image Host
        img_host = BgBox(
            orientation="vertical", bg_hex=eng.C_CARD, border_hex="#94A3B8",
            padding=dp(2),
        )
        self.chart_img = KivyImage(allow_stretch=True, keep_ratio=True)
        img_host.add_widget(self.chart_img)
        box.add_widget(img_host)

        # Bottom Export, Log & Live BLT Re-Run Bar (Tiered)
        exp_bar = GridLayout(cols=4, size_hint_y=None, height=dp(36), spacing=dp(3))
        self._t5_exp_bar = exp_bar
        # tuples: (widget, min_tier, only_basic)
        self._t5_exp_items = [
            (FlatButton("BURDEN PDF", bg_hex=eng.C_BLUE,   font_sp=9.8, height_dp=36, on_press_cb=self.on_export_burden_pdf), "basic", True),
            (FlatButton("SAVE .TXT",  bg_hex=eng.C_SLATE,  font_sp=9.8, height_dp=36, on_press_cb=self.on_export_report_txt), "basic", True),
            (FlatButton("SHIFT PDF",  bg_hex=eng.C_PURPLE, font_sp=9.8, height_dp=36, on_press_cb=self.on_export_master_pdf), "pro",    False),
            (FlatButton("15 PNGs",    bg_hex=eng.C_BLUE,   font_sp=9.8, height_dp=36, on_press_cb=self.on_export_all_pngs),   "expert", False),
            (FlatButton("LOG SHIFT",  bg_hex="#0F766E",    font_sp=9.8, height_dp=36, on_press_cb=self.on_log_shift_snapshot), "pro",   False),
            (FlatButton("RE-RUN BLT", bg_hex=eng.C_GREEN,  font_sp=9.8, height_dp=36, on_press_cb=lambda: self._on_run_blt_pressed(switch_to_charts=False)), "pro", False),
        ]
        box.add_widget(exp_bar)

        self._style_chart_buttons(0)

    def _style_chart_buttons(self, active_idx):
        for i, btn in enumerate(self.chart_buttons):
            is_blt = i < eng.BLT_CHART_COUNT
            if i == active_idx:
                btn.set_style(
                    bg_hex=eng.C_BLUE if is_blt else eng.C_PURPLE,
                    fg_hex="#FFFFFF",
                    border_hex="#1E40AF" if is_blt else "#4C1D95",
                )
            else:
                btn.set_style(
                    bg_hex="#E0F2FE" if is_blt else "#F3E8FF",
                    fg_hex="#0C4A6E" if is_blt else "#5B21B6",
                    border_hex="#7DD3FC" if is_blt else "#C4B5FD",
                )

    def switch_chart(self, delta):
        allowed = self._allowed_charts or list(range(len(eng.CHART_NAMES)))
        pos = allowed.index(self.current_chart) if self.current_chart in allowed else 0
        self.show_chart(allowed[(pos + delta) % len(allowed)])

    def show_chart(self, idx):
        idx = int(idx) % len(eng.CHART_NAMES)
        if self._allowed_charts and idx not in self._allowed_charts:
            idx = self._allowed_charts[0]
        self.current_chart = idx
        if self.lbl_chart_title is not None:
            self.lbl_chart_title.text = eng.CHART_NAMES[idx]
        self._style_chart_buttons(idx)
        self._chart_dirty = True
        self._render_current_chart()

    def _render_current_chart(self):
        if self.chart_img is None:
            return
        if self._last_cfg is None or self._last_burden is None or self._last_bf52 is None:
            return
        try:
            png_bytes = eng.render_chart_png_bytes(
                self.current_chart,
                self._last_cfg,
                self._last_burden,
                self._last_bf52,
                blt_data=self._blt_data,
                base_blt=self._baseline_blt,
                base_name=self._baseline_name,
                figsize=(5.0, 4.35),
                dpi=135,
            )
            tex = CoreImage(io.BytesIO(png_bytes), ext="png").texture
            self.chart_img.texture = tex
            self.chart_img.canvas.ask_update()
            self._chart_dirty = False
        except Exception as exc:
            self._set_status(f"Chart draw error: {str(exc)[:42]}", "#FCA5A5", 3.0)

    # ------------------------------------------------------------------
    # Sub-Tab B: 0-100 Furnace Health Score & 14-Rule Shift Advisor
    # ------------------------------------------------------------------
    def _build_tab5_advisor(self, screen):
        self.tab5_advisor_scroll, parent = make_scroll_container()
        screen.add_widget(self.tab5_advisor_scroll)

        # 1. Score Banner Card
        c_sc = Card("1. LIVE FURNACE HEALTH SCORE (14 RULES)", header_bg=eng.C_NAVY)
        parent.add_widget(c_sc)

        banner = BgBox(
            orientation="vertical", bg_hex=eng.C_OK_BG, border_hex="#94A3B8",
            size_hint_y=None, padding=(dp(8), dp(6)), spacing=dp(3),
        )
        banner.bind(minimum_height=banner.setter("height"))
        self._adv_score_box = banner

        top_sc = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34))
        self._adv_score_lbl = Label(
            text="-- / 100", color=rgba(eng.C_OK_FG), font_size=sp(20), bold=True,
            halign="left", valign="middle",
        )
        self._adv_score_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        self._adv_grade_lbl = Label(
            text="READY", color=rgba(eng.C_OK_FG), font_size=sp(12.5), bold=True,
            halign="right", valign="middle",
        )
        self._adv_grade_lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        top_sc.add_widget(self._adv_score_lbl)
        top_sc.add_widget(self._adv_grade_lbl)
        banner.add_widget(top_sc)

        self._adv_counts_lbl = WrapLabel(
            "OK: --  |  WARN: --  |  CRIT: --  |  N/A: --",
            fg_hex=eng.C_TEXT, font_sp=11, bold=True, pad_x=2, pad_y=2, min_h=22,
        )
        banner.add_widget(self._adv_counts_lbl)
        c_sc.body.add_widget(banner)

        qa_row = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        qa_row.add_widget(
            FlatButton(
                "OPEN FLUX ADVISOR", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=34,
                on_press_cb=self._jump_to_flux_from_advisor,
            )
        )
        qa_row.add_widget(
            FlatButton(
                "OPEN BLT & DRIFT", bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=34,
                on_press_cb=lambda: self._switch_tab("blt"),
            )
        )
        c_sc.body.add_widget(qa_row)

        # 2. Priority Shift Actions
        c_act = Card("2. PRIORITY SHIFT ACTIONS")
        parent.add_widget(c_act)
        self._adv_actions_lbl = WrapLabel(
            "Calculating live cross-engine recommendations...",
            fg_hex=eng.C_TEXT, bg_hex=eng.C_ZEBRA,
            font_sp=11, pad_x=6, pad_y=6, min_h=44,
        )
        c_act.body.add_widget(self._adv_actions_lbl)

        # 3. Fixed 14-Rule Audit Table
        c_aud = Card("3. CROSS-ENGINE AUDIT MATRIX (14 CHECKS)")
        parent.add_widget(c_aud)

        hdr_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24), spacing=dp(1))
        for txt, sx, al in (
            ("ST", 0.14, "center"),
            ("Check", 0.36, "left"),
            ("Live Val", 0.27, "right"),
            ("Target", 0.23, "right"),
        ):
            hdr_row.add_widget(
                WrapLabel(
                    txt, fg_hex="#FFFFFF", bg_hex=eng.C_SLATE,
                    font_sp=9.5, bold=True, halign=al, size_hint_x=sx, pad_x=2, pad_y=2, min_h=24,
                )
            )
        c_aud.body.add_widget(hdr_row)

        self._adv_rows = []
        for idx in range(14):
            rbg = eng.C_CARD if idx % 2 == 0 else eng.C_ZEBRA
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(28), spacing=dp(1))
            l_st = WrapLabel("--", fg_hex=eng.C_MUTED, bg_hex=rbg, font_sp=9.5, bold=True, halign="center", size_hint_x=0.14, pad_x=1, pad_y=2, min_h=26)
            l_nm = WrapLabel("--", fg_hex=eng.C_TEXT,  bg_hex=rbg, font_sp=9.5, halign="left",   size_hint_x=0.36, pad_x=2, pad_y=2, min_h=26)
            l_vl = WrapLabel("--", fg_hex=eng.C_NAVY,  bg_hex=rbg, font_sp=9.5, bold=True, halign="right", size_hint_x=0.27, pad_x=2, pad_y=2, min_h=26)
            l_tg = WrapLabel("--", fg_hex=eng.C_MUTED, bg_hex=rbg, font_sp=9.0, halign="right", size_hint_x=0.23, pad_x=2, pad_y=2, min_h=26)
            row.add_widget(l_st)
            row.add_widget(l_nm)
            row.add_widget(l_vl)
            row.add_widget(l_tg)
            c_aud.body.add_widget(row)
            self._adv_rows.append((l_st, l_nm, l_vl, l_tg))

    def _jump_to_flux_from_advisor(self):
        self._switch_tab("burden")
        Clock.schedule_once(
            lambda _dt: scroll_to_widget(self.tab1_scroll, self.jump_targets.get("flux_adv")),
            0.05,
        )

    # ------------------------------------------------------------------
    # Sub-Tab C: Interactive What-If Sensitivity Sliders
    # ------------------------------------------------------------------
    def _build_tab5_whatif(self, screen):
        self.tab5_whatif_scroll, parent = make_scroll_container()
        screen.add_widget(self.tab5_whatif_scroll)

        c_sl = Card("1. LIVE WHAT-IF SENSITIVITY SLIDERS")
        parent.add_widget(c_sl)

        slider_specs = [
            ("pci_rate_delta",   "PCI Rate (kg/tHM)",     -50.0,   50.0,   2.0,   "{:+.0f} kg/t"),
            ("hbt_c_delta",      "Hot Blast Temp (C)",    -100.0,  100.0,  5.0,   "{:+.0f} C"),
            ("o2_flow_delta",    "O2 Flow (Nm3/hr)",      -3000.0, 3000.0, 100.0, "{:+.0f} Nm3/h"),
            ("steam_tph_delta",  "Steam Inject (t/hr)",   -2.0,    2.0,    0.1,   "{:+.1f} t/h"),
            ("sinter_pct_delta", "Sinter Share (%)",      -15.0,   15.0,   1.0,   "{:+.0f} %"),
            ("coke_kg_delta",    "Met Coke Batch (kg)",   -600.0,  600.0,  25.0,  "{:+.0f} kg"),
        ]
        self._wi_fmt_map = {}

        for key, label, vmin, vmax, step, fmt_s in slider_specs:
            self._wi_fmt_map[key] = fmt_s
            hdr = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22))
            hdr.add_widget(
                WrapLabel(label, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.64, pad_x=2, pad_y=1, min_h=20)
            )
            dlbl = WrapLabel(
                fmt_s.format(0.0), fg_hex=eng.C_BLUE, font_sp=10.5, bold=True,
                halign="right", size_hint_x=0.36, pad_x=2, pad_y=1, min_h=20,
            )
            hdr.add_widget(dlbl)
            c_sl.body.add_widget(hdr)

            sld = Slider(
                min=vmin, max=vmax, value=0.0, step=step,
                size_hint_y=None, height=dp(30),
                value_track=True, value_track_color=rgba(eng.C_BLUE),
            )
            sld.bind(value=lambda _inst, val, k=key: self._on_what_if_slider(k, val))
            c_sl.body.add_widget(sld)
            self._wi_sliders[key] = sld
            self._wi_delta_lbls[key] = dlbl

        wi_btns = GridLayout(cols=2, size_hint_y=None, height=dp(36), spacing=dp(4))
        wi_btns.add_widget(
            FlatButton(
                "RESET SLIDERS", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=36,
                on_press_cb=self._reset_what_if_sliders,
            )
        )
        wi_btns.add_widget(
            FlatButton(
                "APPLY TO LIVE BURDEN", bg_hex=eng.C_GREEN, font_sp=10.5, height_dp=36,
                on_press_cb=self._apply_what_if_to_live,
            )
        )
        c_sl.body.add_widget(wi_btns)

        # 2. Scenario Impact Table
        c_imp = Card("2. SCENARIO IMPACT PREVIEW (BASE -> NEW | DELTA)")
        parent.add_widget(c_imp)

        self._wi_note_lbl = WrapLabel(
            "Move sliders to preview live RAFT, Fuel, B2, DCI & HM/day shifts.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=34,
        )
        c_imp.body.add_widget(self._wi_note_lbl)

        h_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24), spacing=dp(1))
        for txt, sx, al in (
            ("Metric", 0.34, "left"),
            ("Base",   0.22, "right"),
            ("New",    0.22, "right"),
            ("Delta",  0.22, "right"),
        ):
            h_row.add_widget(
                WrapLabel(
                    txt, fg_hex="#FFFFFF", bg_hex=eng.C_SLATE,
                    font_sp=10, bold=True, halign=al, size_hint_x=sx, pad_x=2, pad_y=2, min_h=24,
                )
            )
        c_imp.body.add_widget(h_row)

        wi_keys = [
            "raft", "hm_day", "fuel_rate", "coke_rate", "pci_rate",
            "carbon_rate", "norm_fuel", "b2", "mgo_pct", "al2o3_pct",
            "s_slag_pct", "slag_vol", "dci", "o2_enr", "total_hum",
            "tuy_vel", "f_val",
        ]
        for idx, mkey in enumerate(wi_keys):
            rbg = eng.C_CARD if idx % 2 == 0 else eng.C_ZEBRA
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(25), spacing=dp(1))
            l_nm = WrapLabel(mkey, fg_hex=eng.C_TEXT,  bg_hex=rbg, font_sp=10, bold=True, halign="left",  size_hint_x=0.34, pad_x=2, pad_y=1, min_h=24)
            l_bs = WrapLabel("--", fg_hex=eng.C_MUTED, bg_hex=rbg, font_sp=10,            halign="right", size_hint_x=0.22, pad_x=2, pad_y=1, min_h=24)
            l_nw = WrapLabel("--", fg_hex=eng.C_NAVY,  bg_hex=rbg, font_sp=10, bold=True, halign="right", size_hint_x=0.22, pad_x=2, pad_y=1, min_h=24)
            l_dl = WrapLabel("--", fg_hex=eng.C_BLUE,  bg_hex=rbg, font_sp=10, bold=True, halign="right", size_hint_x=0.22, pad_x=2, pad_y=1, min_h=24)
            row.add_widget(l_nm)
            row.add_widget(l_bs)
            row.add_widget(l_nw)
            row.add_widget(l_dl)
            c_imp.body.add_widget(row)
            self._wi_metric_cells[mkey] = (l_nm, l_bs, l_nw, l_dl)

    def _on_what_if_slider(self, key, val):
        if key in self._wi_delta_lbls:
            fmt_s = self._wi_fmt_map.get(key, "{:+.1f}")
            self._wi_delta_lbls[key].text = fmt_s.format(val)
        if self._wi_resetting:
            return
        if self._wi_ev is not None:
            self._wi_ev.cancel()
        self._wi_ev = Clock.schedule_once(lambda _dt: self._run_what_if_update(), 0.08)

    def _get_what_if_deltas(self):
        return {k: float(sld.value) for k, sld in self._wi_sliders.items()}

    def _reset_what_if_sliders(self):
        self._wi_resetting = True
        try:
            for k, sld in self._wi_sliders.items():
                sld.value = 0.0
                if k in self._wi_delta_lbls:
                    self._wi_delta_lbls[k].text = self._wi_fmt_map[k].format(0.0)
        finally:
            self._wi_resetting = False
        self._run_what_if_update()

    def _run_what_if_update(self):
        self._wi_ev = None
        if self._last_cfg is None or self._last_burden is None or self._last_bf52 is None:
            return
        deltas = self._get_what_if_deltas()
        res = eng.compute_what_if_scenario(self._last_cfg, self._last_burden, self._last_bf52, deltas)
        self._wi_last_sim_cfg = res["sim_cfg"]
        if self._wi_note_lbl is not None:
            self._wi_note_lbl.text = res["note"]

        for mkey, (l_nm, l_bs, l_nw, l_dl) in self._wi_metric_cells.items():
            m = res["metrics"].get(mkey)
            if not m:
                continue
            dec = m["dec"]
            l_nm.text = m["label"]
            l_bs.text = eng.fmt_num(m["base"], dec=dec)
            l_nw.text = eng.fmt_num(m["new"], dec=dec)
            d = m["delta"]
            if d is None or not math.isfinite(d):
                l_dl.text = "--"
                l_dl.set_colors(fg_hex=eng.C_MUTED)
            elif abs(d) < (0.5 * (10 ** (-dec))):
                l_dl.text = "0"
                l_dl.set_colors(fg_hex=eng.C_MUTED)
            else:
                l_dl.text = f"{d:+.{dec}f}"
                l_dl.set_colors(fg_hex=eng.C_BLUE if d > 0 else eng.C_AMBER)

    def _apply_what_if_to_live(self):
        deltas = self._get_what_if_deltas()
        if all(abs(v) < 1e-6 for v in deltas.values()):
            self._set_status("All What-If sliders are at 0", "#FDE68A", 2.2)
            return
        if self._wi_last_sim_cfg is None:
            self._run_what_if_update()
        target_cfg = copy.deepcopy(self._wi_last_sim_cfg)

        def _do_apply():
            self._push_data_to_vars(target_cfg)
            self._reset_what_if_sliders()
            self.recalculate_all()
            self._set_status("Applied What-If scenario to live Burden & Ops 52", "#86EFAC", 3.2)

        self.show_confirm(
            "Apply What-If Scenario",
            "Overwrite live PCI, HBT, O2, Steam, Sinter% & Coke inputs with the current What-If slider values?",
            _do_apply,
        )

    # ------------------------------------------------------------------
    # Sub-Tab D: Unified Shift Report Viewer, Copy & Export
    # ------------------------------------------------------------------
    def _build_tab5_report(self, screen):
        box = BgBox(orientation="vertical", bg_hex=eng.C_BG, padding=(dp(4), dp(4)), spacing=dp(4))
        screen.add_widget(box)

        self._rpt_meta_lbl = WrapLabel(
            "Unified Shift Handover Report (Burden + 52 Formulas + BLT)",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.5, bold=True, pad_x=6, pad_y=4, min_h=26,
        )
        box.add_widget(self._rpt_meta_lbl)

        btn_row = GridLayout(cols=4, size_hint_y=None, height=dp(34), spacing=dp(3))
        self._t5_rpt_btn_row = btn_row
        self._t5_rpt_btn_items = [
            (FlatButton("COPY TXT",  bg_hex=eng.C_SLATE,  font_sp=10, height_dp=34, on_press_cb=self._copy_shift_report),       "basic"),
            (FlatButton("SAVE .TXT", bg_hex=eng.C_BLUE,   font_sp=10, height_dp=34, on_press_cb=self.on_export_report_txt),     "basic"),
            (FlatButton("SHIFT PDF", bg_hex=eng.C_PURPLE, font_sp=10, height_dp=34, on_press_cb=self.on_export_master_pdf),     "pro"),
            (FlatButton("REFRESH",   bg_hex=eng.C_GREEN,  font_sp=10, height_dp=34, on_press_cb=self._refresh_shift_report_text), "basic"),
        ]
        for w, _ in self._t5_rpt_btn_items:
            btn_row.add_widget(w)
        box.add_widget(btn_row)

        sv_host = BgBox(orientation="vertical", bg_hex=eng.C_CARD, border_hex="#94A3B8", padding=dp(4))
        sv = ScrollView(do_scroll_x=False, do_scroll_y=True, bar_width=dp(5))
        self._rpt_lbl = WrapLabel(
            "Generating shift report...",
            fg_hex=eng.C_TEXT, bg_hex=eng.C_CARD,
            font_sp=10.5, pad_x=4, pad_y=4, min_h=60, monospace=True,
        )
        sv.add_widget(self._rpt_lbl)
        sv_host.add_widget(sv)
        box.add_widget(sv_host)

    def _refresh_shift_report_text(self):
        if self._last_cfg is None or self._last_burden is None or self._last_bf52 is None or self._last_health is None:
            return
        self._last_report = eng.build_unified_text_report(
            self._last_cfg,
            self._last_burden,
            self._last_bf52,
            self._last_health,
            blt_data=self._blt_data,
            base_blt=self._baseline_blt,
            base_name=self._baseline_name,
        )
        if self._rpt_lbl is not None:
            self._rpt_lbl.text = self._last_report
        if self._rpt_meta_lbl is not None:
            lines_cnt = len(self._last_report.splitlines())
            self._rpt_meta_lbl.text = (
                f"Health Score: {self._last_health['score']}/100 | "
                f"Logged Shifts: {len(eng.load_shift_log())} | {lines_cnt} lines"
            )

    def _copy_shift_report(self):
        self._refresh_shift_report_text()
        if not self._last_report:
            return
        try:
            Clipboard.copy(self._last_report)
            self._set_status("Copied full shift report to clipboard", "#86EFAC", 2.6)
        except Exception as exc:
            self.show_error("Clipboard Error", str(exc))

    # ------------------------------------------------------------------
    # Unified Tab 5 Live Sync Hook
    # ------------------------------------------------------------------
    def _update_tab5_ui(self, _cfg, _r, _bf52_res, health, _blt_data=None):
        self._chart_dirty = True

        # 1. Update Advisor score banner, priority actions & 14-row matrix
        if self._adv_score_box is not None and health:
            bg, fg = {
                "ok":   (eng.C_OK_BG,   eng.C_OK_FG),
                "warn": (eng.C_WARN_BG, eng.C_WARN_FG),
                "err":  (eng.C_ERR_BG,  eng.C_ERR_FG),
            }.get(health["color_state"], (eng.C_ACCENT, eng.C_NAVY))
            self._adv_score_box.set_bg(bg)
            self._adv_score_lbl.text = f"{health['score']} / 100"
            self._adv_score_lbl.color = rgba(fg)
            self._adv_grade_lbl.text = health["grade"]
            self._adv_grade_lbl.color = rgba(fg)
            cnt = health["counts"]
            self._adv_counts_lbl.text = (
                f"OK: {cnt['ok']}  |  WARN: {cnt['warn']}  |  "
                f"CRIT: {cnt['crit']}  |  N/A: {cnt['na']}"
            )
            self._adv_actions_lbl.text = "\n".join(
                f"{i}. {a}" for i, a in enumerate(health["top_actions"], start=1)
            )

            st_map = {
                "OK":   ("OK",   eng.C_OK_BG,   eng.C_OK_FG),
                "WARN": ("WARN", eng.C_WARN_BG, eng.C_WARN_FG),
                "CRIT": ("CRIT", eng.C_ERR_BG,  eng.C_ERR_FG),
                "NA":   ("N/A",  eng.C_ZEBRA,   eng.C_MUTED),
            }
            for row_widgets, chk in zip(self._adv_rows, health["checks"]):
                l_st, l_nm, l_vl, l_tg = row_widgets
                st_txt, st_bg, st_fg = st_map.get(chk["status"], ("--", eng.C_ZEBRA, eng.C_MUTED))
                l_st.text = st_txt
                l_st.set_colors(fg_hex=st_fg, bg_hex=st_bg)
                l_nm.text = chk["name"]
                l_vl.text = chk["value_str"]
                l_tg.text = chk["target_str"]

        # 2. Only re-render heavy PNG chart / What-If / Report if Tab 5 is currently visible
        if self.sm.current == "charts":
            if self._tab5_active == "charts":
                self._render_current_chart()
            elif self._tab5_active == "whatif":
                self._run_what_if_update()
            elif self._tab5_active == "report":
                self._refresh_shift_report_text()

# --- Continued in Main 7/7 (Tab 6 Params, Exporters & App Entry Point) ---

    # ==========================================================================
    # MAIN 7/7: TAB 6 UI - ALL 78 EDITABLE PARAMETERS, EXPORTS & ENTRY POINT
    # ==========================================================================
    def _build_tab6(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        self._param_all_expanded = False
        self._param_toggle_btn = None
        self._param_paths_lbl = None
        self.param_cards = []

        # Fixed Top Control Ribbon
        top_bar = BgGrid(
            cols=4,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(36),
            padding=(dp(4), dp(3)),
            spacing=dp(4),
        )
        self._param_toggle_btn = FlatButton(
            "Open All", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=30,
            on_press_cb=self._toggle_all_param_cards,
        )
        top_bar.add_widget(self._param_toggle_btn)
        top_bar.add_widget(
            FlatButton("SAVE DEF", bg_hex=eng.C_GREEN, font_sp=10.5, height_dp=30, on_press_cb=self.save_defaults)
        )
        top_bar.add_widget(
            FlatButton("RELOAD", bg_hex=eng.C_AMBER, font_sp=10.5, height_dp=30, on_press_cb=self.reload_defaults)
        )
        top_bar.add_widget(
            FlatButton("FACTORY", bg_hex=eng.C_RED, font_sp=10.5, height_dp=30, on_press_cb=self.reset_factory_defaults)
        )
        wrap.add_widget(top_bar)

        self.tab6_scroll, parent = make_scroll_container()
        self._t6_parent = parent
        wrap.add_widget(self.tab6_scroll)

        # 0. Plant Identity & Storage Info
        c_id = Card(
            "PLANT NAME, SETTINGS & EXPORTS",
            header_bg=eng.C_NAVY,
            help_cb=lambda: self._show_card_help("t6_params"),
            hint_text=eng.TAB_SIMPLE_GUIDES["params"],
        )
        self._hint_cards.append(c_id)
        parent.add_widget(c_id)

        r_pl = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        r_pl.add_widget(
            WrapLabel("Plant Name:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.30, min_h=30)
        )
        ti_pl = StyledInput(halign="left", height_dp=30, font_sp=11.5, size_hint_x=0.70)
        self.meta_vars["plant_name"].bind_input(ti_pl)
        r_pl.add_widget(ti_pl)
        c_id.body.add_widget(r_pl)

        self._param_paths_lbl = WrapLabel(
            f"Defaults: {self.config_path}\n"
            f"Exports : {eng.get_export_dir()}\n"
            f"Presets : {eng.get_presets_dir()}",
            fg_hex=eng.C_SLATE, bg_hex=eng.C_ZEBRA,
            font_sp=9.5, pad_x=5, pad_y=4, min_h=44,
        )
        c_id.body.add_widget(self._param_paths_lbl)

        # 1. Furnace Geometry (Expanded by default — shared across Burden, Ops 52 & BLT)
        c_geo = CollapsibleCard("1. FURNACE GEOMETRY (SHARED)", expanded=True, accent=eng.C_SLATE)
        self.param_cards.append(c_geo)
        parent.add_widget(c_geo)
        g_geo, _ = self._make_kv_grid([
            ("Working Vol (m3)",  self.param_vars["working_vol_m3"], "working_vol_m3"),
            ("Working Ht (m)",    self.param_vars["working_ht_m"],   "working_ht_m"),
            ("Throat Dia (m)",    self.param_vars["throat_dia_m"],   "throat_dia_m"),
            ("Belly Dia (m)",     self.param_vars["belly_dia_m"],    "belly_dia_m"),
            ("No. of Tuyeres",    self.param_vars["num_tuyeres"],    "num_tuyeres"),
            ("Tuyere Dia (mm)",   self.param_vars["tuyere_dia_mm"],  "tuyere_dia_mm"),
            ("Semi-Ch / Batch",   self.param_vars["semi_ch_batch"],       "semi_ch_batch"),
            ("Pi Value",          self.param_vars["pi_val"],              "pi_val"),
            ("Flat Round (%D)",   self.param_vars["blt_round_flat_pct"],  "blt_round_flat_pct"),
            ("3-Cyc Round (%D)",  self.param_vars["blt_round_cycle_pct"], "blt_round_cycle_pct"),
        ], cols=4)
        c_geo.body.add_widget(g_geo)

        # 2. Burden Yield & Slag Model Settings
        c_yld = CollapsibleCard("2. BURDEN YIELD & SLAG SETTINGS", expanded=True, accent=eng.C_RES_HDR)
        self.param_cards.append(c_yld)
        parent.add_widget(c_yld)
        g_yld, _ = self._make_kv_grid([
            ("Fe Yield (%)",      self.param_vars["fe_yield_pct"],   "fe_yield_pct"),
            ("Mn Recovery (%)",   self.param_vars["mn_rec_pct"],     "mn_rec_pct"),
            ("P Recovery (%)",    self.param_vars["p_rec_pct"],      "p_rec_pct"),
            ("S Gas Loss (%)",    self.param_vars["s_gas_loss_pct"], "s_gas_loss_pct"),
            ("Minor Slag (%)",    self.param_vars["minor_slag_pct"], "minor_slag_pct"),
        ], cols=4)
        c_yld.body.add_widget(g_yld)

        r_cas = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30), spacing=dp(4))
        chk_cas = CheckBox(
            active=bool(self.param_vars["cas_adj"].get()),
            size_hint=(None, None), size=(dp(30), dp(30)),
            color=rgba(eng.C_NAVY),
        )
        self.param_vars["cas_adj"].bind_checkbox(chk_cas)
        r_cas.add_widget(chk_cas)
        r_cas.add_widget(
            WrapLabel("Enable CaS Oxygen-Displacement Slag Weight Adjustment", fg_hex=eng.C_TEXT, font_sp=10.5, pad_x=2, min_h=28)
        )
        c_yld.body.add_widget(r_cas)

        # 3. QC Alert Windows (Advisor, Tab 1 & Top KPIs)
        c_qc = CollapsibleCard("3. QC ALERT WINDOWS (ADVISOR & KPIs)", expanded=False, accent=eng.C_SLATE)
        self.param_cards.append(c_qc)
        parent.add_widget(c_qc)
        g_qc, _ = self._make_kv_grid([
            ("B2 Min",            self.param_vars["b2_min"],     "b2_min"),
            ("B2 Max",            self.param_vars["b2_max"],     "b2_max"),
            ("MgO Min (%)",       self.param_vars["mgo_min"],    "mgo_min"),
            ("MgO Max (%)",       self.param_vars["mgo_max"],    "mgo_max"),
            ("Al2O3 Max (%)",     self.param_vars["al2o3_max"],  "al2o3_max"),
            ("S in Slag Max (%)", self.param_vars["s_slag_max"], "s_slag_max"),
            ("Alkali Max (kg/t)", self.param_vars["alk_max"],    "alk_max"),
            ("RAFT Min (C)",      self.param_vars["raft_min_c"], "raft_min_c"),
            ("RAFT Max (C)",      self.param_vars["raft_max_c"], "raft_max_c"),
        ], cols=4)
        c_qc.body.add_widget(g_qc)

        # 4. Blast, RAFT, Permeability & Melting Cap Constants
        c_blc = CollapsibleCard("4. BLAST, RAFT, PERM-K & MELT CONSTANTS", expanded=False, accent=eng.C_RES_HDR)
        self.param_cards.append(c_blc)
        parent.add_widget(c_blc)
        g_blc, _ = self._make_kv_grid([
            ("Air O2 (%)",       self.param_vars["air_o2_pct"],  "air_o2_pct"),
            ("Molar Vol",        self.param_vars["molar_vol"],   "molar_vol"),
            ("P Atm (kg/cm2)",   self.param_vars["p_atm_kgcm2"], "p_atm_kgcm2"),
            ("T0 (K)",           self.param_vars["t0_k"],        "t0_k"),
            ("Bar -> g/cm2",     self.param_vars["bar_to_gcm2"], "bar_to_gcm2"),
            ("Atm (g/cm2)",      self.param_vars["atm_gcm2"],    "atm_gcm2"),
            ("Bar -> t/m2",      self.param_vars["bar_to_tm2"],  "bar_to_tm2"),
            ("RAFT Base (C)",    self.param_vars["raft_base_c"], "raft_base_c"),
            ("RAFT k_HBT",       self.param_vars["raft_k_hbt"],  "raft_k_hbt"),
            ("RAFT k_Hum",       self.param_vars["raft_k_hum"],  "raft_k_hum"),
            ("RAFT k_Coal",      self.param_vars["raft_k_coal"], "raft_k_coal"),
            ("RAFT k_O2",        self.param_vars["raft_k_o2"],   "raft_k_o2"),
            ("Perm-K Exp",       self.param_vars["perm_exp"],    "perm_exp"),
            ("MeltCap Div1",     self.param_vars["mc_div1"],     "mc_div1"),
            ("MeltCap Div2",     self.param_vars["mc_div2"],     "mc_div2"),
            ("MeltCap Mult",     self.param_vars["mc_mult"],     "mc_mult"),
        ], cols=4)
        c_blc.body.add_widget(g_blc)

        # 5. Normalised Fuel & Thermal Cp Constants
        c_nf = CollapsibleCard("5. NORMALISED FUEL & THERMAL Cp CONSTANTS", expanded=False, accent=eng.C_SLATE)
        self.param_cards.append(c_nf)
        parent.add_widget(c_nf)
        g_nf, _ = self._make_kv_grid([
            ("NF Base Sinter%",  self.param_vars["nf_base_sn"],  "nf_base_sn"),
            ("NF k_Sinter",      self.param_vars["nf_k_sn"],     "nf_k_sn"),
            ("NF Base HBT (C)",  self.param_vars["nf_base_hbt"], "nf_base_hbt"),
            ("NF k_HBT",         self.param_vars["nf_k_hbt"],    "nf_k_hbt"),
            ("NF Base Ash%",     self.param_vars["nf_base_ash"], "nf_base_ash"),
            ("NF k_Ash",         self.param_vars["nf_k_ash"],    "nf_k_ash"),
            ("HM Diss C (kg/t)", self.param_vars["hm_diss_c"],   "hm_diss_c"),
            ("Rho Coke (t/m3)",  self.param_vars["rho_coke"],    "rho_coke"),
            ("Rho Ore (t/m3)",   self.param_vars["rho_ore"],     "rho_ore"),
            ("Cp Coke",          self.param_vars["cp_coke"],     "cp_coke"),
            ("Cp Ore",           self.param_vars["cp_ore"],      "cp_ore"),
            ("Cp Gas (Avg)",     self.param_vars["cp_gas"],      "cp_gas"),
            ("Cp H2",            self.param_vars["cp_h2"],       "cp_h2"),
            ("Cp CO",            self.param_vars["cp_co"],       "cp_co"),
            ("Cp CO2",           self.param_vars["cp_co2"],      "cp_co2"),
            ("Cp N2",            self.param_vars["cp_n2"],       "cp_n2"),
        ], cols=4)
        c_nf.body.add_widget(g_nf)

        # 6. Hearth Carbon Saturation & Deadman DCI Constants
        c_dci = CollapsibleCard("6. HEARTH CARBON SAT & DCI CONSTANTS", expanded=False, accent=eng.C_RES_HDR)
        self.param_cards.append(c_dci)
        parent.add_widget(c_dci)
        g_dci, _ = self._make_kv_grid([
            ("Csat Base",        self.param_vars["csat_base"],     "csat_base"),
            ("Csat k_Temp",      self.param_vars["csat_k_t"],      "csat_k_t"),
            ("Csat k_Si",        self.param_vars["csat_k_si"],     "csat_k_si"),
            ("Csat k_P",         self.param_vars["csat_k_p"],      "csat_k_p"),
            ("Csat k_S",         self.param_vars["csat_k_s"],      "csat_k_s"),
            ("Csat k_Mn",        self.param_vars["csat_k_mn"],     "csat_k_mn"),
            ("DCI Base Liq (C)", self.param_vars["dci_base_liq"],  "dci_base_liq"),
            ("DCI k_B2",         self.param_vars["dci_k_b2"],      "dci_k_b2"),
            ("DCI Base B2",      self.param_vars["dci_base_b2"],   "dci_base_b2"),
            ("Ore O/Fe Ratio",   self.param_vars["ore_ofe_ratio"], "ore_ofe_ratio"),
        ], cols=4)
        c_dci.body.add_widget(g_dci)

        # 7. Unified Atomic & Molecular Weights
        c_aw = CollapsibleCard("7. ATOMIC & MOLECULAR WEIGHTS", expanded=False, accent=eng.C_SLATE)
        self.param_cards.append(c_aw)
        parent.add_widget(c_aw)
        g_aw, _ = self._make_kv_grid([
            ("AW Si",            self.param_vars["aw_si"],    "aw_si"),
            ("AW O",             self.param_vars["aw_o"],     "aw_o"),
            ("AW Mn",            self.param_vars["aw_mn"],    "aw_mn"),
            ("AW S",             self.param_vars["aw_s"],     "aw_s"),
            ("AW C",             self.param_vars["aw_c"],     "aw_c"),
            ("AW Fe",            self.param_vars["aw_fe"],    "aw_fe"),
            ("AW P",             self.param_vars["aw_p"],     "aw_p"),
            ("MW H2O",           self.param_vars["mw_h2o"],   "mw_h2o"),
            ("MW H2",            self.param_vars["mw_h2"],    "mw_h2"),
            ("MW FeO",           self.param_vars["mw_feo"],   "mw_feo"),
            ("MW Fe2O3",         self.param_vars["mw_fe2o3"], "mw_fe2o3"),
            ("MW Fe3O4",         self.param_vars["mw_fe3o4"], "mw_fe3o4"),
        ], cols=4)
        c_aw.body.add_widget(g_aw)

        # 8. Export, Share, Shift Trend Log & Backup/Restore Center
        c_exp = Card("8. EXPORTS, SHARE, SHIFT LOG & JSON BACKUP", header_bg=eng.C_NAVY)
        parent.add_widget(c_exp)

        exp_g = GridLayout(cols=2, size_hint_y=None, height=dp(156), spacing=dp(4))
        self._t6_exp_grid = exp_g
        self._t6_exp_grid_items = [
            (FlatButton("1-PAGE BURDEN PDF",  bg_hex=eng.C_BLUE,   font_sp=10.5, height_dp=36, on_press_cb=self.on_export_burden_pdf),    "basic"),
            (FlatButton("EXPORT REPORT .TXT", bg_hex=eng.C_SLATE,  font_sp=10.5, height_dp=36, on_press_cb=self.on_export_report_txt),    "basic"),
            (FlatButton("18-PAGE SHIFT PDF",  bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=36, on_press_cb=self.on_export_master_pdf),    "pro"),
            (FlatButton("SHARE LAST PDF",     bg_hex=eng.C_GREEN,  font_sp=10.5, height_dp=36, on_press_cb=self.on_share_last_pdf),       "pro"),
            (FlatButton("LOG SHIFT SNAPSHOT", bg_hex="#0E7490",    font_sp=10.5, height_dp=36, on_press_cb=self.on_log_shift_snapshot),   "pro"),
            (FlatButton("SAVE ALL 15 PNGs",   bg_hex="#0F766E",    font_sp=10.5, height_dp=36, on_press_cb=self.on_export_all_pngs),      "expert"),
            (FlatButton("BACKUP JSON",        bg_hex="#1D4ED8",    font_sp=10.5, height_dp=36, on_press_cb=self.on_backup_defaults_json), "expert"),
            (FlatButton("RESTORE JSON",       bg_hex=eng.C_AMBER,  font_sp=10.5, height_dp=36, on_press_cb=self.on_restore_defaults_json),"expert"),
        ]
        for w, _ in self._t6_exp_grid_items:
            exp_g.add_widget(w)
        c_exp.body.add_widget(exp_g)
        btn_clr_log = FlatButton("CLEAR SHIFT TREND LOG", bg_hex=eng.C_RED, font_sp=10.0, height_dp=32, on_press_cb=self.on_clear_shift_log)
        c_exp.body.add_widget(btn_clr_log)
        self._t6_exp_body = c_exp.body
        self._t6_exp_body_items = [
            (exp_g,       "basic"),
            (btn_clr_log, "expert"),
        ]
        self._t6_parent_items = [
            (c_id,  "basic"),
            (c_geo, "basic"),
            (c_yld, "basic"),
            (c_qc,  "basic"),
            (c_blc, "pro"),
            (c_nf,  "expert"),
            (c_dci, "expert"),
            (c_aw,  "expert"),
            (c_exp, "basic"),
        ]

    def _toggle_all_param_cards(self):
        self._param_all_expanded = not self._param_all_expanded
        for cc in self.param_cards:
            cc.set_expanded(self._param_all_expanded)
        if self._param_toggle_btn is not None:
            self._param_toggle_btn.text = "Fold All" if self._param_all_expanded else "Open All"

    def _update_tab6_ui(self, _cfg):
        if self._param_paths_lbl is not None:
            self._param_paths_lbl.text = (
                f"Defaults: {self.config_path}\n"
                f"Exports : {eng.get_export_dir()}\n"
                f"Presets : {eng.get_presets_dir()}"
            )

    # ------------------------------------------------------------------
    # Unified File Export, Share, Shift Snapshot Log & JSON Backup Handlers
    # ------------------------------------------------------------------
    def _ensure_fresh_snapshot(self):
        if self._last_cfg is None or self._last_burden is None or self._last_bf52 is None or self._last_health is None:
            self.recalculate_all()

    def on_export_burden_pdf(self):
        def _work():
            self._ensure_fresh_snapshot()
            try:
                out_dir = eng.get_export_dir()
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
                fpath = os.path.join(out_dir, f"BF_Master_{ts}_Burden.pdf")
                engine_used = eng.export_burden_pdf_1page(
                    self._last_cfg, self._last_burden, self._last_bf52, fpath
                )
                self._set_status(f"Exported 1-page PDF ({engine_used})", "#86EFAC", 3.5)
                self.show_pdf_export_popup(
                    "Burden PDF Exported",
                    f"Engine: {engine_used}\nSaved to:\n{fpath}",
                    fpath,
                )
            except Exception as exc:
                self.show_error("Burden PDF Error", str(exc))

        self._run_busy("Exporting Burden PDF", "Generating 1-page Burden Sheet PDF...", _work)

    def on_export_master_pdf(self):
        def _work():
            self._ensure_fresh_snapshot()
            if self._blt_data is None:
                self.run_blt_simulation(switch_to_charts=False, silent=True)
            try:
                out_dir = eng.get_export_dir()
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
                fpath = os.path.join(out_dir, f"BF_Master_{ts}_MasterShift_18p.pdf")
                pages = eng.export_master_shift_pdf(
                    self._last_cfg,
                    self._last_burden,
                    self._last_bf52,
                    self._last_health,
                    self._blt_data,
                    fpath,
                    base_blt=self._baseline_blt,
                    base_name=self._baseline_name,
                )
                self._set_status(f"Exported {pages}-page Master Shift PDF", "#86EFAC", 4.0)
                self.show_pdf_export_popup(
                    "Master Shift PDF Exported",
                    f"Pages: {pages}\nSaved to:\n{fpath}",
                    fpath,
                )
            except Exception as exc:
                self.show_error("Master Shift PDF Error", str(exc))

        self._run_busy("Exporting Master Shift PDF", "Rendering 18-page Shift Handover PDF...", _work)

    def on_export_all_pngs(self):
        def _work():
            self._ensure_fresh_snapshot()
            if self._blt_data is None:
                self.run_blt_simulation(switch_to_charts=False, silent=True)
            try:
                out_dir, cnt = eng.export_all_charts_png(
                    self._last_cfg,
                    self._last_burden,
                    self._last_bf52,
                    self._blt_data,
                    base_blt=self._baseline_blt,
                    base_name=self._baseline_name,
                )
                self._set_status(f"Saved {cnt} PNG charts", "#86EFAC", 3.5)
                self.show_info(f"{cnt} Charts Saved", f"Saved {cnt} high-res PNG charts to:\n{out_dir}")
            except Exception as exc:
                self.show_error("PNG Export Error", str(exc))

        self._run_busy("Saving Charts", "Exporting all 15 high-res PNG charts...", _work)

    def on_export_report_txt(self):
        self._ensure_fresh_snapshot()
        self._refresh_shift_report_text()
        try:
            fpath = eng.export_report_txt(self._last_cfg, self._last_report)
            self._set_status(f"Saved text report -> {os.path.basename(fpath)}", "#86EFAC", 3.5)
            self.show_info("Report Exported", f"Saved unified shift report to:\n{fpath}")
        except Exception as exc:
            self.show_error("Text Export Error", str(exc))

    def on_share_last_pdf(self):
        self._share_pdf_path(self._last_exported_pdf)

    def on_log_shift_snapshot(self):
        self._ensure_fresh_snapshot()
        try:
            entry, cnt, cpath = eng.append_shift_snapshot(
                self._last_cfg, self._last_burden, self._last_bf52, self._last_health
            )
            self._chart_dirty = True
            if self.sm.current == "charts" and self._tab5_active == "charts" and self.current_chart == 14:
                self._render_current_chart()
            self._set_status(
                f"Logged shift #{cnt} ({entry['label']}) | HM {entry['hm_day']:.0f} | B2 {entry['b2']:.3f}",
                "#86EFAC",
                3.5,
            )
            self.show_info(
                f"Shift Snapshot #{cnt} Logged",
                f"Timestamp : {entry['ts']}\n"
                f"Daily HM  : {eng.fmt_num(entry['hm_day'], 0)} t/d\n"
                f"Slag B2   : {eng.fmt_num(entry['b2'], 3)}\n"
                f"Fuel / PCI: {eng.fmt_num(entry['fuel_rate'], 1)} / {eng.fmt_num(entry['pci_rate'], 1)} kg/t\n"
                f"RAFT / DCI: {eng.fmt_num(entry['raft'], 0)} C / {eng.fmt_num(entry['dci'], 1)} C\n"
                f"Health    : {entry['health_score']}/100\n\n"
                f"View Chart 15 (Trend) or open CSV:\n{cpath}",
            )
        except Exception as exc:
            self.show_error("Shift Log Error", str(exc))

    def on_clear_shift_log(self):
        def _do_clear():
            eng.clear_shift_log()
            self._chart_dirty = True
            if self.sm.current == "charts" and self._tab5_active == "charts" and self.current_chart == 14:
                self._render_current_chart()
            self._set_status("Cleared all logged shift snapshots", "#FDE68A", 3.0)

        self.show_confirm(
            "Clear Shift Trend Log",
            "Delete all saved shift trend snapshots (JSON & CSV)?",
            _do_clear,
        )

    def on_backup_defaults_json(self):
        try:
            cfg = self._collect_state()
            bpath = eng.export_defaults_backup(cfg)
            self._set_status(f"Backed up JSON -> {os.path.basename(bpath)}", "#86EFAC", 3.5)
            self.show_info(
                "Backup Exported",
                f"Saved full 8-tab defaults backup to external storage:\n{bpath}\n\n"
                "This file survives APK uninstall/reinstall. Tap RESTORE JSON anytime to reload it.",
            )
        except Exception as exc:
            self.show_error("Backup Error", str(exc))

    def on_restore_defaults_json(self):
        backups = eng.list_backup_json_files()
        if not backups:
            self.show_error(
                "No Backup Found",
                f"No .json backup file found in:\n{eng.get_export_dir()}\n\n"
                "Tap BACKUP JSON first (or copy your defaults JSON into that Exports folder).",
            )
            return

        if len(backups) == 1:
            fname, fpath = backups[0]
            def _do_restore():
                self._apply_restored_backup(fpath)
            self.show_confirm(
                "Restore Backup JSON",
                f"Restore all 8 tabs (including RM 3x, BLT, Solvers & Params) from:\n{fname}?",
                _do_restore,
            )
            return

        # Picker popup when multiple JSON files exist in Exports
        box = BgBox(orientation="vertical", bg_hex=eng.C_CARD, padding=dp(10), spacing=dp(8))
        box.add_widget(WrapLabel("Select backup JSON to restore:", fg_hex=eng.C_TEXT, font_sp=11.5, bold=True, min_h=24))
        names = [fn for fn, _ in backups]
        name_to_path = dict(backups)
        spn = StyledSpinner(text=names[0], values=names, height_dp=34, font_sp=11)
        box.add_widget(spn)
        row = GridLayout(cols=2, size_hint_y=None, height=dp(38), spacing=dp(8))
        pop = Popup(
            title="Restore Backup JSON",
            content=box,
            size_hint=(0.90, None),
            height=dp(210),
            title_color=rgba("#FFFFFF"),
            separator_color=rgba(eng.C_AMBER),
        )
        def _go():
            pop.dismiss()
            self._apply_restored_backup(name_to_path[spn.text])
        row.add_widget(FlatButton("CANCEL", bg_hex="#64748B", height_dp=38, on_press_cb=pop.dismiss))
        row.add_widget(FlatButton("RESTORE", bg_hex=eng.C_GREEN, height_dp=38, on_press_cb=_go))
        box.add_widget(row)
        pop.open()

    def _apply_restored_backup(self, fpath):
        try:
            restored, _ = eng.import_defaults_backup(fpath)
            self._push_data_to_vars(restored)
            self.recalculate_all()
            if hasattr(self, "run_blt_simulation"):
                self.run_blt_simulation(switch_to_charts=False, silent=True)
            eng.save_unified_data(self._collect_state(), self.config_path)
            self._set_status(f"Restored backup: {os.path.basename(fpath)}", "#86EFAC", 3.5)
            self.show_info(
                "Backup Restored",
                f"Loaded and saved all 8 tabs from:\n{fpath}",
            )
        except Exception as exc:
            self.show_error("Restore Error", str(exc))


    # ==========================================================================
    # TAB 7: UNIT CONVERTER LAB, SI SCALE (q..Q), SI <-> CGS & BF LIVE BRIDGE
    # ==========================================================================
    def _build_tab7_units(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        self._uc_syncing = False
        self._uc_active_sub = "conv"
        self._uc_sub_btns = {}
        self._uc_cat = "Pressure"
        self._uc_from = "bar"
        self._uc_to = "psi"
        self._uc_history = []
        self._uc_matrix_rows = []
        self._uc_si_base = "m"
        self._uc_si_from_idx = 7   # nano (n, 10^-9)
        self._uc_si_to_idx = 17    # giga (G, 10^+9)
        self._uc_si_dirty = True
        self._uc_sc_dir = "SI->CGS"
        self._uc_sc_grp = "All"
        self._uc_sc_qty = "Force"
        self._uc_sc_dims = [1, 1, -2]   # Force: M^1 L^1 T^-2
        self._uc_sc_dirty = True
        self._uc_gas_mode = "Nm3 -> Am3"

        # Tiered Sub-Tab Ribbon (White Ribbon + Outlined Pills + Purple Active)
        sub_bar = BgGrid(
            cols=4,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(36),
            padding=(dp(3), dp(3)),
            spacing=dp(3),
        )
        self._t7_sub_bar = sub_bar
        self._t7_sub_items = []
        for sid, label, req_tier in (
            ("conv",   "Converter",  "pro"),
            ("prefix", "SI q<->Q",   "expert"),
            ("sicgs",  "SI <-> CGS", "expert"),
            ("bflive", "BF Live",    "pro"),
        ):
            btn = FlatButton(
                label, bg_hex=eng.C_PILL_BG, fg_hex=eng.C_NAVY, border_hex=eng.C_PILL_BD, font_sp=9.8, height_dp=30,
                on_press_cb=lambda k=sid: self._select_units_subtab(k),
            )
            sub_bar.add_widget(btn)
            self._uc_sub_btns[sid] = btn
            self._t7_sub_items.append((btn, req_tier))
        wrap.add_widget(sub_bar)

        self.uc_sm = ScreenManager(transition=NoTransition())
        self.uc_screens = {}
        for sid in ("conv", "prefix", "sicgs", "bflive"):
            scr = Screen(name=sid)
            self.uc_sm.add_widget(scr)
            self.uc_screens[sid] = scr
        wrap.add_widget(self.uc_sm)

        self._build_units_sub_conv(self.uc_screens["conv"])
        self._build_units_sub_prefix(self.uc_screens["prefix"])
        self._build_units_sub_sicgs(self.uc_screens["sicgs"])
        self._build_units_sub_bflive(self.uc_screens["bflive"])

        self._select_units_subtab("conv", render_now=False)
        self._rebuild_uc_matrix()
        self._recalc_unit_conv()
        self._recalc_sicgs(redraw_chart=False)
        self._recalc_sicgs_dim()

    def _select_units_subtab(self, sub_id, render_now=True):
        if sub_id not in eng.UI_MODE_META[self.ui_mode]["units_subs"]:
            sub_id = "conv"
        self._uc_active_sub = sub_id
        self.uc_sm.current = sub_id
        for sid, btn in self._uc_sub_btns.items():
            btn.set_style(
                bg_hex=eng.C_PURPLE if sid == sub_id else eng.C_PILL_BG,
                fg_hex="#FFFFFF" if sid == sub_id else eng.C_NAVY,
                border_hex="#4C1D95" if sid == sub_id else eng.C_PILL_BD,
            )
        if not render_now:
            return
        if sub_id == "prefix":
            self._recalc_si_prefix()
        elif sub_id == "sicgs":
            self._recalc_sicgs(redraw_chart=True)
            self._recalc_sicgs_dim()
        elif sub_id == "bflive":
            self._update_units_live_bridge()
            self._recalc_gas_nm3()

    def _on_enter_units_tab(self):
        if self._uc_active_sub == "prefix" and self._uc_si_dirty:
            self._recalc_si_prefix()
        elif self._uc_active_sub == "sicgs":
            self._recalc_sicgs(redraw_chart=self._uc_sc_dirty)
            self._recalc_sicgs_dim()
        elif self._uc_active_sub == "bflive":
            self._update_units_live_bridge()
            self._recalc_gas_nm3()
        else:
            self._recalc_unit_conv()

    # ------------------------------------------------------------------
    # Sub-Tab 1: Smart Converter + All-Units Live Cascade Matrix
    # ------------------------------------------------------------------
    def _build_units_sub_conv(self, screen):
        self.uc_conv_scroll, parent = make_scroll_container()
        screen.add_widget(self.uc_conv_scroll)

        c_cmd = Card(
            "1. SMART QUICK-CONVERT (E.G. '2.6 bar to psi')",
            header_bg=eng.C_PURPLE,
            hint_text=eng.TAB_SIMPLE_GUIDES["units"],
        )
        self._hint_cards.append(c_cmd)
        parent.add_widget(c_cmd)

        cmd_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        self._uc_expr_in = StyledInput(
            halign="left", height_dp=32, font_sp=11.5, size_hint_x=0.76,
            hint_text="e.g. 2.6 bar -> psi | 5 N to dyn | 500 ng to Gg",
        )
        self._uc_expr_in.bind(on_text_validate=lambda _i: self._run_smart_expr())
        cmd_row.add_widget(self._uc_expr_in)
        cmd_row.add_widget(
            FlatButton("GO", bg_hex=eng.C_PURPLE, font_sp=11, height_dp=32,
                       size_hint_x=0.24, on_press_cb=self._run_smart_expr)
        )
        c_cmd.body.add_widget(cmd_row)

        self._uc_expr_lbl = WrapLabel(
            "Try: '1490 C in F', '100 Pa to Ba', '1 T to G', '1 C to statC', or '12 fW to TW'.",
            fg_hex=eng.C_SLATE, bg_hex="#F3E8FF",
            font_sp=10, pad_x=5, pad_y=3, min_h=24,
        )
        c_cmd.body.add_widget(self._uc_expr_lbl)

        c_main = Card("2. ALL-TYPE UNIT CONVERTER", header_bg=eng.C_NAVY)
        parent.add_widget(c_main)

        cat_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        cat_row.add_widget(
            WrapLabel("Category:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.28, min_h=30)
        )
        self._uc_cat_spn = StyledSpinner(
            text=self._uc_cat, values=eng.UNIT_CAT_ORDER, height_dp=32, font_sp=11, size_hint_x=0.72
        )
        self._uc_cat_spn.bind(text=self._on_uc_category_change)
        cat_row.add_widget(self._uc_cat_spn)
        c_main.body.add_widget(cat_row)

        self._uc_cat_note = WrapLabel(
            eng.UNIT_CATEGORIES[self._uc_cat]["note"],
            fg_hex=eng.C_MUTED, font_sp=9.5, pad_x=2, pad_y=1, min_h=16,
        )
        c_main.body.add_widget(self._uc_cat_note)

        val_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36), spacing=dp(4))
        val_row.add_widget(
            WrapLabel("Value:", fg_hex=eng.C_TEXT, font_sp=11.5, bold=True, size_hint_x=0.20, min_h=32)
        )
        self._uc_val_in = StyledInput(halign="right", height_dp=34, font_sp=13, size_hint_x=0.58, numeric=True)
        self._uc_val_in.text = "2.6"
        self._uc_val_in.bind(text=lambda _i, _t: self._recalc_unit_conv())
        val_row.add_widget(self._uc_val_in)
        val_row.add_widget(
            FlatButton("CLR", bg_hex=eng.C_AMBER, font_sp=10, height_dp=34,
                       size_hint_x=0.22, on_press_cb=lambda: setattr(self._uc_val_in, "text", "1"))
        )
        c_main.body.add_widget(val_row)

        pow_row = GridLayout(cols=5, size_hint_y=None, height=dp(28), spacing=dp(3))
        for lbl, mult in (("÷10³", 1e-3), ("÷10", 0.1), ("×10", 10.0), ("×10³", 1e3)):
            pow_row.add_widget(
                FlatButton(lbl, bg_hex=eng.C_SLATE, font_sp=10, height_dp=28,
                           on_press_cb=lambda m=mult: self._uc_scale_input(m))
            )
        pow_row.add_widget(
            FlatButton("SWAP", bg_hex=eng.C_BLUE, font_sp=10, height_dp=28,
                       on_press_cb=self._uc_swap_units)
        )
        c_main.body.add_widget(pow_row)

        u_names = [u for u, _ in eng.UNIT_CATEGORIES[self._uc_cat]["units"]]
        ft_row = GridLayout(cols=2, size_hint_y=None, height=dp(52), spacing=dp(4))
        for title_s, attr_name, init_u, cb in (
            ("FROM", "_uc_from_spn", self._uc_from, self._on_uc_from_change),
            ("TO",   "_uc_to_spn",   self._uc_to,   self._on_uc_to_change),
        ):
            box = BoxLayout(orientation="vertical", spacing=dp(1))
            box.add_widget(WrapLabel(title_s, fg_hex=eng.C_MUTED, font_sp=9.5, bold=True, pad_x=2, min_h=15))
            spn = StyledSpinner(text=init_u, values=u_names, height_dp=32, font_sp=11)
            spn.bind(text=cb)
            setattr(self, attr_name, spn)
            box.add_widget(spn)
            ft_row.add_widget(box)
        c_main.body.add_widget(ft_row)

        hero = BgBox(
            orientation="vertical", bg_hex=eng.C_ACCENT, border_hex=eng.C_BLUE,
            size_hint_y=None, padding=(dp(8), dp(6)), spacing=dp(2),
        )
        hero.bind(minimum_height=hero.setter("height"))
        self._uc_hero_val = WrapLabel("--", fg_hex=eng.C_NAVY, font_sp=18, bold=True, halign="center", pad_x=2, pad_y=2, min_h=30)
        self._uc_hero_meta = WrapLabel("Sci: -- | Eng: --", fg_hex=eng.C_BLUE, font_sp=10.5, bold=True, halign="center", pad_x=2, min_h=18)
        self._uc_hero_fac = WrapLabel("Factor: --", fg_hex=eng.C_SLATE, font_sp=10, halign="center", pad_x=2, min_h=18)
        self._uc_hero_clue = WrapLabel("", fg_hex=eng.C_OK_FG, font_sp=10, bold=True, halign="center", pad_x=2, min_h=16)
        hero.add_widget(self._uc_hero_val)
        hero.add_widget(self._uc_hero_meta)
        hero.add_widget(self._uc_hero_fac)
        hero.add_widget(self._uc_hero_clue)
        c_main.body.add_widget(hero)

        act_row = GridLayout(cols=2, size_hint_y=None, height=dp(32), spacing=dp(4))
        act_row.add_widget(
            FlatButton("COPY RESULT", bg_hex=eng.C_GREEN, font_sp=10.5, height_dp=32,
                       on_press_cb=self._uc_copy_hero)
        )
        act_row.add_widget(
            FlatButton("LOG TO HISTORY", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=32,
                       on_press_cb=self._uc_log_current)
        )
        c_main.body.add_widget(act_row)

        c_mat = Card("3. LIVE ALL-UNITS MATRIX (TAP UNIT -> SET 'TO')")
        parent.add_widget(c_mat)
        self._uc_matrix_host = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
        self._uc_matrix_host.bind(minimum_height=self._uc_matrix_host.setter("height"))
        c_mat.body.add_widget(self._uc_matrix_host)

        c_his = Card("4. RECENT CONVERSIONS")
        parent.add_widget(c_his)
        self._uc_hist_host = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
        self._uc_hist_host.bind(minimum_height=self._uc_hist_host.setter("height"))
        c_his.body.add_widget(self._uc_hist_host)
        self._uc_hist_host.add_widget(
            WrapLabel("Tap 'LOG TO HISTORY' or use GO above to pin conversions.",
                      fg_hex=eng.C_MUTED, font_sp=10, min_h=20)
        )

    def _on_uc_category_change(self, _inst, cat_name):
        if self._uc_syncing or cat_name not in eng.UNIT_CATEGORIES:
            return
        self._uc_syncing = True
        try:
            self._uc_cat = cat_name
            u_names = [u for u, _ in eng.UNIT_CATEGORIES[cat_name]["units"]]
            self._uc_from = u_names[0]
            self._uc_to = u_names[min(1, len(u_names) - 1)]
            nice = {
                "Length": ("m", "nm"), "Pressure": ("bar", "psi"),
                "Temperature": ("°C", "°F"), "Mass": ("kg", "t"),
                "Mass Flow": ("kg/hr", "t/day"), "Vol. Flow": ("m³/hr", "CFM"),
                "Energy": ("J", "erg"), "Power": ("MW", "hp"),
                "Force": ("N", "dyn"), "Specific Energy": ("kcal/kg", "MJ/kg"),
                "Specific Heat": ("kcal/(kg·°C)", "kJ/(kg·K)"),
                "Velocity": ("m/s", "km/hr"), "Density": ("t/m³", "lb/ft³"),
                "Viscosity": ("Pa·s", "P (poise)"), "Mag. Flux D.": ("T", "G (gauss)"),
                "Data Storage": ("GB", "GiB"),
            }
            if cat_name in nice and nice[cat_name][0] in u_names and nice[cat_name][1] in u_names:
                self._uc_from, self._uc_to = nice[cat_name]
            self._uc_from_spn.values = tuple(u_names)
            self._uc_to_spn.values = tuple(u_names)
            self._uc_from_spn.text = self._uc_from
            self._uc_to_spn.text = self._uc_to
            self._uc_cat_note.text = eng.UNIT_CATEGORIES[cat_name]["note"]
            self._rebuild_uc_matrix()
        finally:
            self._uc_syncing = False
        self._recalc_unit_conv()

    def _on_uc_from_change(self, _inst, u):
        if not self._uc_syncing:
            self._uc_from = u
            self._recalc_unit_conv()

    def _on_uc_to_change(self, _inst, u):
        if not self._uc_syncing:
            self._uc_to = u
            self._recalc_unit_conv()

    def _uc_scale_input(self, mult):
        v = eng.safe_float(self._uc_val_in.text, 1.0)
        nv = v * mult
        self._uc_val_in.text = f"{nv:.8g}" if math.isfinite(nv) else "1"

    def _uc_swap_units(self):
        self._uc_syncing = True
        try:
            self._uc_from, self._uc_to = self._uc_to, self._uc_from
            self._uc_from_spn.text = self._uc_from
            self._uc_to_spn.text = self._uc_to
        finally:
            self._uc_syncing = False
        self._recalc_unit_conv()

    def _rebuild_uc_matrix(self):
        self._uc_matrix_host.clear_widgets()
        self._uc_matrix_rows = []
        for _idx, (u_lbl, _fac) in enumerate(eng.UNIT_CATEGORIES[self._uc_cat]["units"]):
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(29), spacing=dp(2))
            ubtn = FlatButton(
                u_lbl, bg_hex="#E2E8F0", fg_hex=eng.C_NAVY, font_sp=10, height_dp=28,
                size_hint_x=0.30, on_press_cb=lambda u=u_lbl: self._set_uc_to_quick(u),
            )
            vl = Label(
                text="--", color=rgba(eng.C_TEXT), font_size=sp(10.5), bold=True,
                halign="right", valign="middle", size_hint_x=0.56,
            )
            vl.bind(size=lambda i, s: setattr(i, "text_size", s))
            cp_btn = FlatButton(
                "CP", bg_hex=eng.C_SLATE, font_sp=9.5, height_dp=28,
                size_hint_x=0.14, on_press_cb=lambda u=u_lbl, l=vl: self._copy_text(f"{l.text} {u}"),
            )
            row.add_widget(ubtn)
            row.add_widget(vl)
            row.add_widget(cp_btn)
            self._uc_matrix_host.add_widget(row)
            self._uc_matrix_rows.append((u_lbl, ubtn, vl))

    def _set_uc_to_quick(self, u_lbl):
        self._uc_syncing = True
        self._uc_to = u_lbl
        self._uc_to_spn.text = u_lbl
        self._uc_syncing = False
        self._recalc_unit_conv()

    def _recalc_unit_conv(self):
        if self._uc_syncing:
            return
        raw = self._uc_val_in.text.strip()
        if raw in ("", "-", ".", "-.", "+"):
            self._uc_hero_val.text = "--"
            return
        val = eng.safe_float(raw, float("nan"))
        if not math.isfinite(val):
            self._uc_hero_val.text = "Invalid number"
            return
        try:
            res = eng.convert_unit(val, self._uc_cat, self._uc_from, self._uc_to)
        except Exception as exc:
            self._uc_hero_val.text = str(exc)[:40]
            return

        std_s, sci_s, eng_s, _ = eng.format_unit_value(res["val"], sig=6)
        _, _, _, b_exp = eng.format_unit_value(res["base_val"], sig=5)
        self._uc_hero_val.text = f"{std_s} {self._uc_to}"
        self._uc_hero_meta.text = f"Sci: {sci_s}   |   Eng: {eng_s}"
        self._uc_hero_fac.text = res["factor_str"]
        if res["warning"]:
            self._uc_hero_clue.text = f"Warning: {res['warning']}"
            self._uc_hero_clue.set_colors(fg_hex=eng.C_ERR_FG)
        else:
            self._uc_hero_clue.text = eng.get_scale_anchor(res["base_unit"], b_exp)
            self._uc_hero_clue.set_colors(fg_hex=eng.C_OK_FG)

        row_map = dict(res["all_rows"])
        for u_lbl, ubtn, vl in self._uc_matrix_rows:
            rv = row_map.get(u_lbl, float("nan"))
            rs, _, _, _ = eng.format_unit_value(rv, sig=6)
            vl.text = rs
            if u_lbl == self._uc_from:
                ubtn.set_style(bg_hex=eng.C_BLUE, fg_hex="#FFFFFF")
                vl.color = rgba(eng.C_BLUE)
            elif u_lbl == self._uc_to:
                ubtn.set_style(bg_hex=eng.C_RED, fg_hex="#FFFFFF")
                vl.color = rgba(eng.C_RED)
            else:
                ubtn.set_style(bg_hex="#E2E8F0", fg_hex=eng.C_NAVY)
                vl.color = rgba(eng.C_TEXT)

    def _run_smart_expr(self):
        out = eng.parse_and_convert_expr(self._uc_expr_in.text)
        if not out["ok"]:
            self._uc_expr_lbl.text = out["error"]
            self._uc_expr_lbl.set_colors(fg_hex=eng.C_ERR_FG, bg_hex=eng.C_ERR_BG)
            return

        self._uc_expr_lbl.text = out["summary"] + (f"  | {out['warning']}" if out.get("warning") else "")
        self._uc_expr_lbl.set_colors(fg_hex=eng.C_OK_FG, bg_hex=eng.C_OK_BG)
        self._uc_push_history(out["summary"])

        if out["mode"] == "cat":
            self._uc_syncing = True
            try:
                self._uc_cat = out["category"]
                self._uc_from = out["from_unit"]
                self._uc_to = out["to_unit"]
                u_names = [u for u, _ in eng.UNIT_CATEGORIES[self._uc_cat]["units"]]
                self._uc_cat_spn.text = self._uc_cat
                self._uc_from_spn.values = tuple(u_names)
                self._uc_to_spn.values = tuple(u_names)
                self._uc_from_spn.text = self._uc_from
                self._uc_to_spn.text = self._uc_to
                self._uc_val_in.text = f"{out['value']:g}"
                self._uc_cat_note.text = eng.UNIT_CATEGORIES[self._uc_cat]["note"]
                self._rebuild_uc_matrix()
            finally:
                self._uc_syncing = False
            self._recalc_unit_conv()
        elif out["mode"] == "si":
            self._uc_syncing = True
            try:
                self._uc_si_base = out["base_sym"]
                self._uc_si_from_idx = out["from_idx"]
                self._uc_si_to_idx = out["to_idx"]
                self._uc_si_val_in.text = f"{out['value']:g}"
                self._uc_si_base_spn.text = out["base_sym"] if out["base_sym"] in eng.SI_BASE_CHOICES else "m"
                self._uc_si_custom_base.text = out["base_sym"]
                self._uc_si_from_sld.value = out["from_idx"]
                self._uc_si_to_sld.value = out["to_idx"]
            finally:
                self._uc_syncing = False
            self._select_units_subtab("prefix")

    def _copy_text(self, text):
        try:
            Clipboard.copy(str(text))
            self._set_status(f"Copied: {str(text)[:36]}", "#86EFAC", 2.2)
        except Exception as exc:
            self.show_error("Clipboard Error", str(exc))

    def _uc_copy_hero(self):
        self._copy_text(self._uc_hero_val.text)

    def _uc_log_current(self):
        val = eng.safe_float(self._uc_val_in.text, float("nan"))
        if math.isfinite(val):
            self._uc_push_history(f"{val:g} {self._uc_from} = {self._uc_hero_val.text}")

    def _uc_push_history(self, entry):
        if entry in self._uc_history:
            self._uc_history.remove(entry)
        self._uc_history.insert(0, entry)
        self._uc_history = self._uc_history[:8]
        self._uc_hist_host.clear_widgets()
        for h_txt in self._uc_history:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(26), spacing=dp(2))
            row.add_widget(
                WrapLabel(h_txt, fg_hex=eng.C_TEXT, bg_hex=eng.C_ZEBRA,
                          font_sp=10, size_hint_x=0.84, pad_x=4, pad_y=2, min_h=24)
            )
            row.add_widget(
                FlatButton("CP", bg_hex=eng.C_SLATE, font_sp=9.5, height_dp=24,
                           size_hint_x=0.16, on_press_cb=lambda t=h_txt: self._copy_text(t))
            )
            self._uc_hist_host.add_widget(row)

    # ------------------------------------------------------------------
    # Sub-Tab 2: Creative SI Prefix Explorer (quecto 10^-30 <-> quetta 10^30)
    # ------------------------------------------------------------------
    def _build_units_sub_prefix(self, screen):
        self.uc_prefix_scroll, parent = make_scroll_container()
        screen.add_widget(self.uc_prefix_scroll)

        c_rul = Card("1. LOGARITHMIC SI PREFIX RULER (q 10^-30 <-> Q 10^30)", header_bg=eng.C_NAVY)
        parent.add_widget(c_rul)

        img_host = BgBox(
            orientation="vertical", bg_hex=eng.C_CARD, border_hex="#94A3B8",
            size_hint_y=None, height=dp(190), padding=dp(2),
        )
        self._uc_si_img = KivyImage(allow_stretch=True, keep_ratio=True)
        img_host.add_widget(self._uc_si_img)
        c_rul.body.add_widget(img_host)

        preset_row = GridLayout(cols=4, size_hint_y=None, height=dp(30), spacing=dp(3))
        for lbl, fi, ti in (("n -> G", 7, 17), ("p -> M", 6, 16), ("µ -> k", 8, 15), ("q -> Q", 0, 24)):
            preset_row.add_widget(
                FlatButton(lbl, bg_hex=eng.C_PURPLE, font_sp=10, height_dp=28,
                           on_press_cb=lambda f=fi, t=ti: self._uc_si_preset(f, t))
            )
        c_rul.body.add_widget(preset_row)

        c_ctrl = Card("2. VALUE, BASE UNIT & PREFIX SLIDERS")
        parent.add_widget(c_ctrl)

        top_r = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        top_r.add_widget(WrapLabel("Val:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.14, min_h=30))
        self._uc_si_val_in = StyledInput(halign="right", height_dp=32, font_sp=12, size_hint_x=0.34, numeric=True)
        self._uc_si_val_in.text = "1"
        self._uc_si_val_in.bind(text=lambda _i, _t: self._recalc_si_prefix())
        top_r.add_widget(self._uc_si_val_in)

        top_r.add_widget(WrapLabel("Base:", fg_hex=eng.C_TEXT, font_sp=11, bold=True, size_hint_x=0.16, min_h=30))
        self._uc_si_base_spn = StyledSpinner(
            text="m", values=eng.SI_BASE_CHOICES, height_dp=32, font_sp=11, size_hint_x=0.18
        )
        self._uc_si_base_spn.bind(text=self._on_si_base_pick)
        top_r.add_widget(self._uc_si_base_spn)

        self._uc_si_custom_base = StyledInput(halign="center", height_dp=32, font_sp=11.5, size_hint_x=0.18)
        self._uc_si_custom_base.text = "m"
        self._uc_si_custom_base.bind(text=lambda _i, t: self._on_si_custom_base(t))
        top_r.add_widget(self._uc_si_custom_base)
        c_ctrl.body.add_widget(top_r)

        f_hdr = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(20))
        f_hdr.add_widget(WrapLabel("FROM PREFIX:", fg_hex=eng.C_BLUE, font_sp=10.5, bold=True, size_hint_x=0.45, min_h=18))
        self._uc_si_from_lbl = WrapLabel("nano (nm, 10^-9)", fg_hex=eng.C_BLUE, font_sp=10.5, bold=True, halign="right", size_hint_x=0.55, min_h=18)
        f_hdr.add_widget(self._uc_si_from_lbl)
        c_ctrl.body.add_widget(f_hdr)

        self._uc_si_from_sld = Slider(
            min=0, max=len(eng.SI_PREFIX_LIST) - 1, value=self._uc_si_from_idx, step=1,
            size_hint_y=None, height=dp(30), value_track=True, value_track_color=rgba(eng.C_BLUE),
        )
        self._uc_si_from_sld.bind(value=lambda _i, v: self._on_si_slider("from", v))
        c_ctrl.body.add_widget(self._uc_si_from_sld)

        t_hdr = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(20))
        t_hdr.add_widget(WrapLabel("TO PREFIX:", fg_hex=eng.C_RED, font_sp=10.5, bold=True, size_hint_x=0.45, min_h=18))
        self._uc_si_to_lbl = WrapLabel("giga (Gm, 10^9)", fg_hex=eng.C_RED, font_sp=10.5, bold=True, halign="right", size_hint_x=0.55, min_h=18)
        t_hdr.add_widget(self._uc_si_to_lbl)
        c_ctrl.body.add_widget(t_hdr)

        self._uc_si_to_sld = Slider(
            min=0, max=len(eng.SI_PREFIX_LIST) - 1, value=self._uc_si_to_idx, step=1,
            size_hint_y=None, height=dp(30), value_track=True, value_track_color=rgba(eng.C_RED),
        )
        self._uc_si_to_sld.bind(value=lambda _i, v: self._on_si_slider("to", v))
        c_ctrl.body.add_widget(self._uc_si_to_sld)

        self._uc_si_result_lbl = WrapLabel(
            "--", fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=12, bold=True, halign="center", pad_x=6, pad_y=6, min_h=54,
        )
        c_ctrl.body.add_widget(self._uc_si_result_lbl)

        si_btns = GridLayout(cols=2, size_hint_y=None, height=dp(32), spacing=dp(4))
        si_btns.add_widget(
            FlatButton("SWAP PREFIX", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=32,
                       on_press_cb=lambda: self._uc_si_preset(self._uc_si_to_idx, self._uc_si_from_idx))
        )
        si_btns.add_widget(
            FlatButton("COPY RESULT", bg_hex=eng.C_GREEN, font_sp=10.5, height_dp=32,
                       on_press_cb=lambda: self._copy_text(self._uc_si_result_lbl.text.splitlines()[0]))
        )
        c_ctrl.body.add_widget(si_btns)

        c_lad = Card("3. ALL 25 SI PREFIX STEPS (TAP TO SET 'TO')")
        parent.add_widget(c_lad)
        self._uc_si_ladder_rows = []
        for idx, (pname, psym, pexp) in enumerate(eng.SI_PREFIX_LIST):
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(26), spacing=dp(2))
            pbtn = FlatButton(
                f"{pname} ({psym or 'base'})",
                bg_hex="#E2E8F0", fg_hex=eng.C_NAVY, font_sp=9.8, height_dp=24,
                size_hint_x=0.38, on_press_cb=lambda i=idx: self._uc_si_preset(self._uc_si_from_idx, i),
            )
            elbl = Label(
                text=f"10^{pexp:+d}", color=rgba(eng.C_MUTED), font_size=sp(9.5),
                halign="center", valign="middle", size_hint_x=0.18,
            )
            elbl.bind(size=lambda i, s: setattr(i, "text_size", s))
            vlbl = Label(
                text="--", color=rgba(eng.C_TEXT), font_size=sp(10), bold=True,
                halign="right", valign="middle", size_hint_x=0.44,
            )
            vlbl.bind(size=lambda i, s: setattr(i, "text_size", s))
            row.add_widget(pbtn)
            row.add_widget(elbl)
            row.add_widget(vlbl)
            c_lad.body.add_widget(row)
            self._uc_si_ladder_rows.append((idx, pbtn, vlbl))

    def _on_si_base_pick(self, _inst, sym):
        if self._uc_syncing:
            return
        self._uc_syncing = True
        self._uc_si_base = sym
        self._uc_si_custom_base.text = sym
        self._uc_syncing = False
        self._recalc_si_prefix()

    def _on_si_custom_base(self, txt):
        if self._uc_syncing:
            return
        self._uc_si_base = txt.strip() or "m"
        self._recalc_si_prefix()

    def _on_si_slider(self, which, val):
        if self._uc_syncing:
            return
        idx = int(round(val))
        if which == "from":
            self._uc_si_from_idx = idx
        else:
            self._uc_si_to_idx = idx
        self._recalc_si_prefix()

    def _uc_si_preset(self, from_idx, to_idx):
        self._uc_syncing = True
        try:
            self._uc_si_from_idx = int(from_idx)
            self._uc_si_to_idx = int(to_idx)
            self._uc_si_from_sld.value = self._uc_si_from_idx
            self._uc_si_to_sld.value = self._uc_si_to_idx
        finally:
            self._uc_syncing = False
        self._recalc_si_prefix()

    def _recalc_si_prefix(self):
        if self._uc_syncing:
            return
        val = eng.safe_float(self._uc_si_val_in.text, 0.0)
        base = self._uc_si_base or "m"
        info = eng.convert_si_prefix(val, self._uc_si_from_idx, self._uc_si_to_idx, base_sym=base)

        self._uc_si_from_lbl.text = f"{info['from_name']} ({info['from_lbl']}, 10^{info['from_exp']})"
        self._uc_si_to_lbl.text = f"{info['to_name']} ({info['to_lbl']}, 10^{info['to_exp']})"
        self._uc_si_result_lbl.text = (
            f"{val:g} {info['from_lbl']} = {info['std']} {info['to_lbl']}\n"
            f"Jump: {info['delta_exp']:+d} decades  |  Eng: {info['eng']}\n"
            f"{info['anchor']}"
        )

        try:
            png_bytes = eng.render_si_ladder_png_bytes(
                self._uc_si_from_idx, self._uc_si_to_idx, base_sym=base, val=val
            )
            self._uc_si_img.texture = CoreImage(io.BytesIO(png_bytes), ext="png").texture
            self._uc_si_img.canvas.ask_update()
            self._uc_si_dirty = False
        except Exception:
            self._uc_si_dirty = True

        for idx, pbtn, vlbl in self._uc_si_ladder_rows:
            step = eng.convert_si_prefix(val, self._uc_si_from_idx, idx, base_sym=base)
            vlbl.text = f"{step['std']} {step['to_lbl']}"
            if idx == self._uc_si_from_idx:
                pbtn.set_style(bg_hex=eng.C_BLUE, fg_hex="#FFFFFF")
                vlbl.color = rgba(eng.C_BLUE)
            elif idx == self._uc_si_to_idx:
                pbtn.set_style(bg_hex=eng.C_RED, fg_hex="#FFFFFF")
                vlbl.color = rgba(eng.C_RED)
            elif eng.SI_PREFIX_LIST[idx][2] == 0:
                pbtn.set_style(bg_hex=eng.C_OK_BG, fg_hex=eng.C_OK_FG)
                vlbl.color = rgba(eng.C_OK_FG)
            else:
                pbtn.set_style(bg_hex="#E2E8F0", fg_hex=eng.C_NAVY)
                vlbl.color = rgba(eng.C_TEXT)

    # ------------------------------------------------------------------
    # Sub-Tab 3: SI <-> CGS Lab (Mechanical, Fluids/Thermal, EM & Dim Lab)
    # ------------------------------------------------------------------
    def _build_units_sub_sicgs(self, screen):
        self.uc_sicgs_scroll, parent = make_scroll_container()
        screen.add_widget(self.uc_sicgs_scroll)

        c_ch = Card("1. SI <-> CGS SCALE JUMP CHART (LOG10 FACTOR)", header_bg=eng.C_NAVY)
        parent.add_widget(c_ch)
        img_host = BgBox(
            orientation="vertical", bg_hex=eng.C_CARD, border_hex="#94A3B8",
            size_hint_y=None, height=dp(215), padding=dp(2),
        )
        self._uc_sc_img = KivyImage(allow_stretch=True, keep_ratio=True)
        img_host.add_widget(self._uc_sc_img)
        c_ch.body.add_widget(img_host)

        c_conv = Card("2. SI <-> CGS CONVERTER (MECHANICAL, THERMAL & EM)")
        parent.add_widget(c_conv)

        dir_row = GridLayout(cols=2, size_hint_y=None, height=dp(30), spacing=dp(4))
        self._uc_sc_b1 = FlatButton(
            "SI  ->  CGS", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: self._set_sicgs_dir("SI->CGS"),
        )
        self._uc_sc_b2 = FlatButton(
            "CGS  ->  SI", bg_hex="#CBD5E1", fg_hex=eng.C_NAVY, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: self._set_sicgs_dir("CGS->SI"),
        )
        dir_row.add_widget(self._uc_sc_b1)
        dir_row.add_widget(self._uc_sc_b2)
        c_conv.body.add_widget(dir_row)

        filt_row = GridLayout(cols=2, size_hint_y=None, height=dp(50), spacing=dp(4))
        b_grp = BoxLayout(orientation="vertical", spacing=dp(1))
        b_grp.add_widget(WrapLabel("SYSTEM GROUP", fg_hex=eng.C_MUTED, font_sp=9.2, bold=True, min_h=14))
        self._uc_sc_grp_spn = StyledSpinner(
            text=self._uc_sc_grp, values=eng.SI_CGS_GROUPS, height_dp=32, font_sp=10.5
        )
        self._uc_sc_grp_spn.bind(text=self._on_sicgs_grp_change)
        b_grp.add_widget(self._uc_sc_grp_spn)

        b_qty = BoxLayout(orientation="vertical", spacing=dp(1))
        b_qty.add_widget(WrapLabel("QUANTITY", fg_hex=eng.C_MUTED, font_sp=9.2, bold=True, min_h=14))
        qty_names = [r[1] for r in eng.SI_CGS_TABLE]
        self._uc_sc_qty_spn = StyledSpinner(
            text=self._uc_sc_qty, values=qty_names, height_dp=32, font_sp=10.5
        )
        self._uc_sc_qty_spn.bind(text=self._on_sicgs_qty_change)
        b_qty.add_widget(self._uc_sc_qty_spn)
        filt_row.add_widget(b_grp)
        filt_row.add_widget(b_qty)
        c_conv.body.add_widget(filt_row)

        val_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36), spacing=dp(4))
        val_row.add_widget(WrapLabel("Value:", fg_hex=eng.C_TEXT, font_sp=11.5, bold=True, size_hint_x=0.20, min_h=32))
        self._uc_sc_val_in = StyledInput(halign="right", height_dp=34, font_sp=13, size_hint_x=0.58, numeric=True)
        self._uc_sc_val_in.text = "1"
        self._uc_sc_val_in.bind(text=self._on_sicgs_val_change)
        val_row.add_widget(self._uc_sc_val_in)
        val_row.add_widget(
            FlatButton("RESET 1", bg_hex=eng.C_AMBER, font_sp=9.8, height_dp=34,
                       size_hint_x=0.22, on_press_cb=lambda: setattr(self._uc_sc_val_in, "text", "1"))
        )
        c_conv.body.add_widget(val_row)

        hero = BgBox(
            orientation="vertical", bg_hex=eng.C_ACCENT, border_hex=eng.C_BLUE,
            size_hint_y=None, padding=(dp(8), dp(6)), spacing=dp(2),
        )
        hero.bind(minimum_height=hero.setter("height"))
        self._uc_sc_hero_val = WrapLabel("--", fg_hex=eng.C_NAVY, font_sp=16, bold=True, halign="center", min_h=28)
        self._uc_sc_hero_sci = WrapLabel("--", fg_hex=eng.C_BLUE, font_sp=10.2, bold=True, halign="center", min_h=18)
        self._uc_sc_hero_note = WrapLabel("--", fg_hex=eng.C_SLATE, font_sp=10, halign="center", min_h=18)
        hero.add_widget(self._uc_sc_hero_val)
        hero.add_widget(self._uc_sc_hero_sci)
        hero.add_widget(self._uc_sc_hero_note)
        c_conv.body.add_widget(hero)

        btn_row = GridLayout(cols=2, size_hint_y=None, height=dp(32), spacing=dp(4))
        btn_row.add_widget(
            FlatButton("COPY RESULT", bg_hex=eng.C_GREEN, font_sp=10.5, height_dp=32,
                       on_press_cb=lambda: self._copy_text(self._uc_sc_hero_val.text))
        )
        btn_row.add_widget(
            FlatButton("OPEN IN CONVERTER", bg_hex=eng.C_SLATE, font_sp=10.2, height_dp=32,
                       on_press_cb=self._send_sicgs_to_conv)
        )
        c_conv.body.add_widget(btn_row)

        c_dim = Card("3. DIMENSIONAL LAB [M^a L^b T^c] -> 10^(3a+2b)", header_bg=eng.C_PURPLE)
        parent.add_widget(c_dim)

        step_row = GridLayout(cols=3, size_hint_y=None, height=dp(58), spacing=dp(4))
        self._uc_sc_dim_lbls = []
        for idx, (sym, desc) in enumerate((("M", "Mass"), ("L", "Length"), ("T", "Time"))):
            cell = BgBox(
                orientation="vertical", bg_hex=eng.C_ZEBRA, border_hex="#CBD5E1",
                padding=(dp(3), dp(3)), spacing=dp(2),
            )
            cell.add_widget(
                WrapLabel(f"{sym} ({desc})", fg_hex=eng.C_PURPLE, font_sp=9.5, bold=True, halign="center", min_h=15)
            )
            ctrl = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(2))
            ctrl.add_widget(
                FlatButton("−", bg_hex=eng.C_SLATE, font_sp=14, height_dp=30,
                           size_hint_x=0.30, on_press_cb=lambda i=idx: self._step_sicgs_dim(i, -1))
            )
            dl = Label(
                text=str(self._uc_sc_dims[idx]), color=rgba(eng.C_NAVY),
                font_size=sp(13), bold=True, size_hint_x=0.40,
            )
            ctrl.add_widget(dl)
            ctrl.add_widget(
                FlatButton("+", bg_hex=eng.C_PURPLE, font_sp=14, height_dp=30,
                           size_hint_x=0.30, on_press_cb=lambda i=idx: self._step_sicgs_dim(i, 1))
            )
            cell.add_widget(ctrl)
            step_row.add_widget(cell)
            self._uc_sc_dim_lbls.append(dl)
        c_dim.body.add_widget(step_row)

        self._uc_sc_dim_out = WrapLabel(
            "--", fg_hex=eng.C_NAVY, bg_hex="#F3E8FF",
            font_sp=10.8, bold=True, halign="center", pad_x=6, pad_y=5, min_h=48,
        )
        c_dim.body.add_widget(self._uc_sc_dim_out)

        c_tbl = Card("4. SI <-> CGS QUICK TABLE (TAP ROW TO CONVERT)")
        parent.add_widget(c_tbl)
        self._uc_sc_tbl_host = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
        self._uc_sc_tbl_host.bind(minimum_height=self._uc_sc_tbl_host.setter("height"))
        c_tbl.body.add_widget(self._uc_sc_tbl_host)
        self._rebuild_sicgs_table()

    def _on_sicgs_val_change(self, _inst, _txt):
        self._recalc_sicgs(redraw_chart=False)
        self._recalc_sicgs_dim()

    def _set_sicgs_dir(self, direction):
        self._uc_sc_dir = direction
        is_si = (direction == "SI->CGS")
        self._uc_sc_b1.set_style(bg_hex=eng.C_BLUE if is_si else "#CBD5E1", fg_hex="#FFFFFF" if is_si else eng.C_NAVY)
        self._uc_sc_b2.set_style(bg_hex="#CBD5E1" if is_si else eng.C_BLUE, fg_hex=eng.C_NAVY if is_si else "#FFFFFF")
        self._recalc_sicgs(redraw_chart=True)
        self._recalc_sicgs_dim()

    def _on_sicgs_grp_change(self, _inst, grp):
        if self._uc_syncing:
            return
        self._uc_syncing = True
        try:
            self._uc_sc_grp = grp
            rows = eng.SI_CGS_TABLE if grp == "All" else [r for r in eng.SI_CGS_TABLE if r[0] == grp]
            qnames = [r[1] for r in rows]
            self._uc_sc_qty_spn.values = tuple(qnames)
            if self._uc_sc_qty not in qnames:
                self._uc_sc_qty = qnames[0]
            self._uc_sc_qty_spn.text = self._uc_sc_qty
            self._rebuild_sicgs_table()
        finally:
            self._uc_syncing = False
        self._recalc_sicgs(redraw_chart=True)

    def _on_sicgs_qty_change(self, _inst, qname):
        if self._uc_syncing or qname not in eng.SI_CGS_BY_NAME:
            return
        self._uc_sc_qty = qname
        self._recalc_sicgs(redraw_chart=True)

    def _pick_sicgs_row(self, qname):
        self._uc_syncing = True
        self._uc_sc_qty = qname
        self._uc_sc_qty_spn.text = qname
        self._uc_syncing = False
        self._recalc_sicgs(redraw_chart=True)

    def _rebuild_sicgs_table(self):
        self._uc_sc_tbl_host.clear_widgets()
        rows = (
            eng.SI_CGS_TABLE
            if self._uc_sc_grp == "All"
            else [r for r in eng.SI_CGS_TABLE if r[0] == self._uc_sc_grp]
        )
        for idx, (_grp, qname, si_u, cgs_u, _fac, note, _cat, em_tag) in enumerate(rows):
            rbg = eng.C_CARD if idx % 2 == 0 else eng.C_ZEBRA
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(28), spacing=dp(2))
            qbtn = FlatButton(
                qname, bg_hex="#E2E8F0", fg_hex=eng.C_NAVY, font_sp=9.4, height_dp=26,
                size_hint_x=0.38, on_press_cb=lambda q=qname: self._pick_sicgs_row(q),
            )
            txt = f"{si_u} <-> {cgs_u}" + (f" [{em_tag}]" if em_tag else "")
            row.add_widget(qbtn)
            row.add_widget(WrapLabel(txt, fg_hex=eng.C_TEXT, bg_hex=rbg, font_sp=9.3,
                                     size_hint_x=0.36, pad_x=2, min_h=24))
            row.add_widget(WrapLabel(note.split("(", 1)[0].strip() if "1 " in note[:3] else note,
                                     fg_hex=eng.C_BLUE, bg_hex=rbg, font_sp=8.8, bold=True,
                                     halign="right", size_hint_x=0.26, pad_x=2, min_h=24))
            self._uc_sc_tbl_host.add_widget(row)

    def _recalc_sicgs(self, redraw_chart=False):
        raw = self._uc_sc_val_in.text.strip()
        if raw in ("", "-", ".", "-.", "+"):
            self._uc_sc_hero_val.text = "--"
            return
        val = eng.safe_float(raw, float("nan"))
        if not math.isfinite(val):
            self._uc_sc_hero_val.text = "Invalid number"
            return
        out = eng.convert_si_cgs(val, self._uc_sc_qty, direction=self._uc_sc_dir)
        em_sfx = f"  [{out['em_tag']}]" if out["em_tag"] else ""
        self._uc_sc_hero_val.text = f"{out['std']} {out['to_u']}"
        self._uc_sc_hero_sci.text = f"Sci: {out['sci']}  |  Eng: {out['eng']}{em_sfx}"
        self._uc_sc_hero_note.text = (
            f"1 {out['from_u']} = {out['factor_std']} {out['to_u']}  •  {out['note']}"
        )
        if redraw_chart:
            try:
                png_bytes = eng.render_si_cgs_chart_png_bytes(self._uc_sc_qty, direction=self._uc_sc_dir)
                self._uc_sc_img.texture = CoreImage(io.BytesIO(png_bytes), ext="png").texture
                self._uc_sc_img.canvas.ask_update()
                self._uc_sc_dirty = False
            except Exception:
                self._uc_sc_dirty = True

    def _step_sicgs_dim(self, idx, delta):
        self._uc_sc_dims[idx] = max(-6, min(6, self._uc_sc_dims[idx] + delta))
        self._uc_sc_dim_lbls[idx].text = str(self._uc_sc_dims[idx])
        self._recalc_sicgs_dim()

    def _recalc_sicgs_dim(self):
        val = eng.safe_float(self._uc_sc_val_in.text, 1.0)
        d = eng.convert_si_cgs_dimensions(
            val, self._uc_sc_dims[0], self._uc_sc_dims[1], self._uc_sc_dims[2],
            direction=self._uc_sc_dir,
        )
        self._uc_sc_dim_out.text = (
            f"[{d['dim_str']}]  •  {d['match']}\n"
            f"{val:g} {d['from_u']}  =  {d['std']} {d['to_u']}\n"
            f"Factor: 10^({d['exp_shift']:+d})  |  Eng: {d['eng']}"
        )

    def _send_sicgs_to_conv(self):
        row = eng.SI_CGS_BY_NAME.get(self._uc_sc_qty)
        if not row:
            return
        _grp, _q, si_u, cgs_u, _fac, _note, cat_link, _em = row
        val = eng.safe_float(self._uc_sc_val_in.text, 1.0)
        fu, tu = (si_u, cgs_u) if self._uc_sc_dir == "SI->CGS" else (cgs_u, si_u)
        self._send_live_to_conv(cat_link, fu, tu, val)

    # ------------------------------------------------------------------
    # Sub-Tab 4: Live BF Bridge, Nm³ <-> Actual m³ Gas Tool & Constants
    # ------------------------------------------------------------------
    def _build_units_sub_bflive(self, screen):
        self.uc_bflive_scroll, parent = make_scroll_container()
        screen.add_widget(self.uc_bflive_scroll)

        c_gas = Card("1. GAS VOLUME CONVERTER (Nm³ <-> ACTUAL m³)", header_bg=eng.C_NAVY)
        parent.add_widget(c_gas)

        g_mode_row = GridLayout(cols=2, size_hint_y=None, height=dp(30), spacing=dp(4))
        self._uc_gas_m1 = FlatButton(
            "Nm³ -> Actual m³", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: self._set_gas_mode("Nm3 -> Am3"),
        )
        self._uc_gas_m2 = FlatButton(
            "Actual m³ -> Nm³", bg_hex="#CBD5E1", fg_hex=eng.C_NAVY, font_sp=10.5, height_dp=30,
            on_press_cb=lambda: self._set_gas_mode("Am3 -> Nm3"),
        )
        g_mode_row.add_widget(self._uc_gas_m1)
        g_mode_row.add_widget(self._uc_gas_m2)
        c_gas.body.add_widget(g_mode_row)

        gg = GridLayout(cols=3, size_hint_y=None, height=dp(52), spacing=dp(4))
        self._uc_gas_v = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
        self._uc_gas_t = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
        self._uc_gas_p = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True)
        self._uc_gas_v.text = "130000"
        self._uc_gas_t.text = "1050"
        self._uc_gas_p.text = "2.60"
        for lbl, widget in (("Vol (m³/h)", self._uc_gas_v), ("Temp (°C)", self._uc_gas_t), ("P (bar g)", self._uc_gas_p)):
            box = BoxLayout(orientation="vertical", spacing=dp(1))
            box.add_widget(WrapLabel(lbl, fg_hex=eng.C_MUTED, font_sp=9.5, bold=True, min_h=15))
            widget.bind(text=lambda _i, _t: self._recalc_gas_nm3())
            box.add_widget(widget)
            gg.add_widget(box)
        c_gas.body.add_widget(gg)

        fill_row = GridLayout(cols=2, size_hint_y=None, height=dp(30), spacing=dp(4))
        fill_row.add_widget(
            FlatButton("USE LIVE HBT / HBP", bg_hex=eng.C_SLATE, font_sp=10, height_dp=28,
                       on_press_cb=lambda: self._fill_gas_from_bf("blast"))
        )
        fill_row.add_widget(
            FlatButton("USE LIVE TOP T / TGP", bg_hex=eng.C_SLATE, font_sp=10, height_dp=28,
                       on_press_cb=lambda: self._fill_gas_from_bf("top"))
        )
        c_gas.body.add_widget(fill_row)

        self._uc_gas_out = WrapLabel(
            "--", fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=11.5, bold=True, halign="center", pad_x=6, pad_y=5, min_h=34,
        )
        c_gas.body.add_widget(self._uc_gas_out)

        c_live = Card("2. LIVE FURNACE READINGS (MULTI-UNIT SNAPSHOT)")
        parent.add_widget(c_live)
        self._uc_live_host = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
        self._uc_live_host.bind(minimum_height=self._uc_live_host.setter("height"))
        c_live.body.add_widget(self._uc_live_host)

        c_con = Card("3. PHYSICS CONSTANTS (CODATA 2022 / EXACT SI)")
        parent.add_widget(c_con)
        for idx, (sym, cname, val_s, _src_tag) in enumerate(eng.PHYSICS_CONSTANTS):
            rbg = eng.C_CARD if idx % 2 == 0 else eng.C_ZEBRA
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24), spacing=dp(2))
            row.add_widget(WrapLabel(sym, fg_hex=eng.C_PURPLE, bg_hex=rbg, font_sp=10, bold=True,
                                     halign="center", size_hint_x=0.12, pad_x=1, min_h=22))
            row.add_widget(WrapLabel(cname, fg_hex=eng.C_TEXT, bg_hex=rbg, font_sp=9.5,
                                     size_hint_x=0.38, pad_x=2, min_h=22))
            row.add_widget(WrapLabel(val_s, fg_hex=eng.C_NAVY, bg_hex=rbg, font_sp=9.5, bold=True,
                                     halign="right", size_hint_x=0.50, pad_x=2, min_h=22))
            c_con.body.add_widget(row)

    def _set_gas_mode(self, mode):
        self._uc_gas_mode = mode
        is_fwd = (mode == "Nm3 -> Am3")
        self._uc_gas_m1.set_style(bg_hex=eng.C_BLUE if is_fwd else "#CBD5E1", fg_hex="#FFFFFF" if is_fwd else eng.C_NAVY)
        self._uc_gas_m2.set_style(bg_hex="#CBD5E1" if is_fwd else eng.C_BLUE, fg_hex=eng.C_NAVY if is_fwd else "#FFFFFF")
        self._recalc_gas_nm3()

    def _fill_gas_from_bf(self, which):
        cfg = self._last_cfg or self._collect_state()
        bl = cfg["blast"]
        if which == "blast":
            self._uc_gas_v.text = f"{eng.safe_float(bl.get('cold_blast_nm3hr'), 130000.0):.0f}"
            self._uc_gas_t.text = f"{eng.safe_float(bl.get('hbt_c'), 1050.0):.1f}"
            self._uc_gas_p.text = f"{eng.safe_float(bl.get('hbp_bar'), 2.60):.2f}"
        else:
            bfg = (
                self._blt_data["bfg_flow"]
                if self._blt_data
                else eng.safe_float(bl.get("cold_blast_nm3hr")) * eng.safe_float(bl.get("bfg_ratio"), 1.35)
            )
            self._uc_gas_v.text = f"{bfg:.0f}"
            self._uc_gas_t.text = f"{eng.safe_float(bl.get('top_temp_c'), 160.0):.1f}"
            self._uc_gas_p.text = f"{eng.safe_float(bl.get('tgp_bar'), 1.20):.2f}"
        self._recalc_gas_nm3()

    def _recalc_gas_nm3(self):
        v = eng.safe_float(self._uc_gas_v.text, 0.0)
        t = eng.safe_float(self._uc_gas_t.text, 0.0)
        p = eng.safe_float(self._uc_gas_p.text, 0.0)
        try:
            res, fac = eng.convert_nm3_actual(v, t, p, mode=self._uc_gas_mode)
            unit_out = "Actual m³/h" if self._uc_gas_mode == "Nm3 -> Am3" else "Nm³/h"
            self._uc_gas_out.text = (
                f"{res:,.1f} {unit_out}  ({res/3600.0:,.2f} /s)\n"
                f"Expansion Factor: {fac:.4f}×  |  P_abs: {101.325 + p*100.0:.1f} kPa"
            )
            self._uc_gas_out.set_colors(fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT)
        except Exception as exc:
            self._uc_gas_out.text = str(exc)
            self._uc_gas_out.set_colors(fg_hex=eng.C_ERR_FG, bg_hex=eng.C_ERR_BG)

    def _send_live_to_conv(self, cat, from_u, to_u, val):
        self._uc_syncing = True
        try:
            self._uc_cat = cat
            self._uc_from = from_u
            self._uc_to = to_u
            u_names = [u for u, _ in eng.UNIT_CATEGORIES[cat]["units"]]
            self._uc_cat_spn.text = cat
            self._uc_from_spn.values = tuple(u_names)
            self._uc_to_spn.values = tuple(u_names)
            self._uc_from_spn.text = from_u
            self._uc_to_spn.text = to_u
            self._uc_val_in.text = f"{val:.6g}"
            self._uc_cat_note.text = eng.UNIT_CATEGORIES[cat]["note"]
            self._rebuild_uc_matrix()
        finally:
            self._uc_syncing = False
        self._select_units_subtab("conv")
        self._recalc_unit_conv()

    def _update_units_live_bridge(self):
        cfg = self._last_cfg or self._collect_state()
        r = self._last_burden
        bf52 = self._last_bf52
        if not r or not bf52:
            return
        bl = cfg["blast"]
        v = bf52.get("vals", {})
        hbp = eng.safe_float(bl.get("hbp_bar"))
        tgp = eng.safe_float(bl.get("tgp_bar"))
        hbt = eng.safe_float(bl.get("hbt_c"))
        hmt = eng.safe_float(cfg["hm_targets"].get("temp_c"))
        cb = eng.safe_float(bl.get("cold_blast_nm3hr"))
        wv = eng.safe_float(cfg["params"].get("working_vol_m3"))
        cpc = eng.safe_float(cfg["params"].get("cp_coke"))

        items = [
            ("HBP", "Pressure", "bar", "psi", hbp,
             f"{hbp:.2f} bar = {hbp*14.5038:.1f} psi | {hbp*1.01972:.2f} kgf/cm²"),
            ("TGP", "Pressure", "bar", "kPa", tgp,
             f"{tgp:.2f} bar = {tgp*100:.0f} kPa | {tgp*10197.2:,.0f} mmH2O"),
            ("HBT", "Temperature", "°C", "°F", hbt,
             f"{hbt:.0f} °C = {hbt*1.8+32:.0f} °F | {hbt+273.15:.0f} K"),
            ("HM Temp", "Temperature", "°C", "K", hmt,
             f"{hmt:.0f} °C = {hmt*1.8+32:.0f} °F | {hmt+273.15:.0f} K"),
            ("RAFT", "Temperature", "°C", "°F", v.get("r01") or 0.0,
             f"{eng.fmt_num(v.get('r01'), 0)} °C = {eng.fmt_num((v.get('r01')*1.8+32) if v.get('r01') else None, 0)} °F"),
            ("HM Out", "Mass Flow", "t/day", "ST/day", r["hm_day"],
             f"{r['hm_day']:,.0f} t/d = {r['hm_day']*1.10231:,.0f} ST/d | {r['hm_hr']:.1f} t/h"),
            ("PCI Inj", "Mass Flow", "kg/hr", "lb/hr", r["pci"]["wet_kg_hr"],
             f"{r['pci']['wet_kg_hr']:,.0f} kg/h = {r['pci']['wet_kg_hr']*2.20462:,.0f} lb/h | {r['pci']['wet_t_day']:.1f} t/d"),
            ("Cold Blast", "Vol. Flow", "m³/hr", "CFM", cb,
             f"{cb:,.0f} Nm³/h = {cb*0.588578:,.0f} SCFM"),
            ("Work. Vol", "Volume", "m³", "ft³", wv,
             f"{wv:.0f} m³ = {wv*35.3147:,.0f} ft³"),
            ("Tuyere Vel", "Velocity", "m/s", "km/hr", v.get("r49") or 0.0,
             f"{eng.fmt_num(v.get('r49'), 1)} m/s = {eng.fmt_num((v.get('r49')*3.6) if v.get('r49') else None, 0)} km/h"),
            ("Cp Coke", "Specific Heat", "kcal/(kg·°C)", "kJ/(kg·K)", cpc,
             f"{cpc:.2f} kcal/kg°C = {cpc*4.184:.3f} kJ/kgK"),
        ]
        if self._blt_data is not None:
            mu = self._blt_data.get("mu_g", 0.0)
            items.append((
                "BFG Visc", "Viscosity", "Pa·s", "P (poise)", mu,
                f"{mu:.3e} Pa·s = {mu*1e6:.2f} µPa·s | {mu*10:.3e} P"
            ))

        self._uc_live_host.clear_widgets()
        for idx, (label, cat, fu, tu, raw_v, summary) in enumerate(items):
            rbg = eng.C_CARD if idx % 2 == 0 else eng.C_ZEBRA
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(2))
            row.add_widget(WrapLabel(label, fg_hex=eng.C_NAVY, bg_hex=rbg, font_sp=9.8, bold=True,
                                     size_hint_x=0.22, pad_x=2, min_h=28))
            row.add_widget(WrapLabel(summary, fg_hex=eng.C_TEXT, bg_hex=rbg, font_sp=9.4,
                                     size_hint_x=0.63, pad_x=3, min_h=28))
            row.add_widget(
                FlatButton("SEND", bg_hex=eng.C_BLUE, font_sp=9.2, height_dp=28,
                           size_hint_x=0.15,
                           on_press_cb=lambda c=cat, f=fu, t=tu, val=raw_v: self._send_live_to_conv(c, f, t, val))
            )
            self._uc_live_host.add_widget(row)


    # ==========================================================================
    # TAB 8: ENGINEERING SOLVERS LAB (SOLVERS 2 TO 6 — INVERSE & SHIFT TOOLS)
    # ==========================================================================
    def _build_tab8_solvers(self, screen):
        wrap = BgBox(orientation="vertical", bg_hex=eng.C_BG)
        screen.add_widget(wrap)

        self._sv_active_sub = "blt_tune"
        self._sv_sub_btns = {}
        self._sv_inited = False
        self._sv_blt_cands = []
        self._sv_blt_drift_txt = ""
        self._sv_tlock_res = None
        self._sv_avg_last = None

        sub_bar = BgGrid(
            cols=5,
            bg_hex=eng.C_RIBBON_BG,
            border_hex=eng.C_RIBBON_BD,
            size_hint_y=None,
            height=dp(36),
            padding=(dp(3), dp(3)),
            spacing=dp(3),
        )
        for sid, label in (
            ("blt_tune", "BLT Tune"),
            ("tlock",    "Tgt-Lock"),
            ("backcalc", "BackCalc"),
            ("stopwav",  "Stop/Wav"),
            ("tuyavg",   "Tuy/Avg"),
        ):
            btn = FlatButton(
                label, bg_hex=eng.C_PILL_BG, fg_hex=eng.C_NAVY, border_hex=eng.C_PILL_BD, font_sp=9.0, height_dp=30,
                on_press_cb=lambda k=sid: self._select_solvers_subtab(k),
            )
            sub_bar.add_widget(btn)
            self._sv_sub_btns[sid] = btn
        wrap.add_widget(sub_bar)

        self.sv_sm = ScreenManager(transition=NoTransition())
        self.sv_screens = {}
        for sid in ("blt_tune", "tlock", "backcalc", "stopwav", "tuyavg"):
            scr = Screen(name=sid)
            self.sv_sm.add_widget(scr)
            self.sv_screens[sid] = scr
        wrap.add_widget(self.sv_sm)

        self._build_solver_s2_blt(self.sv_screens["blt_tune"])
        self._build_solver_s3_tlock(self.sv_screens["tlock"])
        self._build_solver_s4_backcalc(self.sv_screens["backcalc"])
        self._build_solver_s5_stopwav(self.sv_screens["stopwav"])
        self._build_solver_s6_tuyavg(self.sv_screens["tuyavg"])

        self._select_solvers_subtab("blt_tune", sync_now=False)

    def _select_solvers_subtab(self, sub_id, sync_now=True):
        self._sv_active_sub = sub_id
        self.sv_sm.current = sub_id
        for sid, btn in self._sv_sub_btns.items():
            btn.set_style(
                bg_hex=eng.C_PURPLE if sid == sub_id else eng.C_PILL_BG,
                fg_hex="#FFFFFF" if sid == sub_id else eng.C_NAVY,
                border_hex="#4C1D95" if sid == sub_id else eng.C_PILL_BD,
            )
        if sync_now and not self._sv_inited:
            self._sync_solvers_from_live(silent=True)

    def _on_enter_solvers_tab(self):
        if not self._sv_inited:
            self._sync_solvers_from_live(silent=True)

    def _sync_solvers_from_live(self, silent=False):
        """Populate default solver inputs from current live Burden, Ops 52 & BLT state."""
        cfg = self._last_cfg or self._collect_state()
        r = self._last_burden or eng.compute_burden(cfg)
        bf52 = self._last_bf52 or eng.compute_bf52(cfg, r)
        v = bf52.get("vals", {})
        p = cfg["params"]
        bl = cfg["blast"]

        self._sv3_raft_in.text = eng.fmt_num(v.get("r01"), 0, "2050")
        self._sv3_bgv_in.text = eng.fmt_num(v.get("r03"), 3, "2.950")
        self._sv3_pci_in.text = f"{eng.safe_float(cfg['meta'].get('pci_rate_kg_thm'), 155.0):.1f}"
        self._sv3_hbt_in.text = f"{eng.safe_float(bl.get('hbt_c'), 1050.0):.0f}"

        ch_day = eng.safe_float(cfg["meta"].get("charge_rate_hr"), 7.0) * 24.0
        self._sv4_hm_in.text = f"{r['hm_day']:.0f}"
        self._sv4_chg_in.text = f"{ch_day:.0f}"
        self._sv4_cao_in.text = f"{r['cao_pct']:.2f}"
        self._sv4_sio2_in.text = f"{r['sio2_pct']:.2f}"
        self._sv4_mgo_in.text = f"{r['mgo_pct']:.2f}"
        self._sv4_al_in.text = f"{r['al2o3_pct']:.2f}"
        self._sv4_si_in.text = f"{eng.safe_float(cfg['hm_targets'].get('si_pct'), 0.60):.2f}"

        if not self.solver_vars["tuy_ring_spec"].get().strip():
            n_t = int(round(eng.safe_float(p.get("num_tuyeres"), 18.0)))
            d_t = int(round(eng.safe_float(p.get("tuyere_dia_mm"), 120.0)))
            self.solver_vars["tuy_ring_spec"].set(f"{n_t}x{d_t}")

        self._sv_inited = True
        if not silent:
            self._set_status("Synced solver inputs from live plant state", "#86EFAC", 2.4)

    # ------------------------------------------------------------------
    # Solver 2 UI: Reverse BLT Matrix Auto-Tuner + Multi-SL Drift Table
    # ------------------------------------------------------------------
    def _build_solver_s2_blt(self, screen):
        self.sv_s2_scroll, parent = make_scroll_container()
        screen.add_widget(self.sv_s2_scroll)

        c1 = Card(
            "2A. REVERSE BLT MATRIX AUTO-TUNER (TARGET O/C -> RINGS)",
            header_bg=eng.C_NAVY,
            hint_text=eng.TAB_SIMPLE_GUIDES["solve"],
        )
        self._hint_cards.append(c1)
        parent.add_widget(c1)

        g1 = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g1.bind(minimum_height=g1.setter("height"))
        self._sv2_ctr_in = self.solver_vars["blt_ctr_oc"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv2_mid_in = self.solver_vars["blt_mid_oc"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv2_wal_in = self.solver_vars["blt_wal_oc"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv2_crot_in = self.solver_vars["blt_coke_rots"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv2_frot_in = self.solver_vars["blt_fer_rots"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv2_mode_spn = self.solver_vars["blt_tune_mode"].bind_spinner(
            StyledSpinner(text=self.solver_vars["blt_tune_mode"].get(), values=("Both", "Coke Only", "Ferrous Only"), height_dp=30, font_sp=10.5)
        )

        for lbl, w in (
            ("Target Ctr O/C", self._sv2_ctr_in),
            ("Target Mid O/C", self._sv2_mid_in),
            ("Target Wal O/C", self._sv2_wal_in),
            ("Tune Mode",      self._sv2_mode_spn),
            ("Coke Tot Rots",  self._sv2_crot_in),
            ("Fer Tot Rots",   self._sv2_frot_in),
        ):
            g1.add_widget(WrapLabel(lbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
            g1.add_widget(w)
        c1.body.add_widget(g1)

        c1.body.add_widget(
            FlatButton(
                "AUTO-TUNE TOP 3 BLT MATRICES", bg_hex=eng.C_GREEN, font_sp=11, height_dp=36,
                on_press_cb=self._run_solver2_tune,
            )
        )

        self._sv2_out_lbl = WrapLabel(
            "Enter target Center / Middle / Wall O/C and tap AUTO-TUNE.\n"
            "Uses true repose + coke-push + rolling physics and verifies Top 3 matrices.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10, pad_x=6, pad_y=5, min_h=56, monospace=True,
        )
        c1.body.add_widget(self._sv2_out_lbl)

        ap_row = GridLayout(cols=3, size_hint_y=None, height=dp(32), spacing=dp(4))
        for idx in range(3):
            ap_row.add_widget(
                FlatButton(
                    f"APPLY #{idx+1}", bg_hex=eng.C_BLUE if idx == 0 else eng.C_SLATE,
                    font_sp=10.5, height_dp=32,
                    on_press_cb=lambda k=idx: self._apply_solver2_candidate(k),
                )
            )
        c1.body.add_widget(ap_row)

        c2 = Card("2B. MULTI-STOCKLINE DRIFT & ASC CHEAT SHEET", header_bg=eng.C_PURPLE)
        parent.add_widget(c2)

        r_sl = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        r_sl.add_widget(WrapLabel("SLs (m):", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.22, min_h=30))
        self._sv2_sllist_in = self.solver_vars["blt_sl_list"].bind_input(
            StyledInput(halign="left", height_dp=30, font_sp=11, size_hint_x=0.78)
        )
        r_sl.add_widget(self._sv2_sllist_in)
        c2.body.add_widget(r_sl)

        dr_btns = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        dr_btns.add_widget(
            FlatButton("BUILD DRIFT TABLE", bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=34,
                       on_press_cb=self._run_solver2_drift_table)
        )
        dr_btns.add_widget(
            FlatButton("COPY CHEAT SHEET", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=34,
                       on_press_cb=lambda: self._copy_text(self._sv_blt_drift_txt or self._sv2_drift_lbl.text))
        )
        c2.body.add_widget(dr_btns)

        self._sv2_drift_lbl = WrapLabel(
            "Tap BUILD DRIFT TABLE to compute outer-ring ASC trims across all stocklines.",
            fg_hex=eng.C_TEXT, bg_hex=eng.C_ZEBRA,
            font_sp=10, pad_x=5, pad_y=5, min_h=54, monospace=True,
        )
        c2.body.add_widget(self._sv2_drift_lbl)

    def _run_solver2_tune(self):
        def _work():
            cfg = self._collect_state()
            br = eng.compute_burden(cfg)
            try:
                res = eng.solve_blt_reverse_matrix(
                    cfg, br,
                    target_ctr_oc=eng.safe_float(self._sv2_ctr_in.text, 2.2),
                    target_mid_oc=eng.safe_float(self._sv2_mid_in.text, 4.6),
                    target_wal_oc=eng.safe_float(self._sv2_wal_in.text, 4.2),
                    target_coke_rots=eng.safe_float(self._sv2_crot_in.text, 0.0),
                    target_fer_rots=eng.safe_float(self._sv2_frot_in.text, 0.0),
                    tune_mode=self._sv2_mode_spn.text,
                )
                self._sv_blt_cands = res["candidates"]
                tc, tm, tw = res["targets"]
                lines = [f"Target O/C: {tc:.2f}/{tm:.2f}/{tw:.2f} (Mean {res['mean_oc']:.2f})"]
                for c in res["candidates"]:
                    oc = c["oc"]
                    gs = c["gas_pct"]
                    wl = " WALL!" if c["wall_hit"] else ""
                    lines.append("-" * 36)
                    lines.append(f"#{c['rank']} {c['label']} (Err {c['err_pct']:.1f}%){wl}")
                    lines.append(f"  O/C: {oc[0]:.2f} / {oc[1]:.2f} / {oc[2]:.2f} | Gas: {gs[0]:.0f}/{gs[1]:.0f}/{gs[2]:.0f}%")
                    lines.append(f"  C: {c['coke_chart']}")
                    lines.append(f"  F: {c['fer_chart']}")
                self._sv2_out_lbl.text = "\n".join(lines)
                self._set_status(f"BLT Auto-Tuner finished (best err {res['candidates'][0]['err_pct']:.1f}%)", "#86EFAC", 3.0)
            except Exception as exc:
                self.show_error("BLT Auto-Tuner Error", str(exc))

        self._run_busy("BLT Auto-Tuner", "Optimizing & verifying Top 3 BLT matrices...", _work)

    def _apply_solver2_candidate(self, idx):
        if idx >= len(self._sv_blt_cands):
            self.show_error("No Matrix", "Run AUTO-TUNE first to generate candidate matrices.")
            return
        cand = self._sv_blt_cands[idx]
        self._updating = True
        self.blt_vars["coke_chart"].set(cand["coke_chart"], notify=False)
        self.blt_vars["fer_chart"].set(cand["fer_chart"], notify=False)
        self._updating = False
        self.run_blt_simulation(switch_to_charts=False)
        self._set_status(f"Applied Matrix #{cand['rank']} ({cand['label']}) & re-ran BLT!", "#86EFAC", 3.4)

    def _run_solver2_drift_table(self):
        cfg = self._collect_state()
        br = eng.compute_burden(cfg)
        try:
            sl_nums = [float(x.strip()) for x in self._sv2_sllist_in.text.replace(";", ",").split(",") if x.strip()]
            res = eng.compute_multi_stockline_drift_table(cfg, br, sl_list=sl_nums)
            lines = [
                f"Outer Fer: {res['outer_fer_ang']:.0f}d -> Target R={res['target_r_f']:.2f}m (Wall {res['r_throat']:.2f}m)",
                f"{'SL(m)':<6}{'FerR':<6}{'CkR':<6}{'ASC':<6}{'Trim':<7}{'St'}",
                "-" * 36,
            ]
            for row in res["rows"]:
                mk = "*" if row["is_base"] else " "
                st = "HIT!" if row["wall_hit"] else ("BASE" if row["is_base"] else "OK")
                lines.append(
                    f"{row['op_sl']:4.1f}{mk} {row['fer_drop_r']:4.2f}  {row['coke_drop_r']:4.2f}  "
                    f"{row['asc_angle']:4.1f}  {row['asc_trim']:+5.1f}d {st}"
                )
            txt = "\n".join(lines)
            self._sv_blt_drift_txt = txt
            self._sv2_drift_lbl.text = txt
            self._set_status("Built Multi-Stockline Drift Cheat Sheet", "#C4B5FD", 2.5)
        except Exception as exc:
            self.show_error("Drift Table Error", str(exc))

    # ------------------------------------------------------------------
    # Solver 3 UI: Coupled "Target-Lock" Blast & Fuel Solver
    # ------------------------------------------------------------------
    def _build_solver_s3_tlock(self, screen):
        self.sv_s3_scroll, parent = make_scroll_container()
        screen.add_widget(self.sv_s3_scroll)

        c1 = Card("3. COUPLED TARGET-LOCK BLAST & FUEL SOLVER", header_bg=eng.C_NAVY)
        parent.add_widget(c1)

        m_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        m_row.add_widget(WrapLabel("Lock Mode:", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.30, min_h=30))
        self._sv3_mode_spn = self.solver_vars["tlock_mode"].bind_spinner(
            StyledSpinner(
                text=self.solver_vars["tlock_mode"].get(),
                values=("RAFT+BGV (O2+Wind)", "RAFT+BGV (Stm+Wind)", "RAFT Only (O2 Flow)", "RAFT Only (Steam)"),
                height_dp=32, font_sp=10.5, size_hint_x=0.70,
            )
        )
        m_row.add_widget(self._sv3_mode_spn)
        c1.body.add_widget(m_row)

        g = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g.bind(minimum_height=g.setter("height"))
        self._sv3_raft_in = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv3_raft_in.text = "2050"
        self._sv3_bgv_in  = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv3_bgv_in.text  = "2.950"
        self._sv3_pci_in  = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv3_pci_in.text  = "180.0"
        self._sv3_hbt_in  = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv3_hbt_in.text  = "1050"
        self._sv3_rr_in   = self.solver_vars["tlock_coke_rr"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv3_hcr_in  = self.solver_vars["tlock_hbt_credit"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))

        for lbl, w in (
            ("Lock RAFT (C)",   self._sv3_raft_in),
            ("Lock BGV(Th/m)",  self._sv3_bgv_in),
            ("New PCI (kg/t)",  self._sv3_pci_in),
            ("New HBT (C)",     self._sv3_hbt_in),
            ("Coke RR (kg/kg)", self._sv3_rr_in),
            ("HBT Crd (/10C)",  self._sv3_hcr_in),
        ):
            g.add_widget(WrapLabel(lbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
            g.add_widget(w)
        c1.body.add_widget(g)

        b_row = GridLayout(cols=2, size_hint_y=None, height=dp(36), spacing=dp(4))
        b_row.add_widget(
            FlatButton("SYNC LIVE TARGETS", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=36,
                       on_press_cb=lambda: self._sync_solvers_from_live(silent=False))
        )
        b_row.add_widget(
            FlatButton("SOLVE COUPLED", bg_hex=eng.C_GREEN, font_sp=11, height_dp=36,
                       on_press_cb=self._run_solver3_tlock)
        )
        c1.body.add_widget(b_row)

        self._sv3_out_lbl = WrapLabel(
            "Lock RAFT (and BGV), change PCI or HBT, and tap SOLVE COUPLED\n"
            "to get exact simultaneous O2, Wind, Steam & Coke Batch trims.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.2, pad_x=6, pad_y=5, min_h=90, monospace=True,
        )
        c1.body.add_widget(self._sv3_out_lbl)

        ap_row = GridLayout(cols=2, size_hint_y=None, height=dp(36), spacing=dp(4))
        ap_row.add_widget(
            FlatButton("APPLY BLAST + PCI", bg_hex=eng.C_BLUE, font_sp=10.5, height_dp=36,
                       on_press_cb=lambda: self._apply_solver3(include_coke=False))
        )
        ap_row.add_widget(
            FlatButton("APPLY ALL (+COKE)", bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=36,
                       on_press_cb=lambda: self._apply_solver3(include_coke=True))
        )
        c1.body.add_widget(ap_row)

    def _run_solver3_tlock(self):
        cfg = self._collect_state()
        br = eng.compute_burden(cfg)
        bf52 = eng.compute_bf52(cfg, br)
        try:
            res = eng.solve_target_lock_blast(
                cfg, br, bf52,
                target_raft=eng.safe_float(self._sv3_raft_in.text, bf52["vals"].get("r01") or 2050.0),
                target_bgv=eng.safe_float(self._sv3_bgv_in.text, bf52["vals"].get("r03") or 2.95),
                new_pci_rate=eng.safe_float(self._sv3_pci_in.text, cfg["meta"]["pci_rate_kg_thm"]),
                new_hbt_c=eng.safe_float(self._sv3_hbt_in.text, cfg["blast"]["hbt_c"]),
                mode=self._sv3_mode_spn.text,
                coke_rr=eng.safe_float(self._sv3_rr_in.text, 0.85),
                hbt_coke_credit=eng.safe_float(self._sv3_hcr_in.text, 1.5),
            )
            self._sv_tlock_res = res
            lv = res["levers"]
            oc = res["outcomes"]
            st = "EXACT LOCK" if res["converged"] else "CLAMPED"
            lines = [
                f"=== {res['mode']} [{st}] ===",
                "REQUIRED LEVER CHANGES:",
                f"Wind  : {lv['cold_blast'][0]:7.0f} -> {lv['cold_blast'][1]:7.0f} ({lv['cold_blast'][1]-lv['cold_blast'][0]:+.0f})",
                f"O2    : {lv['o2_flow'][0]:7.0f} -> {lv['o2_flow'][1]:7.0f} ({lv['o2_flow'][1]-lv['o2_flow'][0]:+.0f})",
                f"Steam : {lv['steam_tph'][0]:7.2f} -> {lv['steam_tph'][1]:7.2f} ({lv['steam_tph'][1]-lv['steam_tph'][0]:+.2f})",
                f"PCI   : {lv['pci_rate'][0]:7.1f} -> {lv['pci_rate'][1]:7.1f} kg/t",
                f"HBT   : {lv['hbt_c'][0]:7.0f} -> {lv['hbt_c'][1]:7.0f} C",
                f"Coke  : {lv['coke_wet_ch'][0]:7.0f} -> {lv['coke_wet_ch'][1]:7.0f} ({lv['d_coke_wet_ch']:+.0f} kg/ch)",
                "-" * 36,
                "RESULTING STATE:",
                f"RAFT  : {eng.fmt_num(oc['raft'][0],0)} -> {eng.fmt_num(oc['raft'][1],0)} C",
                f"BGV   : {eng.fmt_num(oc['bgv'][0],3)} -> {eng.fmt_num(oc['bgv'][1],3)} Th/m",
                f"O2Enr : {eng.fmt_num(oc['o2_enr'][0],2)} -> {eng.fmt_num(oc['o2_enr'][1],2)} %",
                f"TuyV  : {eng.fmt_num(oc['tuy_vel'][0],1)} -> {eng.fmt_num(oc['tuy_vel'][1],1)} m/s",
                f"Fuel  : {oc['fuel_rate'][0]:.1f} -> {oc['fuel_rate'][1]:.1f} kg/t (B2 {oc['b2'][1]:.3f})",
            ]
            for w in res["warnings"]:
                lines.append(f"! {w}")
            self._sv3_out_lbl.text = "\n".join(lines)
            self._set_status("Solved Target-Lock Blast & Fuel balance", "#86EFAC", 2.8)
        except Exception as exc:
            self.show_error("Target-Lock Solver Error", str(exc))

    def _apply_solver3(self, include_coke=True):
        if not self._sv_tlock_res:
            self.show_error("Solve First", "Tap SOLVE COUPLED before applying.")
            return
        target_cfg = copy.deepcopy(
            self._sv_tlock_res["solved_cfg"] if include_coke else self._sv_tlock_res["solved_cfg_blast_only"]
        )
        def _do():
            self._push_data_to_vars(target_cfg)
            self.recalculate_all()
            tag = "Blast + PCI + Coke trim" if include_coke else "Blast + PCI"
            self._set_status(f"Applied Target-Lock ({tag}) to live tabs", "#86EFAC", 3.2)
        self.show_confirm(
            "Apply Target-Lock Solution",
            "Update live Cold Blast, O2 Flow, Steam, HBT, PCI"
            + (" & Met Coke batch" if include_coke else "")
            + " with the solved values?",
            _do,
        )

    # ------------------------------------------------------------------
    # Solver 4 UI: Actual-vs.-Theoretical Back-Calculator
    # ------------------------------------------------------------------
    def _build_solver_s4_backcalc(self, screen):
        self.sv_s4_scroll, parent = make_scroll_container()
        screen.add_widget(self.sv_s4_scroll)

        c1 = Card("4. ACTUAL-VS.-BURDEN BACK-CALCULATOR (ERROR FINDER)", header_bg=eng.C_NAVY)
        parent.add_widget(c1)

        g = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g.bind(minimum_height=g.setter("height"))
        self._sv4_hm_in   = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_hm_in.text   = "2500"
        self._sv4_chg_in  = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_chg_in.text  = "168"
        self._sv4_cao_in  = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_cao_in.text  = "35.5"
        self._sv4_sio2_in = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_sio2_in.text = "31.5"
        self._sv4_mgo_in  = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_mgo_in.text  = "8.2"
        self._sv4_al_in   = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_al_in.text   = "18.5"
        self._sv4_si_in   = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv4_si_in.text   = "0.60"

        for lbl, w in (
            ("Actual HM (t/d)",  self._sv4_hm_in),
            ("Actual Chg/day",   self._sv4_chg_in),
            ("Act Slag CaO%",    self._sv4_cao_in),
            ("Act Slag SiO2%",   self._sv4_sio2_in),
            ("Act Slag MgO%",    self._sv4_mgo_in),
            ("Act Slag Al2O3%",  self._sv4_al_in),
            ("Actual HM Si%",    self._sv4_si_in),
        ):
            g.add_widget(WrapLabel(lbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
            g.add_widget(w)
        c1.body.add_widget(g)

        b_row = GridLayout(cols=2, size_hint_y=None, height=dp(36), spacing=dp(4))
        b_row.add_widget(
            FlatButton("LOAD THEORETICAL", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=36,
                       on_press_cb=lambda: self._sync_solvers_from_live(silent=False))
        )
        b_row.add_widget(
            FlatButton("FIND HIDDEN DRIFT", bg_hex=eng.C_GREEN, font_sp=11, height_dp=36,
                       on_press_cb=self._run_solver4_backcalc)
        )
        c1.body.add_widget(b_row)

        self._sv4_out_lbl = WrapLabel(
            "Enter actual daily HM, charges & cast slag lab analysis, then tap FIND HIDDEN DRIFT\n"
            "to invert Al2O3 slag volume, implied Fe yield & top weigh/assay drift suspects.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.1, pad_x=6, pad_y=5, min_h=110, monospace=True,
        )
        c1.body.add_widget(self._sv4_out_lbl)

    def _run_solver4_backcalc(self):
        cfg = self._collect_state()
        br = eng.compute_burden(cfg)
        try:
            res = eng.solve_actual_vs_theoretical(
                cfg, br,
                actual_hm_t_day=eng.safe_float(self._sv4_hm_in.text, br["hm_day"]),
                actual_charges_day=eng.safe_float(self._sv4_chg_in.text, cfg["meta"]["charge_rate_hr"] * 24.0),
                act_cao=eng.safe_float(self._sv4_cao_in.text, br["cao_pct"]),
                act_sio2=eng.safe_float(self._sv4_sio2_in.text, br["sio2_pct"]),
                act_mgo=eng.safe_float(self._sv4_mgo_in.text, br["mgo_pct"]),
                act_al2o3=eng.safe_float(self._sv4_al_in.text, br["al2o3_pct"]),
                act_hm_si=eng.safe_float(self._sv4_si_in.text, cfg["hm_targets"]["si_pct"]),
            )
            lines = [
                "=== RECONCILIATION AUDIT ===",
                f"HM/Chg : {res['act_hm_ch']:.2f}t vs Theo {res['theo_hm_ch']:.2f}t ({res['scale_drift_pct']:+.1f}%)",
                f"Fe Yld : {res['implied_fe_y']:.2f}% (Model {res['base_fe_y']:.2f}%)",
                f"Fe Gap : {res['fe_loss_kg_ch']:+.0f} kg Fe/ch (dust/scale)",
                f"Slag B2: {res['act_b2']:.3f} vs Theo {res['theo_b2']:.3f} ({res['dy_b2']:+.3f})",
                f"Al2O3 Tracer Slag: {res['est_slag_vol']:.0f} vs {res['theo_slag_vol']:.0f} kg/t",
                f"Multi-Factor Fit : {res['fit_pct']:.1f}% explained",
                "-" * 36,
                "RANKED HIDDEN DRIFT SUSPECTS:",
            ]
            for i, s in enumerate(res["suspects"], start=1):
                lines.append(f"{i}. {s['name'][:21]:<21} ({s['explain_pct']:2.0f}%)")
                lines.append(f"   Solo: {s['single_delta']:+6.2f} | Joint: {s['joint_delta']:+6.2f} {s['unit']}")
            self._sv4_out_lbl.text = "\n".join(lines)
            self._set_status(f"Back-Calc done (top suspect: {res['suspects'][0]['name']})", "#86EFAC", 3.2)
        except Exception as exc:
            self.show_error("Back-Calc Error", str(exc))

    # ------------------------------------------------------------------
    # Solver 5 UI: Shutdown/Water-Leak Recovery & Burden-Wave Clock
    # ------------------------------------------------------------------
    def _build_solver_s5_stopwav(self, screen):
        self.sv_s5_scroll, parent = make_scroll_container()
        screen.add_widget(self.sv_s5_scroll)

        c1 = Card("5A. SHUTDOWN / WATER-LEAK RECOVERY PLANNER", header_bg=eng.C_NAVY)
        parent.add_widget(c1)

        m_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        m_row.add_widget(WrapLabel("Event Type:", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.32, min_h=30))
        self._sv5_mode_spn = self.solver_vars["stop_mode"].bind_spinner(
            StyledSpinner(
                text=self.solver_vars["stop_mode"].get(), values=("Planned Stop", "Water Leak / Chill"),
                height_dp=32, font_sp=11, size_hint_x=0.68,
            )
        )
        m_row.add_widget(self._sv5_mode_spn)
        c1.body.add_widget(m_row)

        g1 = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g1.bind(minimum_height=g1.setter("height"))
        self._sv5_dur_in  = self.solver_vars["stop_dur_hr"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv5_step_in = self.solver_vars["stop_step_charges"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv5_lpm_in  = self.solver_vars["stop_leak_lpm"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv5_lmin_in = self.solver_vars["stop_leak_min"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        for lbl, w in (
            ("Stop Dur (hr)",  self._sv5_dur_in),
            ("Step Charges",   self._sv5_step_in),
            ("Leak (L/min)",   self._sv5_lpm_in),
            ("Leak Dur (min)", self._sv5_lmin_in),
        ):
            g1.add_widget(WrapLabel(lbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
            g1.add_widget(w)
        c1.body.add_widget(g1)

        c1.body.add_widget(
            FlatButton("CALCULATE RECOVERY PLAN", bg_hex=eng.C_GREEN, font_sp=11, height_dp=36,
                       on_press_cb=self._run_solver5_stop)
        )

        self._sv5_stop_lbl = WrapLabel(
            "Calculates coke blank tonnes, ash-flux (Dol+LS), lightened step-up charges & wind ramp.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.0, pad_x=6, pad_y=5, min_h=88, monospace=True,
        )
        c1.body.add_widget(self._sv5_stop_lbl)

        c2 = Card("5B. BURDEN-CHANGE WAVE ARRIVAL CLOCK", header_bg=eng.C_PURPLE)
        parent.add_widget(c2)

        g2 = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g2.bind(minimum_height=g2.setter("height"))
        self._sv5_time_in = StyledInput(halign="center", height_dp=30, font_sp=11.5)
        self._sv5_time_in.text = datetime.datetime.now().strftime("%H:%M")
        self._sv5_cchg_in = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv5_cchg_in.text = "100"
        self._sv5_cnow_in = StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True); self._sv5_cnow_in.text = "100"
        self._sv5_cast_in = self.solver_vars["wave_casts_day"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        for lbl, w in (
            ("Chg Time HH:MM", self._sv5_time_in),
            ("Casts / Day",    self._sv5_cast_in),
            ("Change Chg #",   self._sv5_cchg_in),
            ("Current Chg #",  self._sv5_cnow_in),
        ):
            g2.add_widget(WrapLabel(lbl, fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
            g2.add_widget(w)
        c2.body.add_widget(g2)

        w_btns = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        w_btns.add_widget(
            FlatButton("SET TIME NOW", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=34,
                       on_press_cb=lambda: setattr(self._sv5_time_in, "text", datetime.datetime.now().strftime("%H:%M")))
        )
        w_btns.add_widget(
            FlatButton("CALC WAVE CLOCK", bg_hex=eng.C_PURPLE, font_sp=10.5, height_dp=34,
                       on_press_cb=self._run_solver5_wave)
        )
        c2.body.add_widget(w_btns)

        self._sv5_wave_lbl = WrapLabel(
            "Predicts exact clock time, charge # and cast offset when your burden change hits the hearth.",
            fg_hex=eng.C_TEXT, bg_hex=eng.C_ZEBRA,
            font_sp=10.0, pad_x=5, pad_y=5, min_h=72, monospace=True,
        )
        c2.body.add_widget(self._sv5_wave_lbl)

    def _run_solver5_stop(self):
        cfg = self._collect_state()
        br = eng.compute_burden(cfg)
        try:
            res = eng.solve_shutdown_recovery(
                cfg, br,
                mode=self._sv5_mode_spn.text,
                duration_hr=eng.safe_float(self._sv5_dur_in.text, 8.0),
                water_leak_lpm=eng.safe_float(self._sv5_lpm_in.text, 25.0),
                leak_duration_min=eng.safe_float(self._sv5_lmin_in.text, 30.0),
                light_charges=int(round(eng.safe_float(self._sv5_step_in.text, 6))),
            )
            lines = [
                res["headline"],
                f"Ash Flux: Dol +{res['extra_dol_kg']:.0f} kg | LS +{res['extra_ls_kg']:.0f} kg",
                "-" * 36,
                "STEP-UP METALLIC SCHEDULE:",
                f"{'Chg':<4}{'Met%':<6}{'Met(kg)':>9}{'Ck(kg)':>8}{'O/C':>6}",
            ]
            for st in res["steps"]:
                lines.append(f"#{st['step']:<3}{st['met_pct']:5.1f}%{st['met_kg']:9.0f}{st['coke_kg']:8.0f}{st['oc']:6.2f}")
            lines.append("-" * 36)
            lines.append("RECOVERY WIND RAMP:")
            for t_s, desc in res["ramp"]:
                lines.append(f"{t_s}: {desc}")
            self._sv5_stop_lbl.text = "\n".join(lines)
            self._set_status("Generated Shutdown / Recovery Charge Schedule", "#86EFAC", 2.8)
        except Exception as exc:
            self.show_error("Recovery Planner Error", str(exc))

    def _run_solver5_wave(self):
        cfg = self._collect_state()
        br = eng.compute_burden(cfg)
        try:
            res = eng.solve_burden_wave_clock(
                cfg, br,
                start_time_hhmm=self._sv5_time_in.text,
                change_charge_no=eng.safe_float(self._sv5_cchg_in.text, 100),
                current_charge_no=eng.safe_float(self._sv5_cnow_in.text, 100),
                casts_per_day=eng.safe_float(self._sv5_cast_in.text, 10.0),
            )
            lines = [
                f"Res Time: {res['res_hr']:.2f} hr ({res['chg_to_tuy']:.1f} chg @ {res['ch_hr']:.1f} ch/h)",
                "-" * 36,
            ]
            for m in res["milestones"]:
                lines.append(f"{m['stage']}")
                lines.append(
                    f"  @ {m['clock_str']} | Chg#{m['at_charge']} | +{m['cast_offset']:.1f} casts ({m['status']})"
                )
            self._sv5_wave_lbl.text = "\n".join(lines)
            self._set_status("Calculated Burden-Wave Arrival Clock", "#C4B5FD", 2.5)
        except Exception as exc:
            self.show_error("Wave Clock Error", str(exc))

    # ------------------------------------------------------------------
    # Solver 6 UI: Uneven Tuyere Ring + PCI m-Factor & Shift Averager
    # ------------------------------------------------------------------
    def _build_solver_s6_tuyavg(self, screen):
        self.sv_s6_scroll, parent = make_scroll_container()
        screen.add_widget(self.sv_s6_scroll)

        c1 = Card("6A. UNEVEN TUYERE RING, RACEWAY DR & PCI m-FACTOR", header_bg=eng.C_NAVY)
        parent.add_widget(c1)

        r_spec = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        r_spec.add_widget(WrapLabel("Ring Spec:", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.26, min_h=30))
        self._sv6_ring_in = self.solver_vars["tuy_ring_spec"].bind_input(
            StyledInput(
                halign="left", height_dp=30, font_sp=11.5, size_hint_x=0.74,
                hint_text="e.g. 16x120, 1x110, 1x0 (0=plugged)",
            )
        )
        r_spec.add_widget(self._sv6_ring_in)
        c1.body.add_widget(r_spec)

        g1 = GridLayout(cols=4, size_hint_y=None, spacing=dp(3), row_default_height=dp(32))
        g1.bind(minimum_height=g1.setter("height"))
        self._sv6_vm_in = self.solver_vars["tuy_pci_vm"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        self._sv6_ck_in = self.solver_vars["tuy_coke_size"].bind_input(StyledInput(halign="right", height_dp=30, font_sp=11.5, numeric=True))
        g1.add_widget(WrapLabel("PCI Coal VM%", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
        g1.add_widget(self._sv6_vm_in)
        g1.add_widget(WrapLabel("Coke Size mm", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, pad_x=2, min_h=28))
        g1.add_widget(self._sv6_ck_in)
        c1.body.add_widget(g1)

        t_btns = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(4))
        t_btns.add_widget(
            FlatButton("USE LIVE RING", bg_hex=eng.C_SLATE, font_sp=10.5, height_dp=34,
                       on_press_cb=self._sv6_fill_live_ring)
        )
        t_btns.add_widget(
            FlatButton("SOLVE TUYERES & m", bg_hex=eng.C_GREEN, font_sp=10.5, height_dp=34,
                       on_press_cb=self._run_solver6_tuyeres)
        )
        c1.body.add_widget(t_btns)

        self._sv6_tuy_lbl = WrapLabel(
            "Enter uneven tuyeres (e.g. '16x120, 1x110, 1x0') to compute blast velocity,\n"
            "kinetic energy, raceway depth DR, PCI overload & stoichiometric m-factor.",
            fg_hex=eng.C_NAVY, bg_hex=eng.C_ACCENT,
            font_sp=10.0, pad_x=6, pad_y=5, min_h=88, monospace=True,
        )
        c1.body.add_widget(self._sv6_tuy_lbl)

        c2 = Card("6B. SHIFT HEAT-LOAD & CAST WEIGHTED AVERAGER", header_bg=eng.C_PURPLE)
        parent.add_widget(c2)

        am_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(4))
        am_row.add_widget(WrapLabel("Log Type:", fg_hex=eng.C_TEXT, font_sp=10.5, bold=True, size_hint_x=0.26, min_h=30))
        self._sv6_avg_spn = self.solver_vars["avg_mode"].bind_spinner(
            StyledSpinner(
                text=self.solver_vars["avg_mode"].get(),
                values=("Heat Load (GJ/hr)", "Cast Lab (Weighted)"),
                height_dp=32, font_sp=10.5, size_hint_x=0.74,
            )
        )
        self._sv6_avg_spn.bind(text=self._on_sv6_avg_mode_change)
        am_row.add_widget(self._sv6_avg_spn)
        c2.body.add_widget(am_row)

        self._sv6_avg_hint = WrapLabel(
            "Paste rows: [Hour] Total  BoshBelly  Effective  (space/comma/tab separated)",
            fg_hex=eng.C_MUTED, font_sp=9.5, pad_x=2, min_h=18,
        )
        c2.body.add_widget(self._sv6_avg_hint)

        self._sv6_avg_in = self.solver_vars["avg_log_text"].bind_input(
            StyledInput(multiline=True, height_dp=108, halign="left", font_sp=10.5)
        )
        c2.body.add_widget(self._sv6_avg_in)

        ab_row = GridLayout(cols=4, size_hint_y=None, height=dp(34), spacing=dp(3))
        ab_row.add_widget(
            FlatButton("SAMPLE", bg_hex=eng.C_SLATE, font_sp=9.8, height_dp=34,
                       on_press_cb=self._sv6_load_sample_log)
        )
        ab_row.add_widget(
            FlatButton("COMPUTE", bg_hex=eng.C_GREEN, font_sp=9.8, height_dp=34,
                       on_press_cb=self._run_solver6_avg)
        )
        ab_row.add_widget(
            FlatButton("COPY", bg_hex=eng.C_BLUE, font_sp=9.8, height_dp=34,
                       on_press_cb=lambda: self._copy_text(self._sv6_avg_lbl.text))
        )
        ab_row.add_widget(
            FlatButton("PUSH->T1", bg_hex=eng.C_PURPLE, font_sp=9.8, height_dp=34,
                       on_press_cb=self._sv6_push_cast_to_tab1)
        )
        c2.body.add_widget(ab_row)

        self._sv6_avg_lbl = WrapLabel(
            "Tap COMPUTE for shift averages, min/max, spike alerts & weighted cast stats.",
            fg_hex=eng.C_TEXT, bg_hex=eng.C_ZEBRA,
            font_sp=10.0, pad_x=5, pad_y=5, min_h=66, monospace=True,
        )
        c2.body.add_widget(self._sv6_avg_lbl)

    def _sv6_fill_live_ring(self):
        p = (self._last_cfg or self._collect_state())["params"]
        n_t = int(round(eng.safe_float(p.get("num_tuyeres"), 18.0)))
        d_t = int(round(eng.safe_float(p.get("tuyere_dia_mm"), 120.0)))
        self._sv6_ring_in.text = f"{n_t}x{d_t}"
        self._run_solver6_tuyeres()

    def _run_solver6_tuyeres(self):
        cfg = self._collect_state()
        br = eng.compute_burden(cfg)
        bf52 = eng.compute_bf52(cfg, br)
        try:
            res = eng.solve_uneven_tuyeres(
                cfg, br, bf52,
                tuyere_spec_str=self._sv6_ring_in.text,
                pci_vm_pct=eng.safe_float(self._sv6_vm_in.text, 32.0),
                coke_size_mm=eng.safe_float(self._sv6_ck_in.text, 45.0),
            )
            lines = [
                f"Open: {res['open_tuy']}/{res['total_tuy']} (Plugged: {res['plugged_tuy']})",
                f"Vel : {res['v_exit']:.1f} m/s (Nom {res['v_nominal']:.1f}, {res['v_delta_pct']:+.1f}%)",
                f"KE  : {res['ke_avg']:.1f} kJ/s | DR: {res['dr_avg']:.2f} m (HR {res['hearth_r']:.2f}m)",
                f"PCI : {res['pci_per_tuy']:.1f} kg/h/tuy ({res['pci_overload_pct']:+.1f}% load)",
                "-" * 36,
                f"PCI m-Factor : {res['m_factor']:.2f} | O2/C: {res['o2_c_ratio']:.2f} Nm3/kg",
                f"PCI Burnout  : {res['burnout_pct']:.1f}% | Char: {res['unburnt_char_thm']:.1f} kg/t",
                f"Status: {res['char_verdict']}",
                "-" * 36,
                f"{'Grp':<8}{'Vel':>6}{'KE':>6}{'DR(m)':>7}{'St'}",
            ]
            for g in res["groups"]:
                gl = f"{g['count']}x{g['dia_mm']:.0f}"
                lines.append(f"{gl:<8}{g['vel_ms']:6.1f}{g['ke_kjs']:6.0f}{g['dr_m']:7.2f} {g['status']}")
            self._sv6_tuy_lbl.text = "\n".join(lines)
            self._set_status(f"Tuyeres solved: DR={res['dr_avg']:.2f}m, m={res['m_factor']:.2f}", "#86EFAC", 2.8)
        except Exception as exc:
            self.show_error("Tuyere Solver Error", str(exc))

    def _on_sv6_avg_mode_change(self, _inst, mode):
        if mode == "Heat Load (GJ/hr)":
            self._sv6_avg_hint.text = "Paste rows: [Hour] Total  BoshBelly  Effective  (GJ/hr)"
        else:
            self._sv6_avg_hint.text = "Paste rows: [Cast] Tonnes  TempC  Si%  S%  [B2  MgO%]"
        if not self._updating:
            self._sv6_load_sample_log()

    def _sv6_load_sample_log(self):
        if self._sv6_avg_spn.text == "Heat Load (GJ/hr)":
            self._sv6_avg_in.text = (
                "06:00  42.1  18.2  35.0\n"
                "07:00  43.8  19.0  36.1\n"
                "08:00  45.2  19.8  37.4\n"
                "09:00  44.0  18.9  36.5"
            )
        else:
            self._sv6_avg_in.text = (
                "C1  145  1485  0.58  0.032  1.15  8.1\n"
                "C2  160  1495  0.64  0.029  1.17  8.0\n"
                "C3  135  1478  0.55  0.036  1.13  7.9"
            )

    def _run_solver6_avg(self):
        try:
            res = eng.compute_weighted_shift_averages(self._sv6_avg_in.text, mode=self._sv6_avg_spn.text)
            self._sv_avg_last = res
            if res["mode"] == "Heat Load (GJ/hr)":
                m, lo, hi = res["means"], res["mins"], res["maxs"]
                lines = [
                    f"=== HEAT LOAD ({res['count']} hrs) ===",
                    f"Total     : {m['total']:6.2f} GJ/h [{lo['total']:.1f}-{hi['total']:.1f}]",
                    f"Bosh&Belly: {m['bosh_belly']:6.2f} GJ/h ({res['bb_pct']:.1f}% of Tot)",
                    f"Effective : {m['effective']:6.2f} GJ/h ({res['eff_pct']:.1f}% of Tot)",
                    "Spikes    : " + (", ".join(res["flags"]) if res["flags"] else "None (Stable)"),
                ]
            else:
                b2_s = eng.fmt_num(res["w_b2"], 3)
                mg_s = eng.fmt_num(res["w_mgo"], 2)
                lines = [
                    f"=== WEIGHTED CASTS ({res['count']} | {res['total_tonnes']:,.0f} t) ===",
                    f"Avg Cast  : {res['avg_cast_t']:.1f} t/cast",
                    f"W-Temp    : {eng.fmt_num(res['w_temp'], 1)} C",
                    f"W-Si / S  : {eng.fmt_num(res['w_si'], 3)}% / {eng.fmt_num(res['w_s'], 4)}%",
                    f"W-B2 / MgO: {b2_s} / {mg_s}%",
                    "Flags     : " + (" | ".join(res["flags"]) if res["flags"] else "All casts in spec"),
                ]
            self._sv6_avg_lbl.text = "\n".join(lines)
            self._set_status("Computed shift weighted averages", "#86EFAC", 2.5)
        except Exception as exc:
            self.show_error("Averager Error", str(exc))

    def _sv6_push_cast_to_tab1(self):
        if not self._sv_avg_last or self._sv_avg_last.get("mode") != "Cast Lab (Weighted)":
            self.show_error("Cast Mode Required", "Compute a 'Cast Lab (Weighted)' average first to push HM Temp/Si/S to Tab 1.")
            return
        res = self._sv_avg_last
        self._updating = True
        if res["w_temp"] is not None:
            self.hm_vars["temp_c"].set(f"{res['w_temp']:.1f}", notify=False)
        if res["w_si"] is not None:
            self.hm_vars["si_pct"].set(f"{res['w_si']:.2f}", notify=False)
        if res["w_s"] is not None:
            self.hm_vars["s_pct"].set(f"{res['w_s']:.3f}", notify=False)
        self._updating = False
        self.recalculate_all()
        self._set_status("Pushed weighted HM Temp, Si% & S% to Tab 1!", "#86EFAC", 3.0)


if __name__ == "__main__":
    try:
        BFMasterKivyApp().run()
    except Exception:
        import traceback
        try:
            _log_p = os.path.join(os.path.dirname(os.path.realpath(__file__)), "bf_crash_log.txt")
            with open(_log_p, "w", encoding="utf-8") as _fh:
                _fh.write(traceback.format_exc())
        except Exception:
            pass
        raise
