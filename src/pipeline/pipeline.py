"""Create clean_data/clean_laps.csv from the Kaggle CSVs in data/ plus FastF1.

One row per driver, race and lap (2011-2024). Every lap is kept and flagged;
filter on is_clean_lap for normal green-flag racing laps.
From 2018 on, FastF1 adds tyre compound, tyre life, track status and weather.
FastF1 needs an F1TV login, once:  python -m fastf1 auth f1tv --authenticate

    python src/pipeline/make_clean_data.py
"""

from pathlib import Path

import fastf1
import pandas as pd
from fastf1.exceptions import RateLimitExceededError
from fastf1.internals.f1account import get_token

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
CLEAN_DIR = ROOT / "clean_data"
FASTF1_DIR = DATA_DIR / "fastf1"  # each downloaded race is saved here, so it downloads only once


def read(name):
    # Kaggle writes missing values as \N
    return pd.read_csv(DATA_DIR / f"{name}.csv", na_values=["\\N"])


def fastf1_race(year, rnd):
    """Laps of one race from FastF1, or None if it can't be loaded."""
    path = FASTF1_DIR / f"{year}_{rnd:02d}.csv"
    if path.exists():
        return pd.read_csv(path)
    try:
        session = fastf1.get_session(year, rnd, "R")
        session.load(laps=True, telemetry=False, weather=True, messages=False)
        f1 = session.laps
        weather = session.weather_data
    except RateLimitExceededError:
        raise  # stop downloading; handled below
    except Exception as error:
        print(f"  FastF1 {year} round {rnd} not loaded: {error}")
        return None
    race = pd.DataFrame({
        "year": year,
        "round": rnd,
        "number": pd.to_numeric(f1["DriverNumber"]),
        "lap": f1["LapNumber"],
        "compound": f1["Compound"],
        "tyre_life": f1["TyreLife"],
        "track_status": f1["TrackStatus"],
        "start": f1["LapStartTime"],
    }).dropna(subset=["lap", "start"])
    # Weather at the start of each lap (the last reading before the lap starts)
    weather = weather[["Time", "AirTemp", "TrackTemp", "Rainfall"]].rename(columns={
        "Time": "start", "AirTemp": "air_temp", "TrackTemp": "track_temp", "Rainfall": "rainfall"})
    race = pd.merge_asof(race.sort_values("start"), weather, on="start").drop(columns="start")
    race.to_csv(path, index=False)
    return race


# 1. Load the Kaggle tables
races = read("races")[["raceId", "year", "round", "name", "circuitId"]].rename(columns={"name": "race"})
circuits = read("circuits")[["circuitId", "circuitRef"]]
drivers = read("drivers")[["driverId", "code"]].rename(columns={"code": "driver"})
teams = read("constructors")[["constructorId", "name"]].rename(columns={"name": "team"})
results = read("results")[["raceId", "driverId", "constructorId", "number", "grid"]]
laps = read("lap_times")[["raceId", "driverId", "lap", "position", "milliseconds"]]
pits = read("pit_stops")[["raceId", "driverId", "lap"]]

# 2. Keep 2011-2024 (pit-stop data starts in 2011)
races = races[races["year"].between(2011, 2024)]
laps = laps[laps["raceId"].isin(races["raceId"])]

# 3. Join everything into one table
laps = (laps.merge(races, on="raceId")
            .merge(circuits, on="circuitId")
            .merge(drivers, on="driverId")
            .merge(results, on=["raceId", "driverId"], how="left")
            .merge(teams, on="constructorId", how="left"))
laps["lap_time_s"] = laps["milliseconds"] / 1000

# 4. Pit laps, stint number and tyre age (laps since the last stop)
pits = pits.drop_duplicates().assign(in_lap=True)
laps = laps.merge(pits, on=["raceId", "driverId", "lap"], how="left")
laps["in_lap"] = laps["in_lap"].fillna(False).astype(bool)
laps = laps.sort_values(["raceId", "driverId", "lap"])
laps["out_lap"] = laps.groupby(["raceId", "driverId"])["in_lap"].shift(1, fill_value=False)
laps["stint"] = laps.groupby(["raceId", "driverId"])["out_lap"].cumsum() + 1
laps["tyre_age"] = laps.groupby(["raceId", "driverId", "stint"]).cumcount() + 1

