"""EGO: food checklist + calorie counter + custom workouts. Python + Flet."""
import asyncio
import calendar as pycal
import time
from datetime import date, datetime, timedelta

import flet as ft

import data as db
from i18n import LANG, tr
from theme import (
    ACCENT, ACCENT_BRIGHT, ACCENT_DEEP, ACCENT_END, ACCENT_SOFT, BG, CENTER, CROSS_CENTER,
    CROSS_END, CROSS_START, DANGER, DANGER_SOFT, DISPLAY, EASE, ENERGY, ENERGY_END, ENERGY_SOFT,
    ENERGY_TEXT, FAST, LIGHT, FG, GOLD_TEXT, HERO_END, INK, LINE, MUTED, ON_DARK, PALE, POP, RAIL_BG,
    RAIL_MUTED, SPACE, STRETCH, SUN, SUN_SOFT, SURFACE, UNDER, UNDER_TEXT, W, WHITE, action_button,
    badge, chip, empty_state, field, icon_button, kicker, mini_action, soft_button, soft_shadow,
    stat_card, T, tint,
)

IC = ft.Icons
RAIL_W = 236
BREAK = 960
ui = {}


def content_width(w):
    return max(320, min(1240, int(w - RAIL_W - 64)))


def main(page: ft.Page):
    db.init()
    page.title = "EGO"
    page.theme_mode = ft.ThemeMode.LIGHT if LIGHT else ft.ThemeMode.DARK
    scheme = ft.ColorScheme(
        primary=ACCENT_DEEP, on_primary=WHITE if LIGHT else INK, primary_container=ACCENT_SOFT,
        on_primary_container=ACCENT_DEEP, secondary=ENERGY_TEXT, on_secondary=INK,
        secondary_container=ENERGY_SOFT, on_secondary_container=ENERGY_TEXT,
        tertiary=SUN, on_tertiary=INK, tertiary_container=SUN_SOFT, on_tertiary_container=GOLD_TEXT,
        error=DANGER, on_error=INK, error_container=DANGER_SOFT, on_error_container=DANGER,
        surface=SURFACE, on_surface=FG, surface_container=PALE, surface_container_high=LINE,
        on_surface_variant=MUTED, outline=LINE, outline_variant=LINE, surface_tint=ACCENT,
        inverse_surface=FG, on_inverse_surface=BG, shadow=INK, scrim=INK)
    page.theme = ft.Theme(color_scheme=scheme, scaffold_bgcolor=BG)
    page.dark_theme = ft.Theme(color_scheme=scheme, scaffold_bgcolor=BG)
    page.bgcolor = BG
    page.padding = 0
    page.spacing = 0
    try:
        page.window.min_width = 390
        page.window.min_height = 640
    except Exception:
        pass

    today = date.today()
    plan_day = db.suggest_day(today)
    st = {"tab": 0, "sel": today, "year": today.year, "month": today.month,
          "edit_food": None, "rest_id": 0, "lift": None, "draft": None, "plan_day": plan_day, "wk_day": plan_day}

    width0 = page.width or 0
    mobile0 = bool(page.platform and page.platform.is_mobile())
    ui.clear()
    ui.update({
        "wide": (width0 >= BREAK) if width0 else (not mobile0),
        "phone": (width0 < 560) if width0 else mobile0,
        "last_w": width0, "holder": None, "rail_items": {}, "shell": 0, "st": st,
    })
    ui["content_w"] = content_width(width0 or 1280) if ui["wide"] else 0

    # ---------- building blocks ----------
    def toast(msg):
        page.show_dialog(ft.SnackBar(content=T(msg, 13.5, BG, W.W_500), bgcolor=FG,
                                         behavior=ft.SnackBarBehavior.FLOATING,
                                         shape=ft.RoundedRectangleBorder(radius=14)))

    def panel(*controls, padding=None, gradient=None, border=LINE, spacing=12, radius=None,
              shadow_it=True, **kw):
        return ft.Container(
            content=ft.Column(list(controls), spacing=spacing, horizontal_alignment=STRETCH),
            padding=padding or (24 if ui["wide"] else 18),
            border_radius=radius or (28 if ui["wide"] else 24), gradient=gradient,
            bgcolor=None if gradient else SURFACE, border=ft.Border.all(1, border),
            shadow=soft_shadow() if shadow_it else None, animate=EASE, **kw)

    def page_head(eyebrow, title, sub=None):
        items = [kicker(eyebrow, ACCENT_DEEP),
                 T(title, 38 if ui["wide"] else 32, FG, W.W_700, display=True)]
        if sub:
            items.append(T(sub, 13.5, MUTED, max_lines=2))
        return ft.Column(items, spacing=4, horizontal_alignment=CROSS_START)

    def cols(parts, ratios, spacing=16):
        if ui["wide"]:
            return ft.Row([ft.Container(content=p, expand=r) for p, r in zip(parts, ratios)],
                          spacing=spacing, vertical_alignment=CROSS_START)
        return ft.Column(parts, spacing=spacing, horizontal_alignment=STRETCH)

    def panel_head(icon, title, sub, fg=ACCENT_DEEP, bg=ACCENT_SOFT, trailing=None):
        left = ft.Row([badge(icon, fg, bg, 46),
                       ft.Column([T(title, 23, FG, W.W_700, display=True),
                                  T(sub, 12.5, MUTED, max_lines=2)], spacing=2, expand=True)],
                      spacing=12, vertical_alignment=CROSS_CENTER, expand=trailing is not None)
        if trailing is None:
            return left
        return ft.Row([left, trailing], spacing=10, vertical_alignment=CROSS_CENTER)

    def sun_motif(size):
        r = int(size * 0.64)
        return ft.Container(width=size, height=int(size * 0.86), content=ft.Stack([
            ft.Container(width=r, height=r, border_radius=r // 2, right=0, top=0,
                         gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT,
                                                    end=ft.Alignment.BOTTOM_RIGHT,
                                                    colors=[SUN, ENERGY]),
                         shadow=[ft.BoxShadow(blur_radius=34, spread_radius=0,
                                              color=tint(ENERGY, 0.55), offset=ft.Offset(0, 10))]),
            ft.Container(width=size, height=10, border_radius=6, left=0, bottom=24,
                         bgcolor=tint(WHITE, 0.26)),
            ft.Container(width=int(size * 0.68), height=10, border_radius=6, right=0, bottom=8,
                         bgcolor=tint(WHITE, 0.16)),
        ]))

    def meta_chips(w):
        out = []
        if w["sets"] and w["reps"]:
            out.append(chip(f"{w['sets']}×{w['reps']}", ENERGY_TEXT, ENERGY_SOFT))
        elif w["sets"]:
            out.append(chip(f"{w['sets']} sets", ENERGY_TEXT, ENERGY_SOFT))
        elif w["reps"]:
            out.append(chip(f"{w['reps']} reps", ENERGY_TEXT, ENERGY_SOFT))
        wt = (w.get("weight") or "").strip()
        if wt:
            out.append(chip(wt if not wt[-1].isdigit() else wt + " kg", GOLD_TEXT, SUN_SOFT))
        if not out and w.get("detail"):
            out.append(chip(w["detail"], MUTED, PALE))
        return out

    def day_pills(selected, on_pick, accent=ENERGY, fg=WHITE):
        pills = []
        for k in db.PLAN_DAYS:
            on = k == selected
            pills.append(ft.Container(
                content=T(f"Day {k}", 12.5, fg if on else MUTED, W.W_700, text_align=ft.TextAlign.CENTER),
                expand=1, height=40, alignment=ft.Alignment.CENTER, border_radius=14,
                bgcolor=accent if on else BG, border=ft.Border.all(1, accent if on else LINE),
                shadow=[ft.BoxShadow(blur_radius=12, spread_radius=0, color=tint(accent, 0.45),
                                     offset=ft.Offset(0, 5))] if on else None,
                animate=EASE, ink=True, ink_color=tint(WHITE, 0.14),
                on_click=lambda e, k=k: on_pick(k)))
        return ft.Row(pills, spacing=6)

    def tick_row(name, accent, checked, on_toggle, trailing=(), sub="", leading_chips=(),
                 on_edit=None, check_fg=WHITE):
        state = {"on": checked}
        icon = ft.Icon(IC.CHECK, size=16, color=check_fg, scale=1 if checked else 0,
                       animate_scale=POP)
        box = ft.Container(content=icon, width=28, height=28, border_radius=14,
                           alignment=ft.Alignment.CENTER, animate=EASE)
        body = [T(name, 14.5, FG, W.W_600)]
        extras = list(leading_chips)
        if extras or sub:
            bits = extras + ([T(sub, 11.5, MUTED)] if sub else [])
            body.append(ft.Row(bits, spacing=6, wrap=True, run_spacing=4,
                               vertical_alignment=CROSS_CENTER))
        right = list(trailing)
        if on_edit:
            right.append(icon_button(IC.EDIT_OUTLINED, lambda e: on_edit(), MUTED, "Edit", None, 44))
        row = ft.Container(
            content=ft.Row([box, ft.Column(body, spacing=5, expand=True,
                                           horizontal_alignment=STRETCH), *right],
                           spacing=10, vertical_alignment=CROSS_CENTER),
            padding=ft.Padding.symmetric(horizontal=10, vertical=8), border_radius=16,
            animate=EASE, ink=True, ink_color=tint(accent, 0.08))

        def paint():
            on = state["on"]
            box.bgcolor = accent if on else PALE
            box.border = ft.Border.all(2, accent if on else tint(MUTED, 0.7))
            icon.scale = 1 if on else 0
            row.bgcolor = tint(accent, 0.18) if on else BG
            row.border = ft.Border.all(1, tint(accent, 0.75) if on else LINE)
            row.shadow = [ft.BoxShadow(blur_radius=14, spread_radius=0, color=tint(accent, 0.22),
                                       offset=ft.Offset(0, 5))] if on else None

        def tap(e):
            state["on"] = not state["on"]
            paint()
            on_toggle(state["on"])

        row.on_click = tap
        paint()
        return row

    def dialog_width(limit=440):
        return min(limit, max(270, int((page.width or 420) - 72)))

    # ---------- rest timer (floating button stays visible on every tab) ----------
    def stop_rest(e=None):
        st["rest_id"] += 1
        page.floating_action_button = None
        page.update()

    def start_rest(seconds):
        st["rest_id"] += 1
        mine, end = st["rest_id"], time.monotonic() + seconds
        label = T("", 15, WHITE, W.W_700)
        page.floating_action_button = ft.FloatingActionButton(
            content=ft.Row([ft.Icon(IC.TIMER, color=WHITE, size=18), label,
                            ft.Icon(IC.CLOSE, color=WHITE, size=16)], tight=True, spacing=6),
            width=120, bgcolor=ENERGY, tooltip="Stop rest timer", on_click=stop_rest)

        async def run():
            while mine == st["rest_id"]:
                left = int(end - time.monotonic() + 0.99)
                if left <= 0:
                    stop_rest()
                    toast("Rest over. Next set!")
                    return
                label.value = f"{left // 60}:{left % 60:02d}"
                page.update()
                await asyncio.sleep(0.25)

        page.run_task(run)

    def log_sets_dialog(w, day, on_saved):
        iso = day.isoformat()
        last = db.last_sets(w["id"], iso)
        saved = db.get_sets(iso, w["id"])
        rows = ft.Column(spacing=8, tight=True)

        def add_row(reps="", kg=None, hint=(None, None)):
            rows.controls.append(ft.Row([
                field("Reps", ENERGY_TEXT, value=str(reps), expand=1,
                      hint_text=str(hint[0] or ""), keyboard_type=ft.KeyboardType.NUMBER),
                field("kg", ENERGY_TEXT, value="" if kg is None else f"{kg:g}", expand=1,
                      hint_text="" if hint[1] is None else f"{hint[1]:g}",
                      keyboard_type=ft.KeyboardType.NUMBER)], spacing=8))

        prev = last[1] if last else []
        for i in range(max(len(saved), 0 if saved else max(len(prev), w["sets"] or 3))):
            if saved:
                add_row(*saved[i])
            else:
                add_row(hint=prev[i] if i < len(prev) else (w["reps"], None))

        def more(e):
            add_row()
            page.update()

        def copy_last(e):
            rows.controls.clear()
            for r, kg in prev:
                add_row(r, kg)
            page.update()

        def save(rest):
            out = []
            try:
                for row in rows.controls:
                    reps, kg = [(c.value or "").strip().replace(",", ".") for c in row.controls]
                    if not reps and not kg:
                        continue
                    r, k = int(reps), float(kg) if kg else None
                    if r <= 0 or (k is not None and not 0 <= k <= 1000):
                        raise ValueError
                    out.append((r, k))
            except ValueError:
                toast("Each set needs whole reps; kg is optional")
                return
            old = db.records(w["id"], exclude=iso)
            db.save_sets(iso, w["id"], out)
            best_kg = max((k or 0 for _, k in out), default=0)
            is_pr = (best_kg > old["kg"][0] if "kg" in old else
                     bool(old) and max((r for r, _ in out), default=0) > old["reps"][0])
            page.pop_dialog()
            on_saved(bool(out))
            if is_pr:
                toast(f"New personal record: {w['name']}!")
            if rest:
                start_rest(rest)

        info = (f"Last time ({date.fromisoformat(last[0]):%d %b}): {db.format_sets(prev)}"
                if last else "No earlier log for this exercise.")
        tools = [mini_action("Add set", IC.ADD, more, ENERGY_TEXT, ENERGY_SOFT)]
        if last:
            tools.append(mini_action("Copy last", IC.COPY, copy_last, MUTED, PALE))
        actions = [ft.TextButton(content=tr("Cancel"), on_click=lambda e: page.pop_dialog()),
                   ft.TextButton(content=tr("Save"), on_click=lambda e: save(0))]
        if day == today:
            actions.append(ft.TextButton(content="Save + rest 90s", on_click=lambda e: save(90)))
        page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=SURFACE, title=T(w["name"], 20, FG, W.W_700, display=True),
            content=ft.Column([T(info, 12.5, MUTED), rows, ft.Row(tools, spacing=8)],
                              tight=True, spacing=10, width=dialog_width(), scroll=ft.ScrollMode.AUTO),
            actions=actions))

    def num(text):
        v = float((text or "").strip().replace(",", ".") or 0)
        if not 0 <= v <= 100000:
            raise ValueError
        return v

    def extra_dialog(d):
        kind = ft.KeyboardType.NUMBER
        name = field("What did you eat?")
        cal = field("Calories", keyboard_type=kind)
        pro = field("Protein g (optional)", keyboard_type=kind)

        def save(e):
            try:
                c, p = round(num(cal.value)), num(pro.value)
                if not name.value.strip() or not (cal.value or "").strip():
                    raise ValueError
            except ValueError:
                toast("Enter a name and calories")
                return
            db.add_extra(d.isoformat(), name.value, c, p)
            page.pop_dialog()
            render()

        page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=SURFACE, title=T(f"One-off food · {d:%d %b}", 20, FG, W.W_700),
            content=ft.Column([name, cal, pro], tight=True, spacing=10, width=dialog_width()),
            actions=[ft.TextButton(content=tr("Cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(content=tr("Add"), on_click=save)]))

    def extra_row(x):
        return ft.Row([T(f"{x['name']} (one-off)", 13.5, FG, expand=True),
                       T(f"{x['cal']} kcal · {x['protein']:g} g", 12, MUTED),
                       icon_button(IC.DELETE_OUTLINE, lambda e: (db.delete_extra(x["id"]), render()),
                                   MUTED, "Delete")])

    def bar_chart(points, color, unit):
        """points: [(date iso, value)]. Scale starts near the lowest value so changes show."""
        points = points[-20:]
        low, high = min(v for _, v in points), max(v for _, v in points)
        base = max(0, low - max((high - low) * 0.25, 1))
        bars = [ft.Container(expand=1, height=8 + 100 * (v - base) / max(high - base, 1),
                             bgcolor=color, border_radius=4, tooltip=f"{v:g} {unit} · {d}")
                for d, v in points]
        ends = [f"{date.fromisoformat(p[0]):%d %b}: {p[1]:g} {unit}" for p in (points[0], points[-1])]
        return ft.Column([T(f"Range {low:g}–{high:g} {unit}", 12, MUTED),
                          ft.Row(bars, spacing=3, height=110, vertical_alignment=CROSS_END),
                          ft.Row([T(t, 11, MUTED) for t in ends], alignment=SPACE)], spacing=6)

    def progress_panel():
        logged = [(w, h) for w in db.workouts() if (h := db.lift_history(w["id"]))]
        head = panel_head(IC.INSIGHTS, "Progress", "Best set per session, and your records.",
                          ENERGY_TEXT, ENERGY_SOFT)
        if not logged:
            return panel(head, T("Log sets to see charts and records.", 13, MUTED))
        w, hist = next((x for x in logged if x[0]["id"] == st["lift"]), logged[0])

        def choose(e):
            st["lift"] = int(e.control.value)
            render()

        pick_w = ft.Dropdown(value=str(w["id"]), on_select=choose, label="Exercise",
                             options=[ft.DropdownOption(key=str(x["id"]), text=f"Day {x['day']} · {x['name']}")
                                      for x, _ in logged])
        weighted = any(kg for _, s in hist for _, kg in s)
        points = [(d, max((kg or 0) if weighted else r for r, kg in s)) for d, s in hist]
        rec = db.records(w["id"])
        labels = (("kg", "Heaviest", "kg"), ("1rm", "Est. 1RM", "kg"), ("reps", "Most reps", "reps"))
        prs = [T(f"{name}: {rec[k][0]:g} {u}  ({date.fromisoformat(rec[k][1]):%d %b %Y})", 13, FG)
               for k, name, u in labels if k in rec]
        return panel(head, pick_w, bar_chart(points, ENERGY, "kg" if weighted else "reps"),
                     kicker("PERSONAL RECORDS", ENERGY_TEXT), *prs)

    def edit_day_dialog(d):
        iso = d.isoformat()
        eaten, done = db.day_log(iso)

        def saved_done():
            if d == today:
                st["draft"] = None
            render()

        def box(item, on):
            return ft.Checkbox(label=item["name"], value=item["id"] in on, data=item["id"], expand=True)

        foods, food_rows, qty = [], [], dict(eaten)
        for f in db.foods():
            cb = box(f, eaten)
            foods.append(cb)
            times = T(f"{qty.get(f['id'], 1)}×", 13, FG)

            def bump(e, fid=f["id"], times=times, cb=cb):
                qty[fid] = qty.get(fid, 1) % 10 + 1
                times.value, cb.value = f"{qty[fid]}×", True
                page.update()

            food_rows.append(ft.Row([cb, ft.TextButton(content=times, on_click=bump)]))
        works, work_rows, group = [], [], None
        for w in db.workouts():
            cb = box(w, done)
            works.append(cb)
            if w["day"] != group:
                group = w["day"]
                work_rows.append(kicker(f"Day {group}", ENERGY_TEXT))

            def logged(has, cb=cb):
                if has:
                    cb.value = True
                saved_done()
                page.update()

            work_rows.append(ft.Row([cb, icon_button(
                IC.FORMAT_LIST_NUMBERED, lambda e, w=w, f=logged: log_sets_dialog(w, d, f),
                ENERGY_TEXT, "Log sets")]))

        def save(e):
            db.set_day(iso, {c.data: qty.get(c.data, 1) for c in foods if c.value}, [c.data for c in works if c.value])
            page.pop_dialog()
            saved_done()

        page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=SURFACE, title=T(f"Edit {d:%d %b %Y}", 20, FG, W.W_700, display=True),
            content=ft.Column([kicker("FOODS", ACCENT_DEEP), *food_rows,
                               mini_action("Add one-off food", IC.ADD, lambda e: (page.pop_dialog(), extra_dialog(d))),
                               *work_rows], tight=True, spacing=4,
                              width=dialog_width(), scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton(content=tr("Close"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(content=tr("Save ticks"), on_click=save)]))

    def confirm(heading, text, on_yes, yes_label="Delete"):
        def yes(e):
            page.pop_dialog()
            on_yes()

        page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=SURFACE, shape=ft.RoundedRectangleBorder(radius=26),
            title=ft.Row([badge(IC.DELETE_OUTLINE, DANGER, DANGER_SOFT, 40),
                          T(heading, 22, FG, W.W_700, display=True)], spacing=10),
            content=ft.Container(width=dialog_width(420), content=T(text, 14, MUTED)),
            actions=[ft.TextButton(content=tr("Keep it"), on_click=lambda e: page.pop_dialog(),
                                   style=ft.ButtonStyle(color=FG)),
                     ft.TextButton(content=tr(yes_label), on_click=yes,
                                   style=ft.ButtonStyle(color=DANGER))]))

    def edit_workout_dialog(w):
        """Pop-up editor for one exercise: name, sets, reps, weight, notes and day."""
        name = field("Exercise name", ENERGY_TEXT, value=w["name"])
        sets = field("Sets", ENERGY_TEXT, value=str(w["sets"] or ""), expand=1,
                     keyboard_type=ft.KeyboardType.NUMBER)
        reps = field("Reps", ENERGY_TEXT, value=str(w["reps"] or ""), expand=1,
                     keyboard_type=ft.KeyboardType.NUMBER)
        weight = field("Weight", ENERGY_TEXT, value=w.get("weight") or "", expand=1)
        notes = field("Notes (optional)", ENERGY_TEXT, value=w.get("notes") or "")
        day_dd = ft.Dropdown(
            label="Day", value=str(w["day"]), filled=True, fill_color=BG, bgcolor=BG,
            border_radius=16, border_color=LINE, focused_border_color=ENERGY_TEXT,
            text_size=15, color=FG, label_style=ft.TextStyle(color=MUTED),
            text_style=ft.TextStyle(color=FG, size=15),
            options=[ft.DropdownOption(key=str(k), text=f"Day {k} · {t.split(' (')[0]}")
                     for k, t in db.PLAN_DAYS.items()])

        def save(e):
            n = name.value.strip()
            if not n:
                toast("Enter an exercise name")
                return
            for val in (sets.value, reps.value):
                if (val or "").strip() and not (val or "").strip().isdigit():
                    toast("Sets and reps must be numbers")
                    return
            db.update_workout(w["id"], n, sets.value, reps.value, weight.value, notes.value,
                              int(day_dd.value or w["day"]))
            page.pop_dialog()
            render()

        page.show_dialog(ft.AlertDialog(
            modal=True, bgcolor=SURFACE, shape=ft.RoundedRectangleBorder(radius=26),
            title=ft.Row([badge(IC.EDIT_OUTLINED, ENERGY_TEXT, ENERGY_SOFT, 40),
                          T("Edit exercise", 22, FG, W.W_700, display=True)], spacing=10),
            content=ft.Column([name, ft.Row([sets, reps, weight], spacing=8), notes, day_dd],
                              tight=True, spacing=10, width=dialog_width()),
            actions=[ft.TextButton(content=tr("Cancel"), on_click=lambda e: page.pop_dialog(),
                                   style=ft.ButtonStyle(color=FG)),
                     ft.TextButton(content=tr("Save"), on_click=save,
                                   style=ft.ButtonStyle(color=ACCENT_DEEP))]))

    # Ticks on the Today tab are a draft: nothing is written to the calendar until Save.
    def ensure_draft():
        if st["draft"] is None:
            f, w = db.day_log(today.isoformat())
            st["draft"] = {"f": dict(f), "w": set(w)}
        return st["draft"]

    # ---------- TODAY tab ----------
    def pick(d):
        st["sel"] = d
        render()
        show_day(d)

    def week_strip(total_foods):
        summary = db.range_summary(today - timedelta(days=6), today)
        cells = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            eaten, worked = summary.get(d.isoformat(), (0, 0))
            is_today = d == today
            selected = st["sel"] == d and not is_today
            if is_today:
                bg, border, day_c, wd_c = ACCENT, ACCENT, WHITE, WHITE
            elif selected:
                bg, border, day_c, wd_c = ACCENT_SOFT, ACCENT, ACCENT_DEEP, ACCENT_DEEP
            else:
                bg, border, day_c, wd_c = BG, LINE, FG, MUTED
            if total_foods and eaten >= total_foods:
                food_dot = SUN if is_today else ACCENT
            elif eaten:
                food_dot = WHITE if is_today else SUN
            else:
                food_dot = tint(WHITE, 0.28) if is_today else LINE
            work_dot = (WHITE if is_today else ENERGY) if worked else (
                tint(WHITE, 0.28) if is_today else LINE)
            cells.append(ft.Container(
                content=ft.Column([
                    T("MTWTFSS"[d.weekday()], 10.5, wd_c, W.W_700),
                    T(str(d.day), 20, day_c, W.W_700, display=True),
                    ft.Row([ft.Container(width=6, height=6, border_radius=3, bgcolor=food_dot),
                            ft.Container(width=6, height=6, border_radius=3, bgcolor=work_dot)],
                           spacing=4, alignment=CENTER, vertical_alignment=CROSS_CENTER)],
                    spacing=2, horizontal_alignment=CROSS_CENTER),
                expand=1, height=74, border_radius=18, bgcolor=bg,
                border=ft.Border.all(1.5 if (is_today or selected) else 1, border),
                shadow=[ft.BoxShadow(blur_radius=16, spread_radius=0, color=tint(ACCENT, 0.5),
                                     offset=ft.Offset(0, 6))] if is_today else None,
                alignment=ft.Alignment.CENTER, ink=True, ink_color=tint(WHITE, 0.14),
                animate=EASE, on_click=lambda e, d=d: pick(d)))
        legend = ft.Row([
            ft.Container(width=7, height=7, border_radius=4, bgcolor=ACCENT),
            T("food", 10.5, MUTED, W.W_600),
            ft.Container(width=7, height=7, border_radius=4, bgcolor=ENERGY),
            T("training", 10.5, MUTED, W.W_600)], spacing=5, vertical_alignment=CROSS_CENTER)
        head = ft.Row([kicker("LAST 7 DAYS"), legend], alignment=SPACE,
                      vertical_alignment=CROSS_CENTER)
        return panel(head, ft.Row(cells, spacing=6), spacing=10, radius=26,
                     padding=ft.Padding.symmetric(horizontal=16, vertical=14))

    def hero_today(streak):
        hour = datetime.now().hour
        greeting = "Good morning." if hour < 12 else ("Good afternoon." if hour < 18 else "Good evening.")
        narrow = (page.width or 390) < 560
        if streak:
            streak_box = ft.Container(
                content=ft.Row([ft.Icon(IC.LOCAL_FIRE_DEPARTMENT, size=16, color=SUN),
                                T(f"{streak}-day streak", 12, SUN, W.W_700)], spacing=5, tight=True,
                               vertical_alignment=CROSS_CENTER),
                padding=ft.Padding.symmetric(horizontal=12, vertical=6), border_radius=999,
                bgcolor=tint(SUN, 0.16), border=ft.Border.all(1, tint(SUN, 0.24)))
        else:
            streak_box = ft.Container(
                content=T("A fresh start today", 12, SUN, W.W_600),
                padding=ft.Padding.symmetric(horizontal=12, vertical=6), border_radius=999,
                bgcolor=tint(SUN, 0.14))
        copy = ft.Column([
            kicker(f"{today.strftime('%A')} · {today.strftime('%d %B %Y')}", SUN),
            T(greeting, 38 if ui["wide"] else (25 if narrow else 30), WHITE, W.W_700, display=True),
            T("Small wins add up. Let's make today count.", 13, ON_DARK, max_lines=2),
            streak_box,
        ], spacing=8, horizontal_alignment=CROSS_START, expand=True)
        return ft.Container(
            content=ft.Row([copy, sun_motif(72 if narrow else 112)], spacing=8,
                           vertical_alignment=CROSS_CENTER),
            padding=ft.Padding.symmetric(horizontal=20 if narrow else 28,
                                         vertical=20 if narrow else 26),
            border_radius=30 if ui["wide"] else 26,
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT,
                                       end=ft.Alignment.BOTTOM_RIGHT, colors=[INK, HERO_END]),
            shadow=soft_shadow(0.55, 16, 34))

    def today_tab():
        dr = ensure_draft()
        foods = db.foods()
        cur = {"works": db.workouts(st["plan_day"])}
        plan_cal = db.get_goal("cal_goal") or sum(f["cal"] for f in foods)
        pro_goal = db.get_goal("protein_goal")
        streak = db.streak()

        ring = ft.ProgressRing(value=0, width=118, height=118, stroke_width=12, color=ACCENT,
                               bgcolor=ACCENT_SOFT, stroke_cap=ft.StrokeCap.ROUND)
        pct = T("0%", 27, FG, W.W_700, display=True)
        kcal_big = T("0", 40 if ui["wide"] else 36, FG, W.W_700, display=True)
        kcal_sub = T("", 12.5, MUTED)
        protein = T("", 13, ACCENT_DEEP, W.W_700)
        meals = T("", 12.5, MUTED, W.W_600)

        def hint_pill(label, color):
            return ft.Container(
                content=ft.Row([ft.Container(width=6, height=6, border_radius=3, bgcolor=color),
                                T(label, 12, color, W.W_600)], spacing=6, alignment=CENTER,
                               vertical_alignment=CROSS_CENTER),
                opacity=0, animate_opacity=EASE, alignment=ft.Alignment.CENTER)

        f_hint = hint_pill("Unsaved changes", GOLD_TEXT)
        w_hint = hint_pill("Unsaved changes", ENERGY_TEXT)
        w_bar = ft.ProgressBar(value=0, color=ENERGY, bgcolor=ENERGY_SOFT, height=8, border_radius=4)
        w_count = T("", 12, ENERGY_TEXT, W.W_700)

        def refresh():
            eaten = [f for f in foods if f["id"] in dr["f"]]
            cal, grams = db.day_totals(today.isoformat(), dr["f"])
            protein.value = f"Protein {grams:g}" + (f" / {pro_goal} g" if pro_goal else " g")
            frac = cal / plan_cal if plan_cal else 0
            ring.value = min(frac, 1)
            pct.value = f"{round(frac * 100)}%"
            kcal_big.value = str(cal)
            kcal_sub.value = f"of {plan_cal} kcal goal"
            kcal_sub.visible = bool(db.get_goal("cal_goal"))
            meals.value = f"{len(eaten)} of {len(foods)} foods eaten"
            works = cur["works"]
            done = len(dr["w"] & {w["id"] for w in works})
            w_count.value = f"{done} of {len(works)} done"
            w_bar.value = done / len(works) if works else 0
            saved_f, saved_w = db.day_log(today.isoformat())
            f_hint.opacity = 1 if saved_f != dr["f"] else 0
            w_hint.opacity = 1 if saved_w != dr["w"] else 0

        def on_food(fid):
            def h(on):
                if on:
                    dr["f"][fid] = 1
                else:
                    dr["f"].pop(fid, None)
                refresh()
                page.update()
            return h

        def on_work(wid):
            def h(on):
                dr["w"].add(wid) if on else dr["w"].discard(wid)
                refresh()
                page.update()
            return h

        def save_foods(e):
            db.set_foods(today.isoformat(), dr["f"])
            refresh()
            page.update()
            toast("Foods saved to today")

        def save_workouts(e):
            db.set_workouts(today.isoformat(), sorted(dr["w"]))
            refresh()
            page.update()
            toast("Workout saved to today" if dr["w"] else "Rest day saved (no workout)")

        def tick_all(e):
            for f in foods:
                dr["f"].setdefault(f["id"], 1)
            render()

        def clear_foods(e):
            dr["f"].clear()
            render()

        def times(fid):
            def h(e):
                dr["f"][fid] = dr["f"].get(fid, 0) % 10 + 1
                render()
            return mini_action(f"{dr['f'].get(fid, 1)}×", IC.ADD, h)

        food_rows = [tick_row(f["name"], ACCENT, f["id"] in dr["f"], on_food(f["id"]),
                              trailing=[times(f["id"])], sub=f"{f['cal'] * dr['f'].get(f['id'], 1)} kcal · {f['protein'] * dr['f'].get(f['id'], 1):g} g protein",
                              check_fg=WHITE)
                     for f in foods] or [
            empty_state(IC.RESTAURANT_MENU, "No foods on your plan",
                        "Add your first food in the Foods tab.", ACCENT_DEEP, ACCENT_SOFT)]

        def work_list():
            k = st["plan_day"]
            def note(w):
                last = db.last_sets(w["id"], today.isoformat())
                now = db.get_sets(today.isoformat(), w["id"])
                return " | ".join(x for x in (
                    (w.get("notes") or "").strip(),
                    f"Today: {db.format_sets(now)}" if now else "",
                    f"Last: {db.format_sets(last[1])}" if last else "") if x)

            def logged(wid):
                def h(has):
                    if has:
                        dr["w"].add(wid)
                    render()
                return h

            rows = [tick_row(w["name"], ENERGY, w["id"] in dr["w"], on_work(w["id"]),
                             leading_chips=meta_chips(w), sub=note(w),
                             trailing=[icon_button(
                                 IC.FORMAT_LIST_NUMBERED,
                                 lambda e, w=w: log_sets_dialog(w, today, logged(w["id"])),
                                 ENERGY_TEXT, "Log sets")],
                             on_edit=lambda w=w: edit_workout_dialog(w), check_fg=WHITE)
                    for w in cur["works"]] or [
                T(f"Nothing planned for Day {k} yet. Add exercises in the Workouts tab.",
                  13, MUTED)]
            return ft.Container(content=ft.Column(rows, spacing=6), key=f"day{k}")

        holder = ft.AnimatedSwitcher(content=work_list(), duration=220,
                                     transition=ft.AnimatedSwitcherTransition.FADE)

        def select_day(k):
            st["plan_day"] = k
            t = today.isoformat()
            dr["w"] = {i for i in db.day_log(t)[1] if db.get_sets(t, i)}  # keep logged ones
            cur["works"] = db.workouts(k)
            render()

        pills_row = day_pills(st["plan_day"], select_day, ENERGY, WHITE)
        day_name = T(f"Day {st['plan_day']} · {db.PLAN_DAYS[st['plan_day']]}",
                     13, ENERGY_TEXT, W.W_600)

        food_head = ft.Row([
            ft.Column([kicker("TODAY'S FUEL", ACCENT_DEEP), meals], spacing=3, expand=True),
            chip(f"{len(foods)} foods", ACCENT_DEEP, ACCENT_SOFT, icon=IC.RESTAURANT_MENU),
        ], alignment=SPACE, vertical_alignment=CROSS_START, spacing=8)
        fuel_hero = ft.Row([
            ft.Stack([ring, ft.Container(content=pct, width=118, height=118,
                                         alignment=ft.Alignment.CENTER)], width=118, height=118),
            ft.Column([T("Calories", 11.5, MUTED, W.W_700), kcal_big, kcal_sub, protein,
                       T("Tick a food to update your day.", 12, MUTED, max_lines=2)],
                      spacing=1, expand=True),
        ], spacing=16, vertical_alignment=CROSS_CENTER)
        food_tools = ft.Row([
            T("Tick what you ate", 14, FG, W.W_700, expand=True),
            mini_action("All", IC.DONE_ALL, tick_all, ACCENT_DEEP, ACCENT_SOFT),
            mini_action("None", IC.CLEAR_ALL, clear_foods, MUTED, PALE),
        ], spacing=6, vertical_alignment=CROSS_CENTER)
        fuel = panel(
            food_head, fuel_hero, ft.Container(height=1, bgcolor=tint(ACCENT, 0.16)),
            food_tools, ft.Column(food_rows, spacing=6),
            *[extra_row(x) for x in db.extras(today.isoformat())],
            soft_button("Add one-off food", lambda e: extra_dialog(today), icon=IC.ADD),
            action_button("Save foods", IC.CHECK_CIRCLE, save_foods, ACCENT, ACCENT_END, WHITE),
            f_hint, spacing=12, border=tint(ACCENT, 0.55),
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT,
                                       end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[ACCENT_SOFT, SURFACE]))

        train_head = ft.Row([
            ft.Column([kicker("TRAINING", ENERGY_TEXT),
                       T("Move today", 26, FG, W.W_700, display=True)], spacing=2, expand=True),
            ft.Container(content=w_count, padding=ft.Padding.symmetric(horizontal=11, vertical=6),
                         border_radius=999, bgcolor=ENERGY_SOFT),
        ], alignment=SPACE, vertical_alignment=CROSS_START, spacing=8)
        train = panel(
            train_head, pills_row, day_name, w_bar, holder,
            ft.Row([T("Rest", 12.5, MUTED, expand=True),
                    *[mini_action(f"{s}s", IC.TIMER, lambda e, s=s: start_rest(s), ENERGY_TEXT, ENERGY_SOFT)
                      for s in (60, 90, 120)]], spacing=6),
            action_button("Save workout", IC.SAVE, save_workouts, ENERGY, ENERGY_END, WHITE),
            w_hint, spacing=12, border=tint(ENERGY, 0.55))

        iso = today.isoformat()
        glasses = db.water(iso)

        def drink(step):
            db.set_water(iso, glasses + step)
            render()

        water = panel(ft.Row([
            ft.Column([T("Water", 18, FG, W.W_700), T(f"{glasses} of 8 glasses", 12.5, MUTED),
                       ft.ProgressBar(value=min(glasses / 8, 1), color=ACCENT, bgcolor=ACCENT_SOFT)],
                      spacing=4, expand=True),
            icon_button(IC.REMOVE, lambda e: drink(-1), FG, "Remove glass", BG),
            icon_button(IC.ADD, lambda e: drink(1), FG, "Add glass", BG),
        ], vertical_alignment=CROSS_CENTER))

        refresh()
        return [hero_today(streak), week_strip(len(foods)), water, cols([fuel, train], [12, 10])]

    # ---------- HISTORY tab (calendar) ----------
    def shift_month(n):
        m = st["month"] + n
        y = st["year"]
        if m < 1:
            m, y = 12, y - 1
        elif m > 12:
            m, y = 1, y + 1
        st["month"], st["year"] = m, y
        render()

    def show_day(d):
        foods, works = db.foods(), db.workouts()
        eaten_ids, done_ids = db.day_log(d.isoformat())
        eaten = [f for f in foods if f["id"] in eaten_ids]
        done = [w for w in works if w["id"] in done_ids]
        kcal_total, grams = db.day_totals(d.isoformat(), eaten_ids)

        def line(color, left, right=""):
            return ft.Row([ft.Icon(IC.CHECK_CIRCLE, color=color, size=19),
                           T(left, 13.5, FG, W.W_500, expand=True),
                           T(right, 12.5, MUTED)], spacing=8, vertical_alignment=CROSS_CENTER)

        food_lines = [line(ACCENT, f"{f['name']} ×{eaten_ids[f['id']]}", f"{f['cal'] * eaten_ids[f['id']]} kcal")
                      for f in eaten]
        food_lines += [line(ACCENT, f"{x['name']} (one-off)", f"{x['cal']} kcal")
                       for x in db.extras(d.isoformat())]
        food_lines = food_lines or [
            T("No foods ticked", 13, MUTED)]
        work_lines = []
        for k in sorted({w["day"] for w in done}):
            work_lines.append(kicker(f"Day {k} · {db.PLAN_DAYS.get(k, '')}", MUTED))
            for w in (x for x in done if x["day"] == k):
                sets = db.get_sets(d.isoformat(), w["id"])
                work_lines.append(line(ENERGY, w["name"], "" if sets else db.describe(w)))
                if sets:
                    work_lines.append(T(db.format_sets(sets), 12.5, MUTED))
        if not work_lines:
            work_lines = [T("No workouts done", 13, MUTED)]
        body = ft.Column([
            T(d.strftime("%A, %d %B %Y"), 24, FG, W.W_700, display=True),
            kicker("FOODS EATEN", ACCENT_DEEP), *food_lines,
            ft.Container(content=ft.Row([T("Total", 13, ACCENT_DEEP, W.W_700),
                                         T(f"{kcal_total} kcal · {grams:g} g protein", 13, ACCENT_DEEP, W.W_700)],
                                        alignment=SPACE),
                         padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                         border_radius=14, bgcolor=ACCENT_SOFT),
            ft.Container(height=1, bgcolor=LINE),
            kicker("WORKOUTS DONE", ENERGY_TEXT), *work_lines,
            ft.Row([ft.TextButton(content=tr("Edit day"),
                                  on_click=lambda e: (page.pop_dialog(), edit_day_dialog(d))),
                    ft.TextButton(content=tr("Close"), on_click=lambda e: page.pop_dialog(),
                                  style=ft.ButtonStyle(color=FG))], alignment=ft.MainAxisAlignment.END),
        ], tight=True, spacing=8, scroll=ft.ScrollMode.AUTO)
        page.show_dialog(ft.BottomSheet(
            ft.Container(padding=ft.Padding.only(left=24, right=24, top=8, bottom=26),
                         bgcolor=SURFACE, content=body),
            bgcolor=SURFACE, show_drag_handle=True, barrier_color=tint(INK, 0.66),
            shape=ft.RoundedRectangleBorder(radius=28)))

    def day_cell(d, summary, total_foods):
        if d == 0:
            return ft.Container(expand=1, height=60)
        this = date(st["year"], st["month"], d)
        future = this > today
        eaten, worked = summary.get(d, (0, 0))
        if total_foods and eaten >= total_foods:
            bg, border, num_color = ACCENT_SOFT, ft.Border.all(1, "#3F63B8"), ACCENT_DEEP
        elif eaten:
            bg, border, num_color = SUN_SOFT, ft.Border.all(1, "#3A86A6"), GOLD_TEXT
        elif future:
            bg, border, num_color = None, None, tint(FG, 0.30)
        else:
            bg, border, num_color = BG, None, MUTED
        if this == today:
            border = ft.Border.all(1.5, ACCENT_DEEP)
        elif this == st["sel"]:
            border = ft.Border.all(1.5, FG)
        return ft.Container(
            content=ft.Column([
                T(str(d), 15.5 if ui["wide"] else 14.5, num_color,
                  W.W_700 if (this == today or this == st["sel"]) else W.W_500),
                ft.Container(width=16, height=4, border_radius=2,
                             bgcolor=ENERGY if worked else None),
            ], spacing=4, alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=CROSS_CENTER),
            expand=1, height=64 if ui["wide"] else 54, margin=2,
            border_radius=15 if ui["wide"] else 13, bgcolor=bg, border=border, animate=EASE,
            ink=not future, on_click=None if future else (lambda e, day=this: pick(day)))

    def history_tab():
        total = len(db.foods())
        summary = db.month_summary(st["year"], st["month"])
        full_days = sum(1 for e, _ in summary.values() if total and e >= total)
        work_days = sum(1 for _, w in summary.values() if w)
        month_title = date(st["year"], st["month"], 1).strftime("%B %Y")
        month_row = ft.Row([
            icon_button(IC.CHEVRON_LEFT, lambda e: shift_month(-1), FG, "Previous month", BG),
            T(month_title, 24 if ui["wide"] else 21, FG, W.W_700, display=True, expand=True,
              text_align=ft.TextAlign.CENTER),
            icon_button(IC.CHEVRON_RIGHT, lambda e: shift_month(1), FG, "Next month", BG),
        ], spacing=6, vertical_alignment=CROSS_CENTER)
        weekdays = ft.Row([T(w, 11, MUTED, W.W_700, expand=1, text_align=ft.TextAlign.CENTER)
                           for w in ["S", "M", "T", "W", "T", "F", "S"]], spacing=0)
        weeks = [ft.Row([day_cell(d, summary, total) for d in wk], spacing=0)
                 for wk in pycal.Calendar(firstweekday=6).monthdayscalendar(st["year"], st["month"])]
        cal_card = panel(month_row, weekdays, *weeks, spacing=6,
                         padding=ft.Padding.symmetric(horizontal=14 if not ui["wide"] else 20,
                                                      vertical=16 if not ui["wide"] else 20))
        size = 30 if ui["wide"] else 26
        stats = ft.Row([
            stat_card(work_days, "Workout days", ENERGY_TEXT, ENERGY_SOFT, IC.FITNESS_CENTER, size),
            stat_card(full_days, "Full food days", ACCENT_DEEP, ACCENT_SOFT, IC.RESTAURANT_MENU, size),
            stat_card(len(summary), "Days logged", GOLD_TEXT, SUN_SOFT, IC.EVENT_AVAILABLE, size),
        ], spacing=10)

        def key_row(color, text, bar=False):
            sw = ft.Container(width=16 if bar else 11, height=4 if bar else 11,
                              border_radius=2 if bar else 6, bgcolor=color)
            return ft.Row([sw, T(text, 12.5, MUTED, W.W_500, expand=True)], spacing=8,
                          vertical_alignment=CROSS_CENTER)

        streak_n = db.streak()
        side = panel(
            kicker("HOW TO READ IT", ACCENT_DEEP),
            key_row(ACCENT, "Every food on your plan ticked"),
            key_row(SUN, "Some foods ticked"),
            key_row(ENERGY, "Workout logged", bar=True),
            ft.Container(height=1, bgcolor=LINE),
            ft.Row([badge(IC.LOCAL_FIRE_DEPARTMENT, GOLD_TEXT, SUN_SOFT, 42),
                    ft.Column([T(f"{streak_n}-day streak" if streak_n else "No streak yet",
                                 17, FG, W.W_700, display=True),
                               T("A streak grows when every food is ticked." if streak_n
                                 else "Tick every food to start one.", 12, MUTED)],
                              spacing=1, expand=True)], spacing=10, vertical_alignment=CROSS_CENTER),
            T("Tap any past day to view or edit it.", 12.5, MUTED),
            spacing=12, border=tint(ACCENT, 0.5))
        s = db.week_summary(today)
        weekly = panel(T("Weekly summary", 20, FG, W.W_700),
                       *[T(x, 13.5, FG) for x in (
                           f"Workout days: {s['workouts']}", f"Full food days: {s['full']}",
                           f"Sets logged: {s['sets']}",
                           f"Average food: {s['kcal']} kcal, {s['protein']} g protein",
                           f"Average water: {s['water']} glasses")], spacing=6)
        return [page_head("LOOK BACK", "History", "Tap a day to see what you ate and did."),
                weekly, stats, cols([cal_card, side], [15, 8], spacing=16)]

    # ---------- FOODS tab ----------
    def foods_tab():
        editing = next((f for f in db.foods() if f["id"] == st["edit_food"]), None)
        name = field("Food name", ACCENT_DEEP, value=editing["name"] if editing else "")
        cal = field("Calories", ACCENT_DEEP, keyboard_type=ft.KeyboardType.NUMBER,
                    value=str(editing["cal"]) if editing else "")

        pro = field("Protein (g)", ACCENT_DEEP, keyboard_type=ft.KeyboardType.NUMBER,
                    value=f"{editing['protein']:g}" if editing else "")

        def save(e):
            try:
                p = num(pro.value)
            except ValueError:
                toast("Protein must be a number")
                return
            n, c = name.value.strip(), (cal.value or "").strip()
            if not n or not c.isdigit():
                toast("Enter a name and calories (number)")
                return
            if editing:
                db.update_food(editing["id"], n, int(c), p)
                st["edit_food"] = None
                toast("Food updated")
            else:
                db.add_food(n, int(c), p)
                toast("Food added to your plan")
            render()

        def cancel(e):
            st["edit_food"] = None
            render()

        def edit(fid):
            st["edit_food"] = fid
            render()

        def remove(f):
            confirm("Delete food?", f"Delete '{f['name']}' and its history?",
                    lambda: (db.delete_food(f["id"]), render()))

        foods = db.foods()
        top = max((f["cal"] for f in foods), default=1) or 1
        rows = []
        for f in foods:
            rows.append(ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Column([T(f["name"], 14.5, FG, W.W_600),
                                   T(f"{round(f['cal'] / top * 100)}% of your largest item",
                                     11.5, MUTED)], spacing=1, expand=True),
                        chip(f"{f['cal']} kcal", ACCENT_DEEP, ACCENT_SOFT),
                        icon_button(IC.EDIT_OUTLINED, lambda e, fid=f["id"]: edit(fid),
                                    ACCENT_DEEP, "Edit", BG),
                        icon_button(IC.DELETE_OUTLINE, lambda e, f=f: remove(f), MUTED,
                                    "Delete", BG),
                    ], spacing=4, vertical_alignment=CROSS_CENTER),
                    ft.ProgressBar(value=f["cal"] / top, color=ACCENT, bgcolor=ACCENT_SOFT,
                                   height=5, border_radius=3),
                ], spacing=8), padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                border_radius=18, bgcolor=BG, border=ft.Border.all(1, LINE)))
        if not rows:
            rows = [empty_state(IC.RESTAURANT_MENU, "Your plan is empty",
                                "Add your first food on the left — or above on a phone.",
                                ACCENT_DEEP, ACCENT_SOFT)]
        buttons = [action_button("Save changes" if editing else "Add food",
                                 IC.CHECK_CIRCLE if editing else IC.ADD, save, ACCENT, ACCENT_END, WHITE)]
        if editing:
            buttons.append(soft_button("Cancel", cancel, ACCENT_DEEP, ACCENT_SOFT))
        form_head = panel_head(IC.EDIT_OUTLINED if editing else IC.RESTAURANT_MENU,
                               "Edit food" if editing else "Add food",
                               "Name it, log the calories, and it appears in today's checklist.")
        form = panel(form_head, name, cal, pro, *buttons, spacing=12, border=tint(ACCENT, 0.5))
        list_head = ft.Row([
            T("Your foods", 23, FG, W.W_700, display=True, expand=True),
            chip(f"{len(foods)} items", ACCENT_DEEP, ACCENT_SOFT),
        ], spacing=8, vertical_alignment=CROSS_CENTER)
        list_card = panel(list_head, *rows, spacing=8, border=tint(ACCENT, 0.5))
        return [page_head("YOUR PLAN", "Foods",
                          f"{len(foods)} foods · {sum(f['cal'] for f in foods)} kcal daily plan"),
                cols([form, list_card], [9, 12])]

    # ---------- WORKOUTS tab ----------
    def workouts_tab():
        k = st["wk_day"]

        def pick_day(n):
            st["wk_day"] = n
            render()

        pills_row = day_pills(k, pick_day, ENERGY, WHITE)
        name = field("Workout name (e.g. Squats)", ENERGY_TEXT)
        sets = field("Sets", ENERGY_TEXT, expand=1, keyboard_type=ft.KeyboardType.NUMBER)
        reps = field("Reps", ENERGY_TEXT, expand=1, keyboard_type=ft.KeyboardType.NUMBER)
        weight = field("Weight", ENERGY_TEXT, expand=1)
        notes = field("Notes (optional)", ENERGY_TEXT)

        def add(e):
            n = name.value.strip()
            if not n:
                toast("Enter a workout name")
                return
            for val in (sets.value, reps.value):
                if (val or "").strip() and not (val or "").strip().isdigit():
                    toast("Sets and reps must be numbers")
                    return
            db.add_workout(n, sets.value, reps.value, weight.value, notes.value, k)
            render()
            toast(f"Added to Day {k}")

        def remove(w):
            confirm("Delete workout?", f"Delete '{w['name']}' and its history?",
                    lambda: (db.delete_workout(w["id"]), render()))

        day_works = db.workouts(k)
        rows = []
        for w in day_works:
            note = (w.get("notes") or "").strip()
            info = [T(w["name"], 15, FG, W.W_600)]
            if note:
                info.append(T(note, 12, MUTED, max_lines=2))
            bits = [ft.Row([
                ft.Column(info, spacing=1, expand=True),
                *[icon_button(icon, lambda e, i=w["id"], n=n: (db.move_workout(i, n), render()),
                              MUTED, tip, BG, 36)
                  for icon, n, tip in ((IC.ARROW_UPWARD, -1, "Move up"), (IC.ARROW_DOWNWARD, 1, "Move down"))],
                icon_button(IC.EDIT_OUTLINED, lambda e, w=w: edit_workout_dialog(w),
                            ENERGY_TEXT, "Edit", BG),
                icon_button(IC.DELETE_OUTLINE, lambda e, w=w: remove(w), MUTED, "Delete", BG),
            ], spacing=4, vertical_alignment=CROSS_CENTER)]
            chips = meta_chips(w)
            if chips:
                bits.append(ft.Row(chips, spacing=6, wrap=True, run_spacing=4,
                                   vertical_alignment=CROSS_CENTER))
            rows.append(ft.Container(
                content=ft.Column(bits, spacing=7),
                padding=ft.Padding.symmetric(horizontal=12, vertical=10), border_radius=18,
                bgcolor=BG, border=ft.Border.all(1, LINE)))
        if not rows:
            rows = [empty_state(IC.FITNESS_CENTER, "Rest day, or a blank slate?",
                                "Add your first exercise with the form to shape this day.",
                                ENERGY_TEXT, ENERGY_SOFT)]
        list_card = panel(
            panel_head(IC.FITNESS_CENTER, f"Day {k}", db.PLAN_DAYS[k], ENERGY_TEXT, ENERGY_SOFT,
                       trailing=chip(f"{len(day_works)} moves", ENERGY_TEXT, ENERGY_SOFT)),
            *rows, spacing=8, border=tint(ENERGY, 0.5))
        form = panel(
            panel_head(IC.ADD, f"Add to Day {k}",
                       "Name it, then add sets, reps or weight if you track them.",
                       ENERGY_TEXT, ENERGY_SOFT),
            name, ft.Row([sets, reps, weight], spacing=8), notes,
            action_button("Add workout", IC.ADD, add, ENERGY, ENERGY_END, WHITE),
            spacing=12, border=tint(ENERGY, 0.55))
        pill_shell = ft.Container(content=pills_row, padding=6, bgcolor=SURFACE,
                                  border=ft.Border.all(1, LINE), border_radius=22,
                                  shadow=soft_shadow(0.34, 6, 18))
        return [page_head("YOUR SPLIT", "Workouts", "Four days, built around you."),
                pill_shell, cols([list_card, form], [11, 10]), progress_panel()]

    # ---------- BODY tab (BMI + weight log) ----------
    def body_tab():
        h = db.get_height()
        lw = db.latest_weight()
        height = field("Height (cm)", ACCENT_DEEP, value=f"{h:g}" if h else "", expand=1,
                       keyboard_type=ft.KeyboardType.NUMBER)
        weight = field("Weight (kg)", ACCENT_DEEP, value=f"{lw['kg']:g}" if lw else "", expand=1,
                       keyboard_type=ft.KeyboardType.NUMBER)

        def save(e):
            try:
                hv = float((height.value or "").strip().replace(",", "."))
                wv = float((weight.value or "").strip().replace(",", "."))
            except ValueError:
                toast("Enter height and weight as numbers, e.g. 172 and 68.5")
                return
            try:
                db.set_height(hv)
                db.log_weight(today.isoformat(), wv)
            except ValueError as ex:
                toast(str(ex))
                return
            render()
            toast("Weigh-in saved")

        def cat_color(cat):
            return {"Underweight": UNDER_TEXT, "Normal": ACCENT_DEEP,
                    "Overweight": GOLD_TEXT}.get(cat, DANGER)

        value = db.bmi(lw["kg"], h) if (lw and h) else None
        if value is None:
            hero_items = [
                panel_head(IC.MONITOR_WEIGHT, "Your BMI",
                           "Add a height and weight and your range appears here."),
                T("No numbers yet — that's okay. Today's check-in takes ten seconds.", 13, MUTED),
            ]
        else:
            cat = db.bmi_category(value)
            col = cat_color(cat)
            lo, hi = db.healthy_range(h)
            frac = min(max((value - 15) / 25, 0.02), 0.98)
            bands = ft.Row([
                ft.Container(expand=35, height=9, bgcolor=UNDER, border_radius=5),
                ft.Container(expand=65, height=9, bgcolor=ACCENT, border_radius=5),
                ft.Container(expand=50, height=9, bgcolor=SUN, border_radius=5),
                ft.Container(expand=100, height=9, bgcolor=DANGER, border_radius=5),
            ], spacing=3)
            marker = ft.Row([
                ft.Container(expand=int(frac * 1000)),
                ft.Icon(IC.ARROW_DROP_UP, color=FG, size=22),
                ft.Container(expand=int((1 - frac) * 1000)),
            ], spacing=0)
            hero_items = [
                ft.Row([kicker("YOUR BMI", ACCENT_DEEP), chip(cat, col, tint(col, 0.12))],
                       alignment=SPACE, vertical_alignment=CROSS_CENTER),
                T(f"{value}", 62 if ui["wide"] else 52, FG, W.W_700, display=True),
                T(f"{lw['kg']:g} kg at {h:g} cm", 13, MUTED, W.W_500),
                bands, marker,
                T(f"Healthy range for your height: {lo:g}–{hi:g} kg", 12.5, MUTED),
            ]
        hero = panel(*hero_items, spacing=8, border=tint(ACCENT, 0.55),
                     gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT,
                                                end=ft.Alignment.BOTTOM_RIGHT,
                                                colors=[ACCENT_SOFT, SURFACE]))
        update = panel(
            panel_head(IC.MONITOR_WEIGHT, "Today's check-in",
                       "One weigh-in per day — saving again replaces today's number."),
            ft.Row([height, weight], spacing=8),
            action_button("Save weigh-in", IC.SAVE, save, ACCENT, ACCENT_END, WHITE),
            spacing=12)

        entries = db.weights(30)
        rows = []
        for i, w in enumerate(entries):
            prev = entries[i + 1]["kg"] if i + 1 < len(entries) else None
            delta_chip = None
            if prev is not None and round(w["kg"] - prev, 1) != 0:
                diff = round(w["kg"] - prev, 1)
                delta_chip = chip(f"{diff:+g} kg", GOLD_TEXT if diff > 0 else ACCENT_DEEP,
                                  SUN_SOFT if diff > 0 else ACCENT_SOFT)
            b = db.bmi(w["kg"], h) if h else None
            badges = ([delta_chip] if delta_chip else []) + (
                [chip(f"BMI {b}", MUTED, PALE)] if b else [])
            bits = [ft.Row([
                ft.Column([T(date.fromisoformat(w["day"]).strftime("%d %b %Y"), 13.5, FG, W.W_600),
                           T("Weigh-in", 11.5, MUTED)], spacing=1, expand=True),
                T(f"{w['kg']:g} kg", 21, FG, W.W_700, display=True),
                icon_button(IC.DELETE_OUTLINE,
                            lambda e, d=w["day"]: (db.delete_weight(d), render()),
                            MUTED, "Delete", BG),
            ], spacing=6, vertical_alignment=CROSS_CENTER)]
            if badges:
                bits.append(ft.Row(badges, spacing=6, wrap=True, run_spacing=4))
            rows.append(ft.Container(
                content=ft.Column(bits, spacing=6),
                padding=ft.Padding.symmetric(horizontal=12, vertical=10), border_radius=18,
                bgcolor=BG, border=ft.Border.all(1, LINE)))
        if not rows:
            rows = [empty_state(IC.INSIGHTS, "No weigh-ins yet",
                                "Save your first check-in and it will show up here.",
                                ACCENT_DEEP, ACCENT_SOFT)]
        trend = [(x["day"], x["kg"]) for x in reversed(entries)]
        chart = [panel(panel_head(IC.INSIGHTS, "Weight trend", "Your last 20 weigh-ins."),
                       bar_chart(trend, ACCENT, "kg"))] if len(trend) > 1 else []
        history = panel(
            panel_head(IC.INSIGHTS, "History",
                       "Your latest weigh-ins, with daily change when there is a previous entry.",
                       trailing=chip(f"{len(entries)} entries", MUTED, PALE) if entries else None),
            *rows, spacing=8)
        left = ft.Column([hero, update], spacing=16, horizontal_alignment=STRETCH)
        return [page_head("HOW YOU'RE DOING", "BMI", "BMI and weigh-in log, without the judgement."),
                *chart, cols([left, history], [11, 10])]

    # ---------- MORE tab ----------
    def more_tab():
        async def do_export(e):
            try:
                path = await ft.FilePicker().save_file(
                    file_name=db.backup_name(), allowed_extensions=["json"],
                    file_type=ft.FilePickerFileType.CUSTOM,
                    src_bytes=db.export_text().encode("utf-8"))
            except Exception as ex:
                toast(f"Export failed: {ex}")
                return
            if path or page.web:
                toast("Backup saved")

        def restore(data):
            try:
                db.import_text(data.decode("utf-8-sig"))
            except Exception as ex:
                toast(f"Import failed: {ex}")
                return
            st["draft"] = None
            render()
            toast("Backup imported")

        async def do_import(e):
            try:
                files = await ft.FilePicker().pick_files(
                    allowed_extensions=["json"], file_type=ft.FilePickerFileType.CUSTOM,
                    with_data=True)
            except Exception as ex:
                toast(f"Import failed: {ex}")
                return
            if files:
                confirm("Replace data?", "This replaces everything on this device.",
                        lambda: restore(files[0].bytes), "Import")

        def do_reset():
            db.reset_all()
            st["draft"] = None
            render()
            toast("All data deleted")

        cg = field("Calorie goal (kcal)", value=str(db.get_goal("cal_goal") or ""),
                   keyboard_type=ft.KeyboardType.NUMBER)
        pg = field("Protein goal (g)", value=str(db.get_goal("protein_goal") or ""),
                   keyboard_type=ft.KeyboardType.NUMBER)

        def save_goals(e):
            try:
                c, p = round(num(cg.value)), round(num(pg.value))
            except ValueError:
                toast("Goals must be numbers")
                return
            db.set_goal("cal_goal", c)
            db.set_goal("protein_goal", p)
            toast("Goals saved")

        goals = panel(panel_head(IC.FLAG, "Daily goals", "Leave the calorie goal blank to use your food list total."),
                      cg, pg, soft_button("Save goals", save_goals, icon=IC.SAVE))
        wt = field("Workout reminder (HH:MM)", value=db.peek("remind_workout"))
        mt = field("Meal reminder (HH:MM)", value=db.peek("remind_meal"))
        light = ft.Switch(label=tr("Light theme"), value=db.peek("theme") == "light")
        lang = ft.Dropdown(value=db.peek("lang", "en"), label="Language / ভাষা",
                           options=[ft.DropdownOption(key="en", text="English"),
                                    ft.DropdownOption(key="bn", text="বাংলা")])

        def save_settings(e):
            times = []
            try:
                for f in (wt, mt):
                    v = (f.value or "").strip()
                    times.append(datetime.strptime(v, "%H:%M").strftime("%H:%M") if v else "")
            except ValueError:
                toast("Use 24-hour time, e.g. 18:30. Leave blank to turn off.")
                return
            for k, v in zip(("remind_workout", "remind_meal", "theme", "lang"),
                            (*times, "light" if light.value else "dark", lang.value or "en")):
                db.set_setting(k, v)
            toast("Saved. Close and reopen the app to apply theme or language.")

        settings = panel(panel_head(IC.TUNE, "Reminders and display",
                                    "Reminders only appear while the app is open."),
                         wt, mt, light, lang, soft_button("Save settings", save_settings, icon=IC.SAVE))
        backup = panel(
            panel_head(IC.SHIELD, "Backup", "Your data is stored on this device only."),
            T("Export a backup before changing phones or reinstalling. Importing replaces what is currently on this device.",
              13, MUTED),
            action_button("Export backup", IC.DOWNLOAD, do_export, ACCENT, ACCENT_END, WHITE),
            soft_button("Import backup", do_import, ACCENT_DEEP, ACCENT_SOFT, icon=IC.UPLOAD_FILE),
            spacing=12, border=tint(ACCENT, 0.5))
        reset = panel(
            panel_head(IC.DELETE_FOREVER, "Reset", "A clean slate, if you really want one.",
                       DANGER, DANGER_SOFT),
            T("Delete every food, workout, daily log and weigh-in. This cannot be undone.",
              13, MUTED),
            soft_button("Delete all data",
                        lambda e: confirm("Delete everything?", "This cannot be undone.", do_reset),
                        DANGER, DANGER_SOFT, icon=IC.DELETE_FOREVER),
            spacing=12, border=tint(DANGER, 0.5))
        return [page_head("SETTINGS", "More", "Backups and privacy, kept simple."),
                settings, goals, cols([backup, reset], [12, 9])]

    # ---------- shell: desktop side rail, phone/tablet bottom navigation ----------
    tabs = [today_tab, history_tab, foods_tab, workouts_tab, body_tab, more_tab]
    TABS_META = [(IC.TODAY, "Today"), (IC.CALENDAR_MONTH, "History"), (IC.RESTAURANT, "Foods"),
                 (IC.FITNESS_CENTER, "Workouts"), (IC.MONITOR_WEIGHT, "BMI"), (IC.SETTINGS, "More")]

    def brand_mark(size=38):
        return ft.Container(
            width=size, height=size, border_radius=int(size * 0.32), alignment=ft.Alignment.CENTER,
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[ACCENT, ENERGY]),
            shadow=[ft.BoxShadow(blur_radius=18, spread_radius=0, color=tint(ACCENT, 0.55),
                                 offset=ft.Offset(0, 7))],
            content=ft.Icon(IC.BOLT, size=int(size * 0.55), color=WHITE))

    def mobile_topbar():
        return ft.Container(
            padding=ft.Padding.only(left=16, right=16, top=10, bottom=8),
            content=ft.Row([
                brand_mark(36),
                ft.Column([T("EGO", 22, FG, W.W_700, display=True),
                           T("Small wins, every day.", 10.5, MUTED)], spacing=0, expand=True),
                chip("Local only", MUTED, PALE, icon=IC.LOCK_OUTLINE),
            ], spacing=10, vertical_alignment=CROSS_CENTER))

    def rail_item(i, label, icon):
        active = i == st["tab"]
        ic = ft.Icon(icon, size=20, color=ACCENT_BRIGHT if active else RAIL_MUTED)
        tx = T(label, 13.5, WHITE if active else RAIL_MUTED, W.W_600, expand=True)
        dot = ft.Container(width=6, height=6, border_radius=3, bgcolor=SUN,
                           opacity=1 if active else 0, animate_opacity=EASE)
        box = ft.Container(
            content=ft.Row([ic, tx, dot], spacing=10, vertical_alignment=CROSS_CENTER),
            height=50, border_radius=16, padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            bgcolor=tint(ACCENT_BRIGHT, 0.14) if active else None, ink=True,
            ink_color=tint(WHITE, 0.08), animate=EASE, on_click=lambda e, i=i: set_tab(i))

        def hover(e, i=i, box=box):
            if i == st["tab"]:
                return
            box.bgcolor = tint(WHITE, 0.07) if e.data else None
            box.update()

        box.on_hover = hover
        ui["rail_items"][i] = (box, ic, tx, dot)
        return box

    def build_rail():
        ui["rail_items"] = {}
        nav = [rail_item(i, label, icon) for i, (icon, label) in enumerate(TABS_META)]
        brand = ft.Row([
            brand_mark(40),
            ft.Column([T("EGO", 23, WHITE, W.W_700, display=True),
                       T("Small wins, every day.", 10.5, RAIL_MUTED)], spacing=0, expand=True),
        ], spacing=10, vertical_alignment=CROSS_CENTER)
        return ft.Container(
            width=RAIL_W, bgcolor=RAIL_BG, padding=ft.Padding.only(left=18, right=18, top=24, bottom=20),
            border=ft.Border.only(right=ft.BorderSide(1, LINE)),
            content=ft.Column([brand, ft.Container(height=10), kicker("YOUR SPACE", RAIL_MUTED),
                               *nav], spacing=6, expand=True))

    def paint_rail():
        for i, (box, ic, tx, dot) in ui["rail_items"].items():
            on = i == st["tab"]
            box.bgcolor = tint(ACCENT_BRIGHT, 0.14) if on else None
            ic.color = ACCENT_BRIGHT if on else RAIL_MUTED
            tx.color = WHITE if on else RAIL_MUTED
            dot.opacity = 1 if on else 0

    def build_shell():
        ui["shell"] += 1
        ui["rail_items"] = {}
        holder = ft.AnimatedSwitcher(content=ft.Container(), duration=260, expand=True,
                                     transition=ft.AnimatedSwitcherTransition.FADE)
        ui["holder"] = holder
        if ui["wide"]:
            page.navigation_bar = None
            page.controls = [ft.SafeArea(expand=True, content=ft.Row([
                build_rail(), ft.Container(expand=True, bgcolor=BG, content=holder),
            ], spacing=0, vertical_alignment=STRETCH))]
        else:
            body = ft.Column([mobile_topbar(), holder], spacing=0, expand=True,
                             horizontal_alignment=STRETCH)
            page.controls = [ft.SafeArea(expand=True, content=ft.Container(
                expand=True, bgcolor=BG, content=body))]
            page.navigation_bar = ft.NavigationBar(
                selected_index=st["tab"], bgcolor=SURFACE, indicator_color=ACCENT_SOFT,
                indicator_shape=ft.RoundedRectangleBorder(radius=16), height=72, elevation=0,
                border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                destinations=[ft.NavigationBarDestination(icon=icon, label=tr(label))
                              for icon, label in TABS_META],
                on_change=lambda e: set_tab(e.control.selected_index))

    def render():
        content = tabs[st["tab"]]()
        if ui["wide"]:
            pad_x = 28
            col = ft.Column(content, spacing=18, scroll=ft.ScrollMode.AUTO, expand=True,
                            horizontal_alignment=STRETCH)
            body = ft.Container(
                expand=True, padding=ft.Padding.only(left=pad_x, right=pad_x, top=28, bottom=36),
                content=ft.Row([ft.Container(width=ui["content_w"], content=col)],
                               alignment=CENTER, vertical_alignment=STRETCH))
        else:
            pad_x = 16 if ui["phone"] else 24
            col = ft.Column(content, spacing=18, scroll=ft.ScrollMode.AUTO, expand=True,
                            horizontal_alignment=STRETCH)
            body = ft.Container(
                expand=True, padding=ft.Padding.only(left=pad_x, right=pad_x, top=6, bottom=pad_x + 10),
                content=col)
        ui["holder"].content = ft.Container(content=body, key=f"tab{st['tab']}-{ui['shell']}",
                                            expand=True)
        paint_rail()
        if not ui["wide"] and page.navigation_bar is not None:
            page.navigation_bar.selected_index = st["tab"]
        page.update()

    def set_tab(i):
        if i == st["tab"]:
            return
        st["tab"] = i
        render()

    def on_resize(e=None):
        w = getattr(e, "width", None) or page.width or 0
        if not w:
            return
        last = ui["last_w"] or 0
        wide, phone = w >= BREAK, w < 560
        mode_changed = wide != ui["wide"] or phone != ui["phone"]
        ui["last_w"] = w
        if not mode_changed and abs(w - last) < 8:
            return
        ui["wide"], ui["phone"] = wide, phone
        ui["content_w"] = content_width(w) if wide else 0
        if mode_changed:
            build_shell()
        render()

    async def reminders():
        shown = set()
        while True:
            now = datetime.now()
            eaten, done = db.day_log(now.date().isoformat())
            for key, logged, msg in (("remind_workout", done, "Time to work out."),
                                     ("remind_meal", eaten, "Time to eat and log your food.")):
                at = db.peek(key)
                if at and at <= now.strftime("%H:%M") and not logged and (key, now.date()) not in shown:
                    shown.add((key, now.date()))
                    page.show_dialog(ft.AlertDialog(title=T(msg, 18), actions=[
                        ft.TextButton(content=tr("OK"), on_click=lambda e: page.pop_dialog())]))
            await asyncio.sleep(30)

    page.on_resize = on_resize
    build_shell()
    render()
    page.run_task(reminders)


if __name__ == "__main__":
    ft.run(main)