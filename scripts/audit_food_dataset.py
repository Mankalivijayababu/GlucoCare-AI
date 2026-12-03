
import hashlib
import json
from pathlib import Path
from collections import defaultdict

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_DIR = PROJECT_ROOT / "data" / "food_images"

SPLITS = ["train", "val", "test"]

SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
}


def calculate_hash(file_path):
    """Calculate SHA256 hash for exact duplicate detection."""

    digest = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def inspect_image(file_path):
    """Check image readability and dimensions."""

    try:
        with Image.open(file_path) as image:
            image.verify()

        with Image.open(file_path) as image:
            width, height = image.size
            image_format = image.format

        if width < 32 or height < 32:
            return False, width, height, image_format

        return True, width, height, image_format

    except Exception:
        return False, None, None, None


def main():

    print("=" * 65)
    print("INDIAN FOOD DATASET AUDIT")
    print("=" * 65)

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: {DATASET_DIR}"
        )

    class_sets = {}

    for split in SPLITS:

        split_dir = DATASET_DIR / split

        if not split_dir.exists():
            raise FileNotFoundError(
                f"Missing split directory: {split_dir}"
            )

        class_sets[split] = {
            path.name
            for path in split_dir.iterdir()
            if path.is_dir()
        }

    # All splits should contain the same class folders.
    reference_classes = class_sets["train"]

    print("\nCLASS DIRECTORY CHECK")

    for split in SPLITS:
        missing = reference_classes - class_sets[split]
        extra = class_sets[split] - reference_classes

        print(f"\n{split.upper()}")

        print("Classes:", len(class_sets[split]))
        print("Missing classes:", sorted(missing))
        print("Extra classes:", sorted(extra))

    all_hashes = defaultdict(list)

    total_images = 0
    valid_images = 0
    corrupted_images = []
    empty_classes = []
    split_counts = {}
    dimensions = defaultdict(int)

    # Inspect every image.
    for split in SPLITS:

        print(f"\nAUDITING {split.upper()}")

        split_counts[split] = {}

        for class_name in sorted(reference_classes):

            class_dir = DATASET_DIR / split / class_name

            if not class_dir.exists():
                continue

            image_files = [
                path
                for path in class_dir.rglob("*")
                if path.is_file()
                and path.suffix.lower() in SUPPORTED_EXTENSIONS
            ]

            split_counts[split][class_name] = len(image_files)

            if not image_files:
                empty_classes.append(
                    f"{split}/{class_name}"
                )

            for image_path in image_files:

                total_images += 1

                is_valid, width, height, image_format = (
                    inspect_image(image_path)
                )

                if not is_valid:

                    corrupted_images.append(
                        str(image_path)
                    )

                    continue

                valid_images += 1

                dimensions[f"{width}x{height}"] += 1

                image_hash = calculate_hash(image_path)

                all_hashes[image_hash].append({
                    "split": split,
                    "class": class_name,
                    "path": str(image_path),
                })

        print("Images:", sum(split_counts[split].values()))

    # Find exact duplicates appearing across different splits.
    cross_split_duplicates = []

    for image_hash, locations in all_hashes.items():

        involved_splits = {
            item["split"]
            for item in locations
        }

        if len(involved_splits) > 1:
            cross_split_duplicates.append({
                "sha256": image_hash,
                "locations": locations,
            })

    summary = {
        "total_images": total_images,
        "valid_images": valid_images,
        "corrupted_images": corrupted_images,
        "empty_classes": empty_classes,
        "cross_split_duplicates": cross_split_duplicates,
        "split_counts": split_counts,
        "image_dimensions": dict(dimensions),
        "classes": sorted(reference_classes),
    }

    report_path = DATASET_DIR / "audit_report.json"

    with open(
        report_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            summary,
            file,
            indent=4,
        )

    print("\n" + "=" * 65)
    print("FINAL AUDIT SUMMARY")
    print("=" * 65)

    print("Total images:", total_images)
    print("Valid images:", valid_images)
    print("Corrupted images:", len(corrupted_images))
    print("Empty classes:", len(empty_classes))
    print(
        "Exact duplicate hashes across splits:",
        len(cross_split_duplicates),
    )

    print("\nImage dimensions:")

    for dimension, count in sorted(dimensions.items()):
        print(dimension, ":", count)

    print("\nAudit report:", report_path)

    if (
        corrupted_images
        or empty_classes
        or cross_split_duplicates
        or any(
            class_sets[split] != reference_classes
            for split in SPLITS
        )
    ):
        print("\nAUDIT WARNING: Review the report before training.")
    else:
        print("\nAUDIT PASSED: No basic integrity problems detected.")


if __name__ == "__main__":
    main()
