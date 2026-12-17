
import torch
from PIL import Image

from app.model_loader import model, DEVICE
from app.preprocessing import transform
from app.labels import TARGET_LABELS


def predict_image(image: Image.Image):

    image = image.convert("RGB")

    image_tensor = transform(image)
    image_tensor = image_tensor.unsqueeze(0).to(DEVICE)

    with torch.no_grad():

        outputs = model(image_tensor)

        probabilities = torch.sigmoid(outputs)[0]

    results = {}

    for idx, label in enumerate(TARGET_LABELS):

        results[label] = round(
            float(probabilities[idx]) * 100,
            2
        )

    return results
