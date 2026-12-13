#!/usr/bin/env python3
"""Build data/sky_calendar.yaml: what the evening sky looks like from Tucson
on every night of a year, for the stargazing calendar page.

    pip install ephem pyyaml
    python3 tools/sky_calendar.py 2027 > data/sky_calendar.yaml

Each night is judged over the three hours after astronomical dusk (when a
star party is actually running):
  dark      no Moon, a waxing crescent under 15% lit, or a waning Moon that stays
            below the horizon for the first two hours after full dark
  crescent  waxing crescent 15% to 35% lit: craters early, still dark enough
            for star clusters, nebulae and galaxies
  moon      waxing Moon 35% to 85% lit, or a waning Moon of 85% or less that rises
            within two hours of full dark: craters and planets, faint objects dimmed
  bright    waxing Moon 85% or more lit, or a waning Moon over 85% up within two
            hours of full dark
Bright nights with no Mars, Jupiter or Saturn up get skip: true and are shown
crossed out as not recommended, since there's nothing worth a star party in the sky.
It also marks the equinoxes and solstices, and the evenings when the Moon passes
close to a bright planet or the Pleiades (within a few degrees, with both up at the
start of astronomical twilight). It also lists when Venus is up after sunset (at least 8 degrees high at the
end of civil twilight). Mars, Jupiter and Saturn count as
evening planets when they are at least 30 degrees high at the start of
astronomical twilight (Sun 12 degrees down) or climb that high before 10 pm.
Times are Arizona time (MST, no daylight saving).
"""
import sys
import datetime as dt
import ephem
import yaml

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 2027
LAT, LON, ELEV = "32.22", "-110.97", 730  # Tucson
UTC_OFFSET = dt.timedelta(hours=-7)       # MST all year

# Fixed, well-known evening events for the year. Meteor peaks are the night
# of best viewing (the evening date in Arizona), from the IMO 2027 Meteor Shower
# Calendar; oppositions are when a planet is up all night.
EVENTS = {
    2026: {
        "12-13": "Geminid meteors",
        "12-21": "Ursid meteors",
    },
    2027: {
        "01-03": "Quadrantid meteors",
        "01-06": "Ceres at its brightest",
        "02-03": "Mercury at its best at dusk",
        "02-10": "Jupiter at its brightest",
        "02-19": "Mars at its brightest",
        "02-20": "Mars closest to Earth",
        "03-31": "Mars and Jupiter side by side",
        "04-22": "Lyrid meteors",
        "05-05": "Eta Aquariid meteors",
        "05-28": "Mercury at its best at dusk",
        "06-03": "Mars most gibbous",
        "07-29": "Pluto at its brightest",
        "07-30": "Southern Delta Aquariid meteors",
        "08-12": "Perseid meteors",
        "08-16": "Faint lunar eclipse after 10 pm",
        "09-20": "Moon covers Pleiades stars around 9:40 pm",
        "09-24": "Mercury at its best at dusk",
        "09-28": "Neptune at its brightest",
        "10-08": "Draconid meteors (best in the evening)",
        "10-17": "Saturn at its brightest",
        "10-21": "Orionid meteors",
        "11-05": "Southern Taurid meteors",
        "11-12": "Northern Taurid meteors",
        "11-17": "Leonid meteors",
        "11-30": "Uranus at its brightest",
        "12-14": "Geminid meteors",
        "12-22": "Ursid meteors",
    }
}


def local(d):
    return (ephem.Date(d).datetime() + UTC_OFFSET)


def hhmm(t):
    s = t.strftime("%-I:%M %p").lower().replace(" am", " am").replace(" pm", " pm")
    return s


