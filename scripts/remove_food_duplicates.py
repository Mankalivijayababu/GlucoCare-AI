
import hashlib
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path("data/food_images")
REVIEW_DIR = Path("data/food_images_duplicates_review")

SPLITS = ["test", "val", "train"]
PRIORITY = {"test": 0, "val": 1, "train": 2}
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

def get_hash(path):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()

def main():
    if not ROOT.exists():
        raise FileNotFoundError(f"Dataset folder not found: {ROOT}")

    if REVIEW_DIR.exists():
        raise FileExistsError(
            f"{REVIEW_DIR} already exists. "
            "Rename it or inspect it before running again."
        )

    groups = defaultdict(list)

    for split in SPLITS:
        split_dir = ROOT / split

        for path in split_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                class_name = path.parent.name
                groups[get_hash(path)].append({
                    "path": path,
                    "split": split,
                    "class_name": class_name
                })

    duplicate_groups = {
        h: items for h, items in groups.items()
        if len(items) > 1
    }

    moved = 0
    kept = 0
    skipped_label_conflicts = 0

    print(f"Duplicate groups found: {len(duplicate_groups)}")

    for image_hash, items in duplicate_groups.items():
        labels = {item["class_name"] for item in items}

        # Do not automatically handle conflicting class labels.
        if len(labels) > 1:
            skipped_label_conflicts += 1
            print("\nLABEL CONFLICT - manual review required:")
            for item in items:
                print(item["path"])
            continue

        items.sort(
            key=lambda item: (
                PRIORITY[item["split"]],
                str(item["path"]).lower()
            )
        )

        # Keep the highest-priority copy.
        keeper = items[0]
        kept += 1

        for item in items[1:]:
            source = item["path"]

            relative = source.relative_to(ROOT)
            destination = REVIEW_DIR / relative

            destination.parent.mkdir(parents=True, exist_ok=True)

            shutil.move(str(source), str(destination))
            moved += 1

    print("\n" + "=" * 55)
    print("DUPLICATE CLEANUP SUMMARY")
    print("=" * 55)
    print(f"Duplicate groups: {len(duplicate_groups)}")
    print(f"Groups retained: {kept}")
    print(f"Files moved to review: {moved}")
    print(f"Label-conflict groups skipped: {skipped_label_conflicts}")
    print(f"Review folder: {REVIEW_DIR}")

    print("\nNo files were permanently deleted.")
    print("Run the dataset audit again after reviewing this result.")

if __name__ == "__main__":
    main()
