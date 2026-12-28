"""EGO data layer: plain sqlite3, no dependencies. Used by main.py."""
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import date, timedelta

PATH = None

# Default foods (name, kcal, protein g). Estimates; edit them in the Foods tab.
DEFAULT_FOODS = [
    ("Egg", 78, 6.5),
    ("Yogurt", 100, 5),
    ("Chola (50 gm)", 180, 10),
    ("Almond", 7, 0.25),
    ("Cashew Nut", 9, 0.25),
    ("Chicken", 280, 40),
    ("Honey nuts", 100, 3),
]
# The 4-day plan. Day numbers are fixed; each workout belongs to one day.
PLAN_DAYS = {
    1: "Push (Chest + Biceps + Shoulders)",
    2: "Pull (Back + Forearms + Triceps)",
    3: "Legs + Forearm",
    4: "Push (Shoulder + Back)",
}

PLAN_V1 = {
    1: [("Push-ups", "3 sets x 10"),
        ("Chest press", "3 x 10 (30kg)"),
        ("Butterfly", "3 sets x 10"),
        ("Barbell curl", "3 sets x 10 (10 kg)"),
        ("Dumbbell curl", "3 x 10"),
        ("Hammer Curl", "3 sets x 10"),
        ("Wide shoulder", "3 x 10")],
    2: [("Pull-ups", "3 sets x 10 (or assisted if needed)"),
        ("Reverse Weight curl", "3 x 10"),
        ("Wrist Curls", "3 sets x 15"),
        ("Reverse wrist curl (forearm)", "3 sets x 12"),
        ("Reverse weight wrist curl", "3 x 15"),
        ("Triceps", "3 sets x 10"),
        ("Literal rise", "3 x 10")],
    3: [("Squats", "40"),
        ("Sit ups", "40"),
        ("Legs", "4 sets x 10 each leg (15kg)"),
        ("Wrist Curl (forearm)", "3 sets x 15"),
        ("Reverse Wrist Curl (forearm)", "3 sets x 12"),
        ("Reverse weight wrist curl", "3 x 10"),
        ("Dumbbell spin", "70-70")],
    4: [("Shoulder Press", "3 sets x 10"),
        ("Lat pulldown", "3 sets x 10"),
        ("Biceps weight 10 kg", "3 sets x 10"),
        ("Sitted Wide shoulder", "3 x 10"),
        ("Reverse Weight curl", "3 x 10"),
        ("Dumbbell bench press", "3 x 10"),
        ("Assisted dips", "3 x 10")],
}


def _default_path():
    base = os.getenv("FLET_APP_STORAGE_DATA") or os.path.join(os.path.expanduser("~"), ".fittracker")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "fittracker.db")


def peek(key, default=""):
    """Read a setting before init() has run."""
    try:
        with closing(sqlite3.connect(PATH or _default_path())) as c:
            r = c.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()
        return r[0] if r else default
    except sqlite3.Error:
        return default


def set_setting(key, value):
    with closing(_conn()) as c, c:
        c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (key, str(value)))


def water(day):
    with closing(_conn()) as c:
        r = c.execute("SELECT glasses FROM water_log WHERE day=?", (day,)).fetchone()
    return r[0] if r else 0


def set_water(day, glasses):
    with closing(_conn()) as c, c:
        c.execute("INSERT OR REPLACE INTO water_log VALUES(?,?)", (day, max(0, glasses)))


def week_summary(today):
    days = [(today - timedelta(days=i)).isoformat() for i in range(7)]
    total = len(foods())
    logs = {d: day_log(d) for d in days}
    eaten = [day_totals(d, logs[d][0]) for d in days if logs[d][0] or extras(d)]
    drank = [n for n in map(water, days) if n]
    avg = lambda xs: round(sum(xs) / len(xs)) if xs else 0
    with closing(_conn()) as c:
        sets = c.execute("SELECT COUNT(*) FROM set_log JOIN workout_log USING(day, workout_id) "
                         "WHERE day BETWEEN ? AND ?", (days[-1], days[0])).fetchone()[0]
    return {"workouts": sum(bool(w) for _, w in logs.values()),
            "full": sum(bool(total) and len(f) >= total for f, _ in logs.values()),
            "sets": sets, "kcal": avg([k for k, _ in eaten]), "protein": avg([p for _, p in eaten]),
            "water": avg(drank)}


