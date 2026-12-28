"""Midnight studio: FitTracker's palette tokens and stateless, motion-ready controls."""
import flet as ft

import data as db
from i18n import LANG, tr

LIGHT = db.peek("theme") == "light"

# ---- palette: near-black canvas, azure = food, violet = training, electric cyan = momentum ----
BG = "#090B12"
SURFACE = "#121624"
FG = "#F3F5FC"
INK = "#04050A"
MUTED = "#98A0B8"
LINE = "#252B3F"
PALE = "#1A2033"
ACCENT = "#2A6BEA"
ACCENT_END = "#5B4BEA"
ACCENT_DEEP = "#A8C0FF"
ACCENT_SOFT = "#1B2A55"
ACCENT_BRIGHT = "#8AB4FF"
ENERGY = "#8A4FEA"
ENERGY_END = "#6A3AD8"
ENERGY_TEXT = "#C9A9FF"
ENERGY_SOFT = "#261B47"
SUN = "#5FD4FF"
GOLD_TEXT = "#93DEFF"
SUN_SOFT = "#11304B"
DANGER = "#FF7280"
DANGER_SOFT = "#3B1622"
UNDER = "#4EA8DD"
UNDER_TEXT = "#86D4FA"
WHITE = "#FFFFFF"
ON_DARK = "#C9D2EE"
RAIL_BG = "#05060B"
RAIL_MUTED = "#8D95B0"
HERO_END = "#241B4F"

if LIGHT:
    BG = "#F4F6FB"
    SURFACE = "#FFFFFF"
    FG = "#141A2E"
    MUTED = "#596280"
    LINE = "#D9DEEC"
    PALE = "#E9ECF5"
    ACCENT_DEEP = "#1D4FBF"
    ACCENT_SOFT = "#E1EBFF"
    ENERGY_TEXT = "#5B2DB8"
    ENERGY_SOFT = "#EEE5FF"
    SUN = "#38BDF0"
    GOLD_TEXT = "#08658A"
    SUN_SOFT = "#DDF3FC"
    DANGER = "#C22D3D"
    DANGER_SOFT = "#FDE6E9"
    UNDER_TEXT = "#1B6C9C"

DISPLAY = "Georgia"
W = ft.FontWeight
CENTER = ft.MainAxisAlignment.CENTER
SPACE = ft.MainAxisAlignment.SPACE_BETWEEN
CROSS_CENTER = ft.CrossAxisAlignment.CENTER
CROSS_START = ft.CrossAxisAlignment.START
CROSS_END = ft.CrossAxisAlignment.END
STRETCH = ft.CrossAxisAlignment.STRETCH
EASE = ft.Animation(220, ft.AnimationCurve.EASE_OUT)
FAST = ft.Animation(160, ft.AnimationCurve.EASE_OUT)
POP = ft.Animation(340, ft.AnimationCurve.EASE_OUT_BACK)


def tint(color, alpha):
    return ft.Colors.with_opacity(alpha, color)


def soft_shadow(alpha=0.34, y=10, blur=24):
    return [ft.BoxShadow(blur_radius=blur, spread_radius=0, color=tint(INK, alpha * (0.3 if LIGHT else 1)),
                         offset=ft.Offset(0, y))]


def T(text, size=14, color=FG, weight=W.W_400, display=False, italic=False, **kw):
    if display:
        kw["font_family"] = DISPLAY
    if italic:
        kw["italic"] = True
    return ft.Text(tr(text), size=size, color=color, weight=weight, **kw)


def kicker(text, color=MUTED):
    return ft.Text(tr(text).upper(), size=10.5, weight=W.W_700, color=color,
                   style=ft.TextStyle(letter_spacing=0 if LANG == "bn" else 1.25))


def badge(icon, fg, bg, size=44):
    return ft.Container(width=size, height=size, border_radius=int(size * 0.34), bgcolor=bg,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(icon, size=int(size * 0.48), color=fg))


def icon_button(icon, on_click, color=MUTED, tooltip=None, bg=None, size=44):
    return ft.IconButton(icon=icon, icon_size=19, icon_color=color, tooltip=tr(tooltip),
                         on_click=on_click, width=size, height=size,
                         style=ft.ButtonStyle(bgcolor=bg,
                                              shape=ft.RoundedRectangleBorder(radius=13)))


