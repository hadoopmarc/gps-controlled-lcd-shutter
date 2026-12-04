from pathlib import Path
import subprocess
import sys

from tqdm import tqdm


def run(start_date):
    img_paths = [
        img_path for img_path in Path("data/900/2026").glob("*/*.jpg")
        if img_path.parts[3] >= start_date
    ]
    for img_path in tqdm(img_paths):
        day_target = Path("data/900/2026-cropped") / img_path.parts[-2]
        day_target.mkdir(exist_ok=True, parents=True)
        subprocess.run([
            "magick",
            img_path,
            "-crop",
            "2250x1950+1370+860",
            day_target / img_path.name
        ])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Provide startdate yyyy-mm-dd as argument")
        exit(1)
    run(sys.argv[1])
