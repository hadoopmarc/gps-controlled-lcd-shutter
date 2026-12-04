"""
Simplifying assumptions for processing:
 - gathering training data will not cover much more than a year
 - the number of data points is sufficiently small that all data can be
   (re)processed every time when new data is added and can be stored in
   a single parquet file
 - time ranges of a physical data file may overlap with these from multiple
   online data files, and vice versa
"""
import argparse
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from tqdm import tqdm

RAW_DIR = "data/raw"
ALLSKY_DIR = "data"


def run(station_no):
    # Read csv
    online_dfs = []
    arduino_dfs = []
    for path in Path(RAW_DIR).glob("*.csv"):
        print(f"Start processing {path}")
        if "buien" in path.name:
            online_dfs.append(pd.read_csv(
                path,
                parse_dates=["datetime"],
                date_format="ISO8601"
            ))
        else:
            df = (pd.read_csv(
                path,
                sep=r"\s+",
                names=["datetime", "iswet", "t_amb", "t_sky"],
                dtype={"iswet":  str, "t_sky": str}
            ))
            obsdate = datetime.strptime(path.name.split("-")[-1][:6], "%d%m%y")
            dateshift_indices = list(df.loc[df.datetime == "00:00:00"].index)
            df["datetime"] = pd.to_timedelta(df["datetime"])
            df["days"] = pd.cut(
                df.index,
                bins=[0] + dateshift_indices + [len(df)],
                right=False,
                labels=range(len(dateshift_indices) + 1)
            ).astype(int)
            df["days"] = pd.to_timedelta(df["days"], unit="day")
            df["datetime"] = obsdate + df["datetime"] + df["days"]
            del df["days"]
            arduino_dfs.append(df)
        print(f"Finished processing {path}")

    # Online data
    online_df = (
        pd.concat(online_dfs)
        .rename(columns={"datetime": "datetime"})
        .reset_index(drop=True)
    )
    # Data before 2025-07-07 were not saved as UTC
    print("Start data interpolation")
    no_utc = datetime(2025, 7, 7)
    online_df.loc[online_df.datetime < no_utc, "datetime"] = \
        online_df.loc[online_df.datetime < no_utc, "datetime"] - timedelta(hours=2)
    interpolated_dfs = [online_df]
    for dt in tqdm(range(1, 5)):
        shifted_df = online_df.loc[:].apply(interpolate_rain, dt=dt, axis=1)
        interpolated_dfs.append(shifted_df)
    online_df = pd.concat(interpolated_dfs).sort_values(by="datetime").reset_index(drop=True)
    print(online_df)
    # online_df.to_excel("tmp_online.xlsx")

    # Sensor data
    arduino_df = (
        pd.concat(arduino_dfs, ignore_index=True)
        .sort_values(by="datetime")
        .reset_index(drop=True)
    )
    # Older data had erroneous patterns +000.-4 and -001.-6 for negative temperatures
    arduino_df["t_sky"] = arduino_df["t_sky"].str.replace(
        r"([+-][\d]{3})[.]-([\d]+)",
        lambda m: f"{m.group(1)}.{m.group(2)}" if m.group(2) != "10" else f"{int(m.group(1)) - 1}.0",
        regex=True
    ).astype(float)
    print(arduino_df)
    # arduino_df.to_excel("tmp_arduino.xlsx")

    # Optional starcount data from allsky station
    starcount_file = Path(ALLSKY_DIR) / str(station_no) / "starcounts.csv"
    count_df = pd.DataFrame()
    if starcount_file.exists():
        count_df = pd.read_csv(starcount_file)
        count_df["datetime"] = (
            pd.to_datetime(count_df.date)
            + pd.to_timedelta(count_df.time.str.slice(0,6).str.replace("-", ":") + "00"))
        missing_minutes = []
        rows = count_df[["datetime", "count"]].to_dict(orient="records")
        for row1, row2 in zip(rows[:-1], rows[1:]):
            if row2["datetime"] - row1["datetime"] == pd.to_timedelta("00:02:00"):
                missing_minutes.append({
                    "datetime": row1["datetime"] + pd.to_timedelta("00:01:00"),
                    "count": (row1["count"] + row1["count"]) // 2
                })
        # print(missing_minutes)
        count_df = pd.concat([count_df[["datetime", "count"]], pd.DataFrame(missing_minutes)])
        count_df = count_df.sort_values(by="datetime").reset_index(drop=True)
        # print(count_df)

    # Combined data
    all_df = pd.merge_ordered(
        arduino_df, online_df, left_on="datetime", right_on="datetime", how="outer"
    )
    all_df["deltaT"] = all_df["t_amb"] - all_df["t_sky"]
    all_df["numwet"] = all_df["iswet"].apply(lambda x: len([c for c in x if c == '1']) if pd.notna(x) else np.nan)
    if len(count_df) > 0:
        all_df = pd.merge_ordered(
            all_df, count_df, left_on="datetime", right_on="datetime", how="outer"
        )
        all_df["nstars"] = all_df["count"]
        del all_df["count"]
    col_max = {
        "nstars": 150.,
        "numwet": 10.,
        "deltaT": 40.,
        "t0": 6.,
        "t1": 6.
    }
    for col, max_val in col_max.items():
        all_df[col] = all_df[col].apply(lambda x: x / max_val if x != -1 else np.nan)
    all_df.to_parquet(Path("data", f"clearsky_data_{station_no}.parquet"))
    all_df.to_excel(Path("data", f"clearsky_data_{station_no}.xlsx"))
    print(all_df)


def interpolate_rain(row, dt):
    # dt takes values of 1, 2, 3, 4 minutes
    rain_names = [f"t{i}" for i in range(24)]
    for i, name in enumerate(rain_names[:-1]):
        row[name] = ((5. - dt) * row[name] + dt * row[rain_names[i+1]]) / 5.
    row["datetime"] = row["datetime"] + timedelta(minutes=dt)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("en_station", type=int, help="EN station 900 <= int < 1000")
    args = parser.parse_args()
    run(args.en_station)