def move_workout(wid, step):
    """Move a workout up (-1) or down (+1) within its plan day."""
    day = next(w["day"] for w in workouts() if w["id"] == wid)
    ids = [w["id"] for w in workouts(day)]
    i = ids.index(wid)
    j = i + step
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
        with closing(_conn()) as c, c:
            c.executemany("UPDATE workouts SET pos=? WHERE id=?", [(n, x) for n, x in enumerate(ids, 1)])


def _conn():
    c = sqlite3.connect(PATH)
    c.execute("PRAGMA foreign_keys = ON")
    c.row_factory = sqlite3.Row
    return c


def init(path=None):
    """Create tables, migrate older databases, and load starter data once."""
    global PATH
    PATH = path or _default_path()
    with closing(_conn()) as c, c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS foods(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, cal INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS workouts(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
                sets INTEGER NOT NULL DEFAULT 0, reps INTEGER NOT NULL DEFAULT 0,
                notes TEXT DEFAULT '',
                day INTEGER NOT NULL DEFAULT 1, detail TEXT NOT NULL DEFAULT '',
                weight TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS food_log(
                day TEXT NOT NULL, food_id INTEGER NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
                PRIMARY KEY(day, food_id));
            CREATE TABLE IF NOT EXISTS workout_log(
                day TEXT NOT NULL, workout_id INTEGER NOT NULL REFERENCES workouts(id) ON DELETE CASCADE,
                PRIMARY KEY(day, workout_id));
            CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
            CREATE TABLE IF NOT EXISTS weight_log(day TEXT PRIMARY KEY, kg REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS set_log(
                day TEXT NOT NULL, workout_id INTEGER NOT NULL REFERENCES workouts(id) ON DELETE CASCADE,
                set_no INTEGER NOT NULL, reps INTEGER NOT NULL, kg REAL,
                PRIMARY KEY(day, workout_id, set_no));
            """
        )
        c.execute("CREATE TABLE IF NOT EXISTS extra_log(id INTEGER PRIMARY KEY AUTOINCREMENT, "
                  "day TEXT NOT NULL, name TEXT NOT NULL, cal INTEGER NOT NULL, protein REAL NOT NULL DEFAULT 0)")
        for table, col, spec in (("foods", "protein", "REAL NOT NULL DEFAULT 0"),
                                 ("food_log", "qty", "INTEGER NOT NULL DEFAULT 1")):
            if col not in {r[1] for r in c.execute(f"PRAGMA table_info({table})")}:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {spec}")
        c.execute("CREATE TABLE IF NOT EXISTS water_log(day TEXT PRIMARY KEY, glasses INTEGER NOT NULL)")
        if "pos" not in {r[1] for r in c.execute("PRAGMA table_info(workouts)")}:
            c.execute("ALTER TABLE workouts ADD COLUMN pos INTEGER")
        # migrate databases created by the first version (no day/detail columns)
        cols = {r[1] for r in c.execute("PRAGMA table_info(workouts)")}
        if "day" not in cols:
            c.execute("ALTER TABLE workouts ADD COLUMN day INTEGER NOT NULL DEFAULT 1")
        if "detail" not in cols:
            c.execute("ALTER TABLE workouts ADD COLUMN detail TEXT NOT NULL DEFAULT ''")
        if "weight" not in cols:
            c.execute("ALTER TABLE workouts ADD COLUMN weight TEXT NOT NULL DEFAULT ''")

        # Foods: the app's only default foods are DEFAULT_FOODS. Any database that has not
        # been through this step yet (new, old, or from an earlier version of this code)
        # has all its foods removed and replaced once.
        if not c.execute("SELECT 1 FROM meta WHERE k='foods_v3'").fetchone():
            c.execute("DELETE FROM foods")
            c.executemany("INSERT INTO foods(name, cal, protein) VALUES(?,?,?)", DEFAULT_FOODS)
            c.execute("INSERT OR REPLACE INTO meta VALUES('seeded','1')")
            c.execute("INSERT OR REPLACE INTO meta VALUES('foods_v3','1')")

        # "Egg (2)" and friends become single pieces; logged quantities double so history holds
        if not c.execute("SELECT 1 FROM meta WHERE k='units_v1'").fetchone():
            for old, cal, new, one in (("Egg (2)", 155, "Egg", 78), ("Almond (2)", 14, "Almond", 7),
                                       ("Cashew Nuts (2)", 18, "Cashew Nut", 9)):
                for r in c.execute("SELECT id FROM foods WHERE name=? AND cal=?", (old, cal)).fetchall():
                    c.execute("UPDATE foods SET name=?, cal=?, protein=protein/2 WHERE id=?", (new, one, r[0]))
                    c.execute("UPDATE food_log SET qty=qty*2 WHERE food_id=?", (r[0],))
            c.execute("INSERT INTO meta VALUES('units_v1','1')")

        # foods renamed or added by hand that still hold the values for two pieces
        if not c.execute("SELECT 1 FROM meta WHERE k='units_v2'").fetchone():
            for names, cal, new, one, protein in ((("Egg", "Egg (2)"), 155, "Egg", 78, 6.5),
                                                  (("Dates", "Dates (2)"), 40, "Dates", 20, 0.2)):
                for r in c.execute("SELECT id FROM foods WHERE name IN (?,?) AND cal=?",
                                   (*names, cal)).fetchall():
                    c.execute("UPDATE foods SET name=?, cal=?, protein=? WHERE id=?",
                              (new, one, protein, r[0]))
                    c.execute("UPDATE food_log SET qty=qty*2 WHERE food_id=?", (r[0],))
            c.execute("INSERT INTO meta VALUES('units_v2','1')")

        # fill in protein once for starter foods saved without it
        if not c.execute("SELECT 1 FROM meta WHERE k='protein_v1'").fetchone():
            c.executemany("UPDATE foods SET protein=? WHERE name=? AND protein=0",
                          [(p, n) for n, _, p in DEFAULT_FOODS])
            c.execute("INSERT INTO meta VALUES('protein_v1','1')")

        if not c.execute("SELECT 1 FROM meta WHERE k='plan_v1'").fetchone():
            # the old starter "Push-ups 3x15" becomes Day 1's Push-ups (keeps its history)
            old = c.execute("SELECT id FROM workouts WHERE name='Push-ups' AND sets=3 AND reps=15 "
                            "AND COALESCE(notes,'')='' AND detail='' LIMIT 1").fetchone()
            for day, items in PLAN_V1.items():
                for i, (name, detail) in enumerate(items):
                    if day == 1 and i == 0 and old:
                        c.execute("UPDATE workouts SET sets=0, reps=0, day=1, detail=? WHERE id=?",
                                  (detail, old["id"]))
                    else:
                        c.execute("INSERT INTO workouts(name, sets, reps, notes, day, detail) "
                                  "VALUES(?,0,0,'',?,?)", (name, day, detail))
            c.execute("INSERT INTO meta VALUES('plan_v1','1')")

        if not c.execute("SELECT 1 FROM meta WHERE k='plan_split'").fetchone():
            for r in c.execute("SELECT id, detail, notes FROM workouts WHERE detail<>'' "
                               "AND sets=0 AND reps=0 AND weight=''").fetchall():
                sets, reps, weight, note = _split_detail(r["detail"])
                note = " · ".join(x for x in ((r["notes"] or "").strip(), note) if x)
                c.execute("UPDATE workouts SET sets=?, reps=?, weight=?, notes=?, detail='' WHERE id=?",
                          (sets, reps, weight, note, r["id"]))
            c.execute("INSERT INTO meta VALUES('plan_split','1')")


def _num(v):
    v = str(v if v is not None else "").strip()
    return int(v) if v.isdigit() else 0


def _split_detail(detail):
    """'3 sets x 10 (30kg)' -> (3, 10, '30', ''). Anything unrecognised goes to notes."""
    d = (detail or "").strip()
    m = re.match(r"^(\d+)\s*(?:sets?)?\s*x\s*(\d+)\s*(.*)$", d, re.I)
    if m:
        sets, reps, rest = int(m.group(1)), int(m.group(2)), m.group(3)
        weight = ""
        w = re.search(r"(\d+(?:\.\d+)?)\s*kg", rest, re.I)
        if w:
            weight = w.group(1)
            rest = rest[:w.start()] + rest[w.end():]
        note = re.sub(r"[()]", " ", rest)
        return sets, reps, weight, " ".join(note.split())
    if d.isdigit():
        return 0, int(d), "", ""
    return 0, 0, "", d


def describe(w):
    """Short text shown next to a workout (sets x reps, weight, notes)."""
    sets, reps = w.get("sets") or 0, w.get("reps") or 0
    weight = (w.get("weight") or "").strip()
    parts = []
    if sets and reps:
        parts.append(f"{sets} x {reps}")
    elif sets:
        parts.append(f"{sets} sets")
    elif reps:
        parts.append(f"{reps} reps")
    if weight:
        parts.append(weight if not weight[-1].isdigit() else weight + " kg")
    text = " · ".join(parts)
    if (w.get("notes") or "").strip():
        text = (text + " · " if text else "") + w["notes"].strip()
    return text or (w.get("detail") or "")


# ---------- foods ----------
def foods():
    with closing(_conn()) as c:
        return [dict(r) for r in c.execute("SELECT * FROM foods ORDER BY id")]


def add_food(name, cal, protein=0):
    with closing(_conn()) as c, c:
        c.execute("INSERT INTO foods(name, cal, protein) VALUES(?,?,?)", (name.strip(), int(cal), float(protein)))


def update_food(fid, name, cal, protein=0):
    with closing(_conn()) as c, c:
        c.execute("UPDATE foods SET name=?, cal=?, protein=? WHERE id=?", (name.strip(), int(cal), float(protein), fid))


def delete_food(fid):
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM foods WHERE id=?", (fid,))


# ---------- workouts ----------
def workouts(day=None):
    """All workouts ordered by plan day, or only one day's."""
    with closing(_conn()) as c:
        if day is None:
            rows = c.execute("SELECT * FROM workouts ORDER BY day, COALESCE(pos, id), id")
        else:
            rows = c.execute("SELECT * FROM workouts WHERE day=? ORDER BY COALESCE(pos, id), id", (int(day),))
        return [dict(r) for r in rows]


def add_workout(name, sets, reps, weight, notes, day):
    if int(day) not in PLAN_DAYS:
        raise ValueError("day must be 1-4")
    with closing(_conn()) as c, c:
        c.execute("INSERT INTO workouts(name, sets, reps, weight, notes, day, detail) "
                  "VALUES(?,?,?,?,?,?,'')",
                  (name.strip(), _num(sets), _num(reps), str(weight or "").strip(),
                   str(notes or "").strip(), int(day)))


def update_workout(wid, name, sets, reps, weight, notes, day):
    if int(day) not in PLAN_DAYS:
        raise ValueError("day must be 1-4")
    with closing(_conn()) as c, c:
        c.execute("UPDATE workouts SET name=?, sets=?, reps=?, weight=?, notes=?, day=?, detail='' "
                  "WHERE id=?",
                  (name.strip(), _num(sets), _num(reps), str(weight or "").strip(),
                   str(notes or "").strip(), int(day), wid))


def delete_workout(wid):
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM workouts WHERE id=?", (wid,))


# ---------- daily log ----------
def day_log(day):
    """Return ({food id: qty}, set of done workout ids) for an ISO date string."""
    with closing(_conn()) as c:
        f = {r[0]: r[1] for r in c.execute("SELECT food_id, qty FROM food_log WHERE day=?", (day,))}
        w = {r[0] for r in c.execute("SELECT workout_id FROM workout_log WHERE day=?", (day,))}
    return f, w


def set_day(day, food_ids, workout_ids):
    """Replace everything logged for a day with exactly these foods/workouts (used by Save)."""
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM food_log WHERE day=?", (day,))
        c.execute("DELETE FROM workout_log WHERE day=?", (day,))
        c.executemany("INSERT INTO food_log(day, food_id, qty) VALUES(?,?,?)", [(day, i, q) for i, q in food_ids.items()])
        c.executemany("INSERT INTO workout_log(day, workout_id) VALUES(?,?)", [(day, i) for i in workout_ids])


def set_foods(day, food_ids):
    """Replace only the foods logged for a day (workouts for that day are left alone)."""
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM food_log WHERE day=?", (day,))
        c.executemany("INSERT INTO food_log(day, food_id, qty) VALUES(?,?,?)", [(day, i, q) for i, q in food_ids.items()])


def set_workouts(day, workout_ids):
    """Replace only the workouts logged for a day (foods for that day are left alone).
    An empty list = rest day, no workout recorded."""
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM workout_log WHERE day=?", (day,))
        c.executemany("INSERT INTO workout_log(day, workout_id) VALUES(?,?)",
                      [(day, i) for i in workout_ids])


def get_sets(day, wid):
    """[(reps, kg or None)] logged for one workout on one day."""
    with closing(_conn()) as c:
        return [(r["reps"], r["kg"]) for r in c.execute(
            "SELECT reps, kg FROM set_log WHERE day=? AND workout_id=? ORDER BY set_no", (day, wid))]


def save_sets(day, wid, sets):
    """Replace the sets for one workout/day; any set also marks the workout done."""
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM set_log WHERE day=? AND workout_id=?", (day, wid))
        c.executemany("INSERT INTO set_log VALUES(?,?,?,?,?)",
                      [(day, wid, i, r, kg) for i, (r, kg) in enumerate(sets, 1)])
        if sets:
            c.execute("INSERT OR IGNORE INTO workout_log(day, workout_id) VALUES(?,?)", (day, wid))


def last_sets(wid, before):
    """(day, sets) from the latest ticked session before `before`, or None."""
    with closing(_conn()) as c:
        r = c.execute("SELECT MAX(s.day) d FROM set_log s JOIN workout_log l USING(day, workout_id) "
                      "WHERE s.workout_id=? AND s.day<?", (wid, before)).fetchone()
    return (r["d"], get_sets(r["d"], wid)) if r["d"] else None


def format_sets(sets):
    return ", ".join(f"{r} × {kg:g} kg" if kg is not None else f"{r} reps" for r, kg in sets)


def extras(day):
    with closing(_conn()) as c:
        return [dict(r) for r in c.execute("SELECT * FROM extra_log WHERE day=? ORDER BY id", (day,))]


def add_extra(day, name, cal, protein=0):
    with closing(_conn()) as c, c:
        c.execute("INSERT INTO extra_log(day, name, cal, protein) VALUES(?,?,?,?)",
                  (day, name.strip(), int(cal), float(protein)))


def delete_extra(eid):
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM extra_log WHERE id=?", (eid,))


def day_totals(day, eaten):
    """(kcal, protein g) for ticked foods {id: qty} plus that day's one-off entries."""
    items = [(f, eaten[f["id"]]) for f in foods() if f["id"] in eaten] + [(x, 1) for x in extras(day)]
    return sum(f["cal"] * q for f, q in items), round(sum(f["protein"] * q for f, q in items), 1)


def get_goal(key):
    """key is 'cal_goal' or 'protein_goal'; None if not set."""
    with closing(_conn()) as c:
        r = c.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()
    return int(r["v"]) if r else None


def set_goal(key, value):
    with closing(_conn()) as c, c:
        if value:
            c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (key, str(int(value))))
        else:
            c.execute("DELETE FROM meta WHERE k=?", (key,))


def lift_history(wid, exclude=None):
    """[(day, sets)] oldest first, ticked sessions only."""
    with closing(_conn()) as c:
        days = [r[0] for r in c.execute(
            "SELECT DISTINCT day FROM set_log JOIN workout_log USING(day, workout_id) "
            "WHERE workout_id=? ORDER BY day", (wid,))]
    return [(d, get_sets(d, wid)) for d in days if d != exclude]


def records(wid, exclude=None):
    """Best kg, reps and estimated 1-rep max (Epley); missing keys mean no data."""
    out = {}
    for day, sets in lift_history(wid, exclude):
        for r, kg in sets:
            found = {"reps": r}
            if kg:
                found["kg"] = kg
                found["1rm"] = round(kg if r == 1 else kg * (1 + r / 30), 1)
            for k, v in found.items():
                if k not in out or v > out[k][0]:
                    out[k] = (v, day)
    return out


def suggest_day(today=None):
    """Which plan day to show: today's saved day, else the day after the last one you trained, else Day 1."""
    today = (today or date.today()).isoformat()
    with closing(_conn()) as c:
        r = c.execute("SELECT w.day FROM workout_log l JOIN workouts w ON w.id=l.workout_id "
                      "WHERE l.day=? GROUP BY w.day ORDER BY COUNT(*) DESC LIMIT 1", (today,)).fetchone()
        if r:
            return r["day"]
        r = c.execute("SELECT l.day d FROM workout_log l WHERE l.day<? ORDER BY l.day DESC LIMIT 1",
                      (today,)).fetchone()
        if r:
            r2 = c.execute("SELECT w.day FROM workout_log l JOIN workouts w ON w.id=l.workout_id "
                           "WHERE l.day=? GROUP BY w.day ORDER BY COUNT(*) DESC LIMIT 1", (r["d"],)).fetchone()
            if r2:
                return r2["day"] % len(PLAN_DAYS) + 1
    return 1


def month_summary(year, month):
    """{day_number: (foods_eaten, workouts_done)} for days that have any activity."""
    prefix = f"{year:04d}-{month:02d}-"
    out = {}
    with closing(_conn()) as c:
        for r in c.execute("SELECT day, COUNT(*) n FROM food_log WHERE day LIKE ? GROUP BY day", (prefix + "%",)):
            out[int(r["day"][8:])] = [r["n"], 0]
        for r in c.execute("SELECT day, COUNT(*) n FROM workout_log WHERE day LIKE ? GROUP BY day", (prefix + "%",)):
            out.setdefault(int(r["day"][8:]), [0, 0])[1] = r["n"]
        for r in c.execute("SELECT DISTINCT day FROM extra_log WHERE day LIKE ?", (prefix + "%",)):
            out.setdefault(int(r["day"][8:]), [0, 0])
    return {k: tuple(v) for k, v in out.items()}


def range_summary(start, end):
    """{iso_date: (foods_eaten, workouts_done)} for start..end (date objects, inclusive)."""
    a, b = start.isoformat(), end.isoformat()
    out = {}
    with closing(_conn()) as c:
        for r in c.execute("SELECT day, COUNT(*) n FROM food_log WHERE day BETWEEN ? AND ? GROUP BY day", (a, b)):
            out[r["day"]] = [r["n"], 0]
        for r in c.execute("SELECT day, COUNT(*) n FROM workout_log WHERE day BETWEEN ? AND ? GROUP BY day", (a, b)):
            out.setdefault(r["day"], [0, 0])[1] = r["n"]
    return {k: tuple(v) for k, v in out.items()}


def streak(today=None):
    """Consecutive days (ending today, or yesterday if today isn't done yet) with every food eaten."""
    today = today or date.today()
    with closing(_conn()) as c:
        total = c.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
        if total == 0:
            return 0
        full = {r[0] for r in c.execute(
            "SELECT day FROM food_log GROUP BY day HAVING COUNT(*) = ?", (total,))}
    d = today if today.isoformat() in full else today - timedelta(days=1)
    n = 0
    while d.isoformat() in full:
        n += 1
        d -= timedelta(days=1)
    return n


# ---------- body / BMI ----------
BMI_BANDS = [(18.5, "Underweight"), (25, "Normal"), (30, "Overweight"), (float("inf"), "Obese")]


def bmi(kg, height_cm):
    """BMI = kg / m^2, rounded to 1 decimal. None if inputs are missing/invalid."""
    try:
        kg, h = float(kg), float(height_cm) / 100
    except (TypeError, ValueError):
        return None
    if kg <= 0 or h <= 0:
        return None
    return round(kg / (h * h), 1)


def bmi_category(value):
    if value is None:
        return ""
    for limit, name in BMI_BANDS:
        if value < limit:
            return name
    return ""


def healthy_range(height_cm):
    """(min_kg, max_kg) for BMI 18.5-24.9 at this height, or None."""
    try:
        h = float(height_cm) / 100
    except (TypeError, ValueError):
        return None
    if h <= 0:
        return None
    return round(18.5 * h * h, 1), round(24.9 * h * h, 1)


def get_height():
    with closing(_conn()) as c:
        r = c.execute("SELECT v FROM meta WHERE k='height_cm'").fetchone()
    try:
        return float(r["v"]) if r else None
    except ValueError:
        return None


def set_height(cm):
    cm = float(cm)
    if not 50 <= cm <= 250:
        raise ValueError("height must be 50-250 cm")
    with closing(_conn()) as c, c:
        c.execute("INSERT OR REPLACE INTO meta VALUES('height_cm', ?)", (str(cm),))


def log_weight(day, kg):
    kg = float(kg)
    if not 20 <= kg <= 400:
        raise ValueError("weight must be 20-400 kg")
    with closing(_conn()) as c, c:
        c.execute("INSERT OR REPLACE INTO weight_log(day, kg) VALUES(?,?)", (day, round(kg, 1)))


def delete_weight(day):
    with closing(_conn()) as c, c:
        c.execute("DELETE FROM weight_log WHERE day=?", (day,))


def weights(limit=None):
    """Weight entries, newest first: [{'day', 'kg'}]."""
    q = "SELECT day, kg FROM weight_log ORDER BY day DESC"
    if limit:
        q += f" LIMIT {int(limit)}"
    with closing(_conn()) as c:
        return [dict(r) for r in c.execute(q)]


def latest_weight():
    w = weights(1)
    return w[0] if w else None


# ---------- backup ----------
def export_text():
    with closing(_conn()) as c:
        payload = {
            "foods": [dict(r) for r in c.execute("SELECT * FROM foods")],
            "workouts": [dict(r) for r in c.execute("SELECT * FROM workouts")],
            "food_log": [dict(r) for r in c.execute("SELECT * FROM food_log")],
            "workout_log": [dict(r) for r in c.execute("SELECT * FROM workout_log")],
            "weight_log": [dict(r) for r in c.execute("SELECT * FROM weight_log")],
            "set_log": [dict(r) for r in c.execute("SELECT * FROM set_log")],
            "height_cm": get_height(),
            "water_log": [dict(r) for r in c.execute("SELECT * FROM water_log")],
            "extra_log": [dict(r) for r in c.execute("SELECT * FROM extra_log")],
            "cal_goal": get_goal("cal_goal"), "protein_goal": get_goal("protein_goal"),
        }
    return json.dumps(payload, indent=2)


def import_text(text):
    p = json.loads(text)
    for k in ("foods", "workouts", "food_log", "workout_log"):
        if not isinstance(p.get(k), list):
            raise ValueError("Not a FitTracker backup file")
    works = []
    for w in p["workouts"]:
        sets, reps = _num(w.get("sets", 0)), _num(w.get("reps", 0))
        weight, notes = str(w.get("weight", "") or ""), w.get("notes", "") or ""
        detail = w.get("detail", "") or ""
        if detail and not (sets or reps or weight):
            sets, reps, weight, note = _split_detail(detail)
            notes = " · ".join(x for x in (notes.strip(), note) if x)
            detail = ""
        works.append({"id": w["id"], "name": w["name"], "sets": sets, "reps": reps, "weight": weight,
                      "notes": notes, "day": w.get("day", 1), "detail": detail, "pos": w.get("pos")})
    with closing(_conn()) as c, c:
        for t in ("water_log", "extra_log", "set_log", "food_log", "workout_log", "foods", "workouts", "weight_log"):
            c.execute(f"DELETE FROM {t}")
        c.executemany("INSERT OR REPLACE INTO weight_log(day,kg) VALUES(:day,:kg)",
                      p.get("weight_log") or [])
        if p.get("height_cm"):
            c.execute("INSERT OR REPLACE INTO meta VALUES('height_cm', ?)", (str(p["height_cm"]),))
        else:
            c.execute("DELETE FROM meta WHERE k='height_cm'")
        c.executemany("INSERT INTO foods(id,name,cal,protein) VALUES(:id,:name,:cal,:protein)",
                      [{"protein": 0, **f} for f in p["foods"]])
        c.executemany("INSERT INTO workouts(id,name,sets,reps,weight,notes,day,detail,pos) "
                      "VALUES(:id,:name,:sets,:reps,:weight,:notes,:day,:detail,:pos)", works)
        c.executemany("INSERT INTO water_log VALUES(:day,:glasses)", p.get("water_log") or [])
        c.executemany("INSERT INTO food_log(day,food_id,qty) VALUES(:day,:food_id,:qty)",
                      [{"qty": 1, **r} for r in p["food_log"]])
        c.executemany("INSERT INTO extra_log VALUES(:id,:day,:name,:cal,:protein)", p.get("extra_log") or [])
        for k in ("cal_goal", "protein_goal"):
            c.execute("DELETE FROM meta WHERE k=?", (k,))
            if p.get(k):
                c.execute("INSERT INTO meta VALUES(?,?)", (k, str(p[k])))
        c.executemany("INSERT INTO workout_log(day,workout_id) VALUES(:day,:workout_id)", p["workout_log"])
        c.executemany("INSERT INTO set_log VALUES(:day,:workout_id,:set_no,:reps,:kg)",
                      p.get("set_log") or [])


def reset_all():
    with closing(_conn()) as c, c:
        for t in ("water_log", "extra_log", "set_log", "food_log", "workout_log", "foods", "workouts", "weight_log"):
            c.execute(f"DELETE FROM {t}")
        c.execute("DELETE FROM meta WHERE k IN ('height_cm','cal_goal','protein_goal')")


def backup_name():
    return f"fittracker-backup-{date.today().isoformat()}.json"