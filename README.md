# EGO (Python + Flet)

Food checklist + calorie counter, calendar, and custom workouts. Data is stored locally in SQLite.

## Run on PC (fastest)
```
pip install "flet>=1.0.4"
python main.py
```

## Build a real app
Run these inside this folder.

**Android APK** (installs on your phone):
```
flet build apk
```
Output: `build/apk/`. Copy the .apk to your phone and install it (allow "install unknown apps").
First build downloads Flutter and Android tools automatically, so it is slow and large.

**Windows app (.exe):**
```
flet build windows
```
Needs Visual Studio 2022 with the "Desktop development with C++" workload installed.
Output: `build/windows/`.

If a build fails, copy the error message and send it to me.

## Files
- `main.py`: the UI (6 tabs: Today, History, Foods, Workouts, BMI, More) with a dark "midnight studio" look, a desktop side rail and a bottom nav bar on phone/tablet
- `theme.py`: colour tokens (near-black canvas, azure/blue, violet, electric cyan) and reusable animated controls
- `data.py`: database code (SQLite, no extra packages)
- `pyproject.toml`: app name and build settings

## v2: BMI
- BMI tab: enter height (cm) and weight (kg) to get BMI, category, healthy weight range and a weigh-in history.
- One weigh-in per day (saving again the same day overwrites it). Included in backups.

## Notes
- Calendar: tap a day to see what you ate and did (tick foods/workouts for today on the Today tab).
  Blue = every food eaten, cyan = some foods eaten, violet bar = workout logged.
- Today tab: ticks stay a draft until you press "Save foods" / "Save workout", so you can plan ahead.
- Backups: More tab -> Export backup saves a .json file next to the database.
  Import by typing that file's path.
- Phone and PC data are separate (no cloud sync, so it stays 100% free).
