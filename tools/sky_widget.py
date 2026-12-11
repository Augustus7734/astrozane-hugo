"""Build data/sky_widget.json for the embeddable "tonight's sky" box (/widgets/sky/).

Runs tools/sky_calendar.py for each year needed and keeps a compact copy of the nights
from START to END, so the box works across New Year without waiting for a rebuild.

    python3 tools/sky_widget.py > data/sky_widget.json

Each night: [sky, moon % lit, note, events, planets up in the evening]
  sky is one of dark, moon, late (dark early, Moon later) or bright.
Re-run when the calendar data is regenerated, and push END forward each year.
"""
import json, subprocess, sys, pathlib, yaml

START, END = "2026-12-01", "2028-03-31"
here = pathlib.Path(__file__).parent
out = {}
for year in range(int(START[:4]), int(END[:4]) + 1):
    raw = subprocess.run([sys.executable, str(here / "sky_calendar.py"), str(year)],
                         check=True, capture_output=True, text=True).stdout
    for day, n in yaml.safe_load(raw)["nights"].items():
        if START <= day <= END:
            planets = list(n.get("evening", [])) + list(n.get("planets", []))
            out[day] = [n["sky"], n["moon"], n["note"], n.get("events", []), planets]
json.dump({"place": "Tucson, Arizona", "start": START, "end": END, "nights": out},
          sys.stdout, separators=(",", ":"))
