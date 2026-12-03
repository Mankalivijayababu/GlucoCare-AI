
from pathlib import Path
import zipfile

source = Path("data/food_images")
output = Path("indian_food_cleaned.zip")

required_folders = ["train", "val", "test"]

for folder in required_folders:
    if not (source / folder).is_dir():
        raise FileNotFoundError(f"Missing folder: {source / folder}")

if output.exists():
    output.unlink()

count = 0

with zipfile.ZipFile(
    output, "w", compression=zipfile.ZIP_STORED
) as archive:

    for folder in required_folders:
        for file in (source / folder).rglob("*"):
            if file.is_file():
                archive.write(
                    file,
                    arcname=file.relative_to(source)
                )
                count += 1

print("Dataset ZIP created successfully.")
print("Images/files archived:", count)
print("ZIP location:", output.resolve())
print("ZIP size (MB):", round(output.stat().st_size / (1024 * 1024), 2))
