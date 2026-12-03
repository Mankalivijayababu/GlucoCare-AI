
import json
from pathlib import Path

import torch
import torch.nn as nn
from PIL import Image
from torchvision import transforms
from huggingface_hub import hf_hub_download


# ==========================================
# 1. HUGGING FACE CONFIGURATION
# ==========================================

HF_REPO_ID = "mvb999/glucocare-ai-models"


# ==========================================
# 2. MODEL ARCHITECTURE
# ==========================================

class ResidualBlock(nn.Module):

    def __init__(self, in_channels, out_channels, stride=1):
        super().__init__()

        self.conv1 = nn.Conv2d(
            in_channels,
            out_channels,
            kernel_size=3,
            stride=stride,
            padding=1,
            bias=False
        )

        self.bn1 = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)

        self.conv2 = nn.Conv2d(
            out_channels,
            out_channels,
            kernel_size=3,
            stride=1,
            padding=1,
            bias=False
        )

        self.bn2 = nn.BatchNorm2d(out_channels)

        if stride != 1 or in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv2d(
                    in_channels,
                    out_channels,
                    kernel_size=1,
                    stride=stride,
                    bias=False
                ),
                nn.BatchNorm2d(out_channels)
            )
        else:
            self.shortcut = nn.Identity()

    def forward(self, x):

        identity = self.shortcut(x)

        out = self.conv1(x)
        out = self.bn1(out)
        out = self.relu(out)

        out = self.conv2(out)
        out = self.bn2(out)

        out = out + identity

        return self.relu(out)


# ==========================================
# 3. CUSTOM CNN V2
# ==========================================

class IndianFoodCNNV2(nn.Module):

    def __init__(self, num_classes=15):
        super().__init__()

        self.stem = nn.Sequential(
            nn.Conv2d(
                3, 32,
                kernel_size=3,
                stride=1,
                padding=1,
                bias=False
            ),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True)
        )

        self.layer1 = nn.Sequential(
            ResidualBlock(32, 32),
            ResidualBlock(32, 32)
        )

        self.layer2 = nn.Sequential(
            ResidualBlock(32, 64, stride=2),
            ResidualBlock(64, 64)
        )

        self.layer3 = nn.Sequential(
            ResidualBlock(64, 128, stride=2),
            ResidualBlock(128, 128)
        )

        self.layer4 = nn.Sequential(
            ResidualBlock(128, 256, stride=2),
            ResidualBlock(256, 256)
        )

        self.pool = nn.AdaptiveAvgPool2d((1, 1))

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.4),
            nn.Linear(128, num_classes)
        )

    def forward(self, x):

        x = self.stem(x)
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)

        x = self.pool(x)

        return self.classifier(x)


# ==========================================
# 4. FOOD IMAGE RECOGNITION SERVICE
# ==========================================

class FoodImageService:

    def __init__(self):

        self.device = torch.device("cpu")

        # ----------------------------------
        # Download model from Hugging Face
        # ----------------------------------

        print("Downloading Food CNN model from Hugging Face...")

        self.model_path = Path(
            hf_hub_download(
                repo_id=HF_REPO_ID,
                filename="indian_food_cnn_v2.pth",
                repo_type="model"
            )
        )

        # ----------------------------------
        # Download model configuration
        # ----------------------------------

        print("Downloading Food CNN configuration...")

        self.config_path = Path(
            hf_hub_download(
                repo_id=HF_REPO_ID,
                filename="model_config.json",
                repo_type="model"
            )
        )

        # ----------------------------------
        # Check downloaded files
        # ----------------------------------

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {self.model_path}"
            )

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration not found: {self.config_path}"
            )

        # ----------------------------------
        # Load configuration
        # ----------------------------------

        with open(
            self.config_path,
            "r",
            encoding="utf-8"
        ) as file:

            self.config = json.load(file)

        self.class_names = self.config["class_names"]
        self.image_size = self.config["image_size"]

        # ----------------------------------
        # Create model
        # ----------------------------------

        self.model = IndianFoodCNNV2(
            num_classes=len(self.class_names)
        )

        # ----------------------------------
        # Load trained weights
        # ----------------------------------

        try:

            checkpoint = torch.load(
                self.model_path,
                map_location=self.device,
                weights_only=True
            )

        except TypeError:

            # Compatibility with older PyTorch versions

            checkpoint = torch.load(
                self.model_path,
                map_location=self.device
            )

        # ----------------------------------
        # Validate checkpoint
        # ----------------------------------

        if "model_state_dict" not in checkpoint:
            raise ValueError(
                "Invalid model checkpoint: model_state_dict missing"
            )

        if checkpoint.get("architecture") != "IndianFoodCNNV2":
            raise ValueError(
                "Checkpoint architecture does not match IndianFoodCNNV2"
            )

        if checkpoint.get("class_names") != self.class_names:
            raise ValueError(
                "Class names in checkpoint and config do not match"
            )

        if checkpoint.get("image_size") != self.image_size:
            raise ValueError(
                "Image size in checkpoint and config do not match"
            )

        # ----------------------------------
        # Load model weights
        # ----------------------------------

        self.model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        self.model.to(self.device)
        self.model.eval()

        # ----------------------------------
        # Image preprocessing
        # ----------------------------------

        self.transform = transforms.Compose([

            transforms.Resize(
                (self.image_size, self.image_size)
            ),

            transforms.ToTensor(),

            transforms.Normalize(
                mean=self.config["normalization_mean"],
                std=self.config["normalization_std"]
            )

        ])

        print("Indian Food CNN V2 loaded successfully!")
        print("Device:", self.device)
        print("Number of classes:", len(self.class_names))

    # ======================================
    # 5. PREDICT FOOD FROM IMAGE
    # ======================================

    def predict(self, image: Image.Image, top_k=3):

        if not isinstance(image, Image.Image):
            raise ValueError("Input must be a PIL image")

        if image.width < 32 or image.height < 32:
            raise ValueError("Image is too small")

        if image.width * image.height > 20_000_000:
            raise ValueError("Image dimensions are too large")

        image = image.convert("RGB")

        image_tensor = self.transform(image)

        image_tensor = image_tensor.unsqueeze(0).to(self.device)

        with torch.inference_mode():

            outputs = self.model(image_tensor)

            probabilities = torch.softmax(
                outputs,
                dim=1
            )

            k = min(
                max(1, int(top_k)),
                len(self.class_names)
            )

            top_probabilities, top_indices = torch.topk(
                probabilities,
                k=k,
                dim=1
            )

        predictions = []

        for probability, index in zip(
            top_probabilities[0].tolist(),
            top_indices[0].tolist()
        ):

            predictions.append({

                "food_name": self.class_names[index],

                "confidence": round(
                    probability * 100,
                    2
                )

            })

        return {

            "predicted_food": predictions[0]["food_name"],

            "confidence": predictions[0]["confidence"],

            "top_predictions": predictions,

            "requires_user_confirmation": True,

            "automatically_saved": False

        }


# ==========================================
# 6. SINGLETON INSTANCE
# ==========================================

food_image_service = FoodImageService()
