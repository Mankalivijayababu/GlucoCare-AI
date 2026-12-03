
import argparse
import csv
import json
import shutil
from pathlib import Path

from datasets import ClassLabel, load_dataset
from PIL import Image, ImageOps
from tqdm import tqdm


# ==========================================================
# CONFIGURATION
# ==========================================================

DATASET_ID = "bharat-raghunathan/indian-foods-dataset"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "data" / "food_images"

MANIFEST_PATH = OUTPUT_DIR / "manifest.csv"

SUMMARY_PATH = OUTPUT_DIR / "dataset_summary.json"

RANDOM_SEED = 42
VALIDATION_RATIO = 0.15

IMAGE_COLUMN_CANDIDATES = ["image", "img", "images"]
LABEL_COLUMN_CANDIDATES = ["label", "labels", "target"]


# ==========================================================
# HELPERS
# ==========================================================

def find_column(dataset, candidates):
    """Find an available column from a list of candidates."""

    for column in candidates:
        if column in dataset.column_names:
            return column

    raise ValueError(
        f"Could not find any of these columns: {candidates}. "
        f"Available columns: {dataset.column_names}"
    )


def find_class_names(dataset, label_column):
    """Read class names from the dataset ClassLabel feature."""

    feature = dataset.features[label_column]

    if not isinstance(feature, ClassLabel):
        raise ValueError(
            f"Expected ClassLabel for '{label_column}', "
            f"but found {type(feature).__name__}."
        )

    return feature.names


def prepare_image(image):
    """Convert a dataset image into a clean RGB image."""

    if image is None:
        raise ValueError("Image is missing.")

    if not isinstance(image, Image.Image):
        raise ValueError(
            f"Expected PIL image, received {type(image).__name__}."
        )

    image = ImageOps.exif_transpose(image)

    # Handle transparent images safely.
    if image.mode in ("RGBA", "LA"):
        background = Image.new("RGB", image.size, "white")

        if image.mode == "RGBA":
            background.paste(image, mask=image.getchannel("A"))
        else:
            background.paste(image.convert("RGBA"),
                             mask=image.convert("RGBA").getchannel("A"))

        image = background

    else:
        image = image.convert("RGB")

    if image.width < 32 or image.height < 32:
        raise ValueError(
            f"Image is too small: {image.size}"
        )

    return image


# ==========================================================
# EXPORT A SPLIT
# ==========================================================

def export_split(
    dataset,
    split_name,
    image_column,
    label_column,
    class_names,
    manifest_rows,
):
    """Export images into class-specific directories."""

    split_counts = {
        class_name: 0
        for class_name in class_names
    }

    failed_images = []

    for index, example in enumerate(
        tqdm(dataset, desc=f"Exporting {split_name}")
    ):
        label_id = example[label_column]

        class_name = class_names[label_id]

        destination_dir = (
            OUTPUT_DIR / split_name / class_name
        )

        destination_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        filename = f"{split_name}_{index:06d}.jpg"

        destination_path = destination_dir / filename

        try:
            image = prepare_image(example[image_column])

            image.save(
                destination_path,
                format="JPEG",
                quality=95,
                optimize=True,
            )

            # Verify the saved image.
            with Image.open(destination_path) as check:
                check.verify()

            split_counts[class_name] += 1

            manifest_rows.append({
                "split": split_name,
                "class_name": class_name,
                "filename": filename,
                "relative_path": str(
                    destination_path.relative_to(OUTPUT_DIR)
                ).replace("\\", "/"),
                "source_index": index,
            })

        except Exception as exc:
            failed_images.append({
                "split": split_name,
                "index": index,
                "class_name": class_name,
                "error": str(exc),
            })

            if destination_path.exists():
                destination_path.unlink()

    print(f"\n{split_name.upper()} COUNTS")

    for class_name, count in split_counts.items():
        print(f"{class_name:20s}: {count}")

    return split_counts, failed_images


# ==========================================================
# MAIN DATASET PREPARATION
# ==========================================================

