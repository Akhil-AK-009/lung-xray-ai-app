
from pathlib import Path

import torch

from app.model import create_model


# Device
DEVICE = torch.device("cpu")

# Project root:
# lung-xray-ai-app/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Trained model checkpoint
MODEL_PATH = PROJECT_ROOT / "models" / "best_model_finetuned.pth"


def load_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {MODEL_PATH}"
        )

    model = create_model(num_classes=5)

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE
    )

    model.load_state_dict(checkpoint)

    model.to(DEVICE)
    model.eval()

    return model


# Load only once when the application imports this module
model = load_model()
