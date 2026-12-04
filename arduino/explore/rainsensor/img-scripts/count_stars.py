# Run as:
# source /mnt/c/Users/marcd/Projects/starcount/.venv/bin/activate
# PYTHONPATH=/mnt/c/Users/marcd/Projects/starcount python count_stars.py 2026-11-26
from csv import DictReader, DictWriter
from pathlib import Path
import sys

from starcount import count_stars

IMG_DIR = "data/900/2026-cropped"
RESULT_FILE = "data/900/starcounts.csv"


def run(start_date):
    starcounts = {}
    fieldnames = ["station", "date", "time", "count"]
    if not Path(RESULT_FILE).exists():
        with open(RESULT_FILE, 'w', newline='') as csvfile:
            writer = DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
    img_paths = [
        img_path for img_path in Path("data/900/2026").glob("*/*.jpg")
        if img_path.parts[3] >= start_date
    ]
    for img_path in img_paths:
        # img_900_2026-09-16_18-23-55-858_0727-0004-0
        station, datestr, timestr = img_path.name.split("_")[1:4]
        timestr = timestr[:-4]
        count = count_stars(img_path)
        print(count, station, datestr, timestr)
        with open(RESULT_FILE, 'a', newline='') as csvfile:
            writer = DictWriter(csvfile, fieldnames=fieldnames)
            writer.writerow({
                "station": station,
                "date": datestr,
                "time": timestr,
                "count": count,
            })


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Provide startdate yyyy-mm-dd as argument")
        exit(1)
    run(sys.argv[1])