def main():
    parser = argparse.ArgumentParser(
        description="Prepare the Indian food image dataset."
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Delete and recreate the existing output directory.",
    )

    args = parser.parse_args()

    print("=" * 65)
    print("INDIAN FOOD IMAGE DATASET PREPARATION")
    print("=" * 65)

    # Step 1: Prevent accidental deletion.
    if OUTPUT_DIR.exists():
        if not args.overwrite:
            raise FileExistsError(
                f"{OUTPUT_DIR} already exists.\n"
                "If you want to recreate it, run with --overwrite."
            )

        print("Removing previous prepared dataset...")
        shutil.rmtree(OUTPUT_DIR)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Step 2: Download dataset.
    print("\nSTEP 1: DOWNLOADING DATASET")

    dataset_dict = load_dataset(DATASET_ID)

    print("Available splits:", list(dataset_dict.keys()))

    if "train" not in dataset_dict or "test" not in dataset_dict:
        raise ValueError(
            "Expected the dataset to contain train and test splits."
        )

    source_train = dataset_dict["train"]
    source_test = dataset_dict["test"]

    # Step 3: Identify columns.
    image_column = find_column(
        source_train,
        IMAGE_COLUMN_CANDIDATES,
    )

    label_column = find_column(
        source_train,
        LABEL_COLUMN_CANDIDATES,
    )

    if image_column not in source_test.column_names:
        raise ValueError(
            "Image column is missing from the test split."
        )

    if label_column not in source_test.column_names:
        raise ValueError(
            "Label column is missing from the test split."
        )

    class_names = find_class_names(
        source_train,
        label_column,
    )
    test_class_names = find_class_names(
    source_test,
    label_column,
)

if test_class_names != class_names:
    raise ValueError(
        "Training and testing class mappings do not match."
    )

    print("\nSTEP 2: DATASET INFORMATION")

    print("Dataset:", DATASET_ID)
    print("Image column:", image_column)
    print("Label column:", label_column)
    print("Number of classes:", len(class_names))
    print("Original training images:", len(source_train))
    print("Original test images:", len(source_test))

    print("\nClasses:")

    for class_name in class_names:
        print("-", class_name)

    # Step 4: Split original training data into train and validation.
    print("\nSTEP 3: CREATING TRAIN / VALIDATION SPLITS")

    split_data = source_train.train_test_split(
        test_size=VALIDATION_RATIO,
        seed=RANDOM_SEED,
        stratify_by_column=label_column,
    )

    train_data = split_data["train"]
    validation_data = split_data["test"]

    # Keep original test data untouched.
    test_data = source_test

    print("Training:", len(train_data))
    print("Validation:", len(validation_data))
    print("Testing:", len(test_data))

    # Step 5: Export images.
    print("\nSTEP 4: EXPORTING IMAGES")

    manifest_rows = []
    failed_images = []

    train_counts, failures = export_split(
        train_data,
        "train",
        image_column,
        label_column,
        class_names,
        manifest_rows,
    )
    failed_images.extend(failures)

    val_counts, failures = export_split(
        validation_data,
        "val",
        image_column,
        label_column,
        class_names,
        manifest_rows,
    )
    failed_images.extend(failures)

    test_counts, failures = export_split(
        test_data,
        "test",
        image_column,
        label_column,
        class_names,
        manifest_rows,
    )
    failed_images.extend(failures)

    # Step 6: Save manifest.
    print("\nSTEP 5: SAVING MANIFEST")

    with open(
        MANIFEST_PATH,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        fieldnames = [
            "split",
            "class_name",
            "filename",
            "relative_path",
            "source_index",
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(manifest_rows)

    # Step 7: Save dataset summary.
    summary = {
        "dataset_id": DATASET_ID,
        "random_seed": RANDOM_SEED,
        "validation_ratio": VALIDATION_RATIO,
        "image_size": "Original dimensions preserved",
        "image_format": "JPEG",
        "color_mode": "RGB",
        "classes": class_names,
        "counts": {
            "train": train_counts,
            "val": val_counts,
            "test": test_counts,
        },
        "total_images": len(manifest_rows),
        "failed_images": failed_images,
    }

    with open(
        SUMMARY_PATH,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            summary,
            file,
            indent=4,
        )

    print("\n" + "=" * 65)
    print("DATASET PREPARATION FINISHED")
    print("=" * 65)

    print("Successfully exported:", len(manifest_rows))
    print("Failed images:", len(failed_images))
    print("Manifest:", MANIFEST_PATH)
    print("Summary:", SUMMARY_PATH)

    if failed_images:
        print(
            "\nWARNING: Some images could not be exported. "
            "Inspect dataset_summary.json."
        )


if __name__ == "__main__":
    main()