def main():
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.elevation = LAT, LON, ELEV
    obs.pressure = 0
    moon, sun = ephem.Moon(), ephem.Sun()
    venus = ephem.Venus()
    outer = ((ephem.Mars(), "Mars"), (ephem.Jupiter(), "Jupiter"), (ephem.Saturn(), "Saturn"))

    nights = {}
    near = {}   # name -> [(date, separation in degrees)], evenings the Moon is close
    pleiades = ephem.star("Alcyone")
    day = dt.date(YEAR, 1, 1)
    while day.year == YEAR:
        noon_utc = dt.datetime(day.year, day.month, day.day, 12) - UTC_OFFSET
        obs.date = ephem.Date(noon_utc)
        obs.horizon = "-6"
        civil = obs.next_setting(sun, use_center=True)
        obs.date = ephem.Date(noon_utc)
        obs.horizon = "-12"
        astro_start = obs.next_setting(sun, use_center=True)
        obs.date = ephem.Date(noon_utc)
        obs.horizon = "-18"
        dusk = obs.next_setting(sun, use_center=True)
        ten_pm = ephem.Date(dt.datetime(day.year, day.month, day.day, 22) - UTC_OFFSET)
        obs.horizon = "0"
        obs.date = civil
        planets = []
        for body, name, low in ((venus, "Venus", 8),):
            body.compute(obs)
            if float(body.alt) * 57.2958 >= low:
                planets.append(name)

        evening = []
        for body, name in outer:
            t = astro_start
            while t <= ten_pm:
                obs.date = t
                body.compute(obs)
                if float(body.alt) * 57.2958 >= 30:
                    evening.append(name)
                    break
                t = ephem.Date(t + 10 * ephem.minute)

        # How close the Moon is to each bright planet (and the Pleiades) at the start of
        # astronomical twilight, when both are up.
        obs.date = astro_start
        moon.compute(obs)
        if float(moon.alt) > 0:
            targets = [(b, n) for b, n in outer if n in evening] + [(venus, "Venus")] * ("Venus" in planets) \
                + [(pleiades, "the Pleiades")]
            for body, name in targets:
                body.compute(obs)
                if float(body.alt) * 57.2958 < 10:
                    continue
                sep = float(ephem.separation(moon, body)) * 57.2958
                near.setdefault(name, []).append((day, sep))

        samples = []
        for k in range(13):  # every 15 minutes for 3 hours
            obs.date = ephem.Date(dusk + k * 15 * ephem.minute)
            moon.compute(obs)
            samples.append(float(moon.alt) > 0)
        obs.date = dusk
        moon.compute(obs)
        illum = round(moon.phase)
        waxing = ephem.next_full_moon(dusk) < ephem.next_new_moon(dusk)

        up_at_dusk = samples[0]
        if up_at_dusk:
            moon_note = "Moon up all evening" if all(samples) else "Moon sets " + hhmm(local(obs.next_setting(moon)))
        else:
            moon_note = "Moon rises " + hhmm(local(obs.next_rising(moon)))
        if not any(samples):
            cls, note = "dark", "No Moon in the evening"
        elif waxing:
            if illum >= 85:
                cls = "bright"   # too bright for faint objects, and the Moon itself is flat
            elif illum < 15:
                cls = "dark"
            elif illum < 35:
                cls = "crescent"
            else:
                cls = "moon"
            note = moon_note if cls != "dark" else "Thin crescent Moon, " + moon_note[0].lower() + moon_note[1:]
        elif not any(samples[:9]):
            # A waning Moon that stays down for the first two hours after full dark
            # leaves a whole star party dark, whatever its phase.
            cls, note = "dark", moon_note
        else:
            cls, note = ("bright" if illum > 85 else "moon"), moon_note
        nights[day.isoformat()] = {
            "sky": cls,
            "moon": illum,
            "waxing": bool(waxing),
            "note": note,
            "dusk": hhmm(local(dusk)),
        }
        if cls == "bright" and not evening:
            nights[day.isoformat()]["skip"] = True  # bright Moon and no Mars, Jupiter or Saturn
        if planets:
            nights[day.isoformat()]["planets"] = planets
        if evening:
            nights[day.isoformat()]["evening"] = evening
        day += dt.timedelta(days=1)

    # Moon phases on the local date they happen
    phases = {}
    for name, fn in (("New Moon", ephem.next_new_moon), ("First quarter", ephem.next_first_quarter_moon),
                     ("Full Moon", ephem.next_full_moon), ("Last quarter", ephem.next_last_quarter_moon)):
        d = ephem.Date(f"{YEAR - 1}/12/25")
        while True:
            d = fn(d)
            t = local(d)
            if t.year > YEAR:
                break
            if t.year == YEAR:
                phases.setdefault(t.date().isoformat(), []).append(name)
            d = ephem.Date(d + 1)

    # Equinoxes and solstices, on the local date they happen
    for fn, label in ((ephem.next_vernal_equinox, "First day of spring"),
                      (ephem.next_summer_solstice, "Shortest night of the year"),
                      (ephem.next_autumnal_equinox, "First day of fall"),
                      (ephem.next_winter_solstice, "Longest night of the year")):
        t = local(fn(ephem.Date(f"{YEAR}/1/1")))
        if t.year == YEAR:
            phases.setdefault(t.date().isoformat(), []).append(label)

    # The Moon near a planet or the Pleiades: the closest evening of each pass,
    # if it comes within 5 degrees (3 for the Pleiades)
    for name, pts in near.items():
        limit = 3 if name == "the Pleiades" else 5
        run = []
        for i, (d, sep) in enumerate(pts):
            run.append((d, sep))
            last = i == len(pts) - 1 or (pts[i + 1][0] - d).days > 1
            if last:
                d0, s0 = min(run, key=lambda x: x[1])
                if s0 <= limit:
                    label = "Moon passes the Pleiades" if name == "the Pleiades" else f"Moon near {name}"
                    phases.setdefault(d0.isoformat(), []).append(label)
                run = []

    events = {}
    for k, v in phases.items():
        events.setdefault(k, []).extend(v)
    for md, v in EVENTS.get(YEAR, {}).items():
        events.setdefault(f"{YEAR}-{md}", []).append(v)
    for k, v in events.items():
        nights[k]["events"] = v

    yaml.safe_dump({"year": YEAR, "place": "Tucson, Arizona", "nights": nights},
                   sys.stdout, sort_keys=True, allow_unicode=True, width=120)


if __name__ == "__main__":
    main()