# 5. FastF1 for 2018-2024, matched on year, round, car number and lap
ff1_columns = ["compound", "tyre_life", "track_status", "air_temp", "track_temp", "rainfall"]
ff1_races = []
FASTF1_DIR.mkdir(exist_ok=True)
fastf1.Cache.configure(cache_dir=str(FASTF1_DIR))
try:
    get_token()  # signs in once; fails if there is no F1TV login
    can_download = True
except Exception as error:
    print(f"\nFastF1 sign-in failed: {error}")
    print("Sign in once with:  python -m fastf1 auth f1tv --authenticate")
    print("Using only the FastF1 races already saved in data/fastf1.\n")
    can_download = False
for year, rnd in races.loc[races["year"] >= 2018, ["year", "round"]].itertuples(index=False):
    if not can_download and not (FASTF1_DIR / f"{year}_{rnd:02d}.csv").exists():
        continue
    print(f"FastF1 {year} round {rnd}")
    try:
        race = fastf1_race(year, rnd)
    except RateLimitExceededError:
        # FastF1 allows 500 calls per hour. Saved races are kept, so the next run continues here.
        print("\nFastF1 download limit reached (500 calls per hour).")
        print("Wait about an hour and run the script again; it continues where it stopped.\n")
        can_download = False
        continue
    if race is not None:
        ff1_races.append(race)
if ff1_races:
    ff1 = pd.concat(ff1_races).drop_duplicates(["year", "round", "number", "lap"])
    laps = laps.merge(ff1, on=["year", "round", "number", "lap"], how="left")
else:
    laps[ff1_columns] = None

# 6. Flag every lap (laps are kept, so the pit model also sees safety-car laps)
# FastF1 track status codes: 4 safety car, 5 red flag, 6/7 virtual safety car (2018+ only)
track_status = laps["track_status"].astype("string").fillna("")
laps["is_sc"] = track_status.str.contains("4")
laps["is_vsc"] = track_status.str.contains("6|7")
laps["is_red_flag"] = track_status.str.contains("5")
laps["pitted_this_lap"] = laps["in_lap"]
laps["is_out_lap"] = laps["out_lap"]
laps["is_lap1"] = laps["lap"] == 1  # standing start
# Wet: the driver was on intermediate or wet tyres (2018+ only). The rainfall reading is not used,
# because it can be True in light drizzle while everyone stays on slicks at normal pace.
laps["is_wet"] = laps["compound"].isin(["INTERMEDIATE", "WET"])
median = laps.groupby(["raceId", "driverId"])["lap_time_s"].transform("median")
laps["is_slow_outlier"] = laps["lap_time_s"] >= 1.10 * median  # 10%+ slower than the driver's median
# A clean lap is a normal green-flag racing lap: use these for lap-time and tyre-wear models
laps["is_clean_lap"] = ~(laps["is_sc"] | laps["is_vsc"] | laps["is_red_flag"] | laps["pitted_this_lap"]
                         | laps["is_out_lap"] | laps["is_lap1"] | laps["is_slow_outlier"] | laps["is_wet"])

# Only these laps are removed completely
belgium_2021 = (laps["year"] == 2021) & (laps["round"] == 12)  # raced only behind the safety car
clean = laps[laps["lap_time_s"].notna() & ~belgium_2021]

# 7. Save
flags = ["is_sc", "is_vsc", "is_red_flag", "pitted_this_lap", "is_out_lap", "is_lap1",
         "is_slow_outlier", "is_wet", "is_clean_lap"]
columns = ["year", "round", "race", "circuitRef", "driver", "team", "grid",
           "lap", "position", "stint", "tyre_age", "lap_time_s"] + ff1_columns + flags
CLEAN_DIR.mkdir(exist_ok=True)
clean[columns].to_csv(CLEAN_DIR / "clean_laps.csv", index=False)
print(f"Saved {len(clean):,} laps ({clean['is_clean_lap'].sum():,} clean) -> {CLEAN_DIR / 'clean_laps.csv'}")
print(f"Laps with FastF1 data: {clean['compound'].notna().sum():,}")