def chip(text, color=MUTED, bg=PALE, icon=None):
    kids = []
    if icon is not None:
        kids.append(ft.Icon(icon, size=14, color=color))
    kids.append(T(text, 11.5, color, W.W_600))
    return ft.Container(content=ft.Row(kids, spacing=4, tight=True, vertical_alignment=CROSS_CENTER,
                                       alignment=CENTER),
                        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                        border_radius=999, bgcolor=bg)


def mini_action(text, icon, on_click, color=ACCENT_DEEP, bg=ACCENT_SOFT):
    btn = ft.Container(
        content=ft.Row([ft.Icon(icon, size=15, color=color),
                        T(text, 12, color, W.W_600)], spacing=4, alignment=CENTER,
                       vertical_alignment=CROSS_CENTER),
        padding=ft.Padding.symmetric(horizontal=11, vertical=7), border_radius=999,
        bgcolor=bg, ink=True, on_click=on_click, animate=EASE, ink_color=tint(color, 0.12))

    def hover(e):
        btn.bgcolor = tint(color, 0.18) if e.data else bg
        btn.update()

    btn.on_hover = hover
    return btn


def action_button(text, icon, on_click, c1, c2, fg, height=52):
    btn = ft.Container(
        content=ft.Row([ft.Icon(icon, size=19, color=fg),
                        T(text, 14, fg, W.W_700)], spacing=8, alignment=CENTER,
                       vertical_alignment=CROSS_CENTER),
        height=height, border_radius=17, alignment=ft.Alignment.CENTER, ink=True,
        gradient=ft.LinearGradient(begin=ft.Alignment.CENTER_LEFT,
                                   end=ft.Alignment.CENTER_RIGHT, colors=[c1, c2]),
        shadow=[ft.BoxShadow(blur_radius=20, spread_radius=0, color=tint(c2, 0.45),
                             offset=ft.Offset(0, 9))],
        ink_color=tint(WHITE, 0.20), on_click=on_click, animate=EASE,
        animate_scale=POP, scale=1)

    def hover(e):
        e.control.scale = 1.015 if e.data else 1
        e.control.update()

    btn.on_hover = hover
    return btn


def soft_button(text, on_click, color=ACCENT_DEEP, bg=ACCENT_SOFT, icon=None, height=48):
    kids = []
    if icon is not None:
        kids.append(ft.Icon(icon, size=18, color=color))
    kids.append(T(text, 13.5, color, W.W_600))
    btn = ft.Container(
        content=ft.Row(kids, spacing=7, alignment=CENTER, vertical_alignment=CROSS_CENTER),
        height=height, border_radius=16, bgcolor=bg, alignment=ft.Alignment.CENTER,
        ink=True, on_click=on_click, animate=EASE)

    def hover(e):
        btn.bgcolor = tint(color, 0.18) if e.data else bg
        btn.update()

    btn.on_hover = hover
    return btn


def field(text, accent=ACCENT_DEEP, **kw):
    return ft.TextField(label=tr(text), filled=True, fill_color=BG, bgcolor=BG, border_radius=16,
                        border_color=LINE, focused_border_color=accent, color=FG,
                        cursor_color=accent, label_style=ft.TextStyle(color=MUTED, size=13),
                        text_size=15, content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
                        **kw)


def empty_state(icon, title, body, color=ACCENT_DEEP, bg=ACCENT_SOFT):
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=18, vertical=22), border_radius=20,
        bgcolor=BG, border=ft.Border.all(1, LINE),
        content=ft.Column([
            badge(icon, color, bg, 46),
            T(title, 16, FG, W.W_700, display=True),
            T(body, 12.5, MUTED, text_align=ft.TextAlign.CENTER, max_lines=3),
        ], spacing=7, horizontal_alignment=CROSS_CENTER))


def stat_card(value, label, color, bg, icon, value_size=30):
    return ft.Container(
        expand=1, padding=ft.Padding.all(14), border_radius=22, bgcolor=bg,
        border=ft.Border.all(1, tint(color, 0.18)),
        content=ft.Column([
            ft.Icon(icon, size=18, color=color),
            T(str(value), value_size, color, W.W_700, display=True),
            ft.Container(height=27, alignment=ft.Alignment.TOP_LEFT, content=ft.Text(
                tr(label).upper(), size=9.5, weight=W.W_700, color=MUTED, max_lines=2,
                style=ft.TextStyle(letter_spacing=0 if LANG == "bn" else 0.8, height=1.2))),
        ], spacing=2))
