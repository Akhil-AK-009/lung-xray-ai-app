import torch
import torch.nn.functional as F
import numpy as np
import cv2
import uuid

from pathlib import Path
from PIL import Image

from app.model_loader import model, DEVICE
from app.preprocessing import transform


class GradCAM:

    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.activations = None

        self.target_layer.register_forward_hook(
            self.forward_hook
        )

    def forward_hook(self, module, input, output):
        self.activations = output

    def generate(self, input_tensor, class_idx):

        self.model.zero_grad(set_to_none=True)

        with torch.enable_grad():

            input_tensor = input_tensor.detach().requires_grad_(True)

            output = self.model(input_tensor)

            score = output[:, class_idx]

            grads = torch.autograd.grad(
                outputs=score,
                inputs=self.activations,
                grad_outputs=torch.ones_like(score),
                retain_graph=False
            )[0]

        weights = grads.mean(dim=(2, 3), keepdim=True)

        cam = (weights * self.activations).sum(dim=1)

        cam = F.relu(cam)

        cam -= cam.min()

        cam /= (cam.max() + 1e-8)

        return cam.detach().cpu().numpy()[0]


# Select the final convolutional feature layer
target_layer = model.backbone.features[-1]

# Initialize Grad-CAM using the shared model
gradcam = GradCAM(model, target_layer)


def generate_gradcam(image: Image.Image, class_idx=0):

    # Convert input image to RGB
    image = image.convert("RGB")

    original = np.array(image)

    original = cv2.resize(original, (224, 224))

    # Apply the same preprocessing used during model inference
    input_tensor = transform(image).unsqueeze(0).to(DEVICE)

    # Generate class-specific activation map
    cam = gradcam.generate(input_tensor, class_idx)

    cam = cv2.resize(cam, (224, 224))

    # Generate coloured heatmap
    heatmap = cv2.applyColorMap(
        np.uint8(255 * cam),
        cv2.COLORMAP_JET
    )

    # Overlay heatmap on original X-ray
    overlay = cv2.addWeighted(
        original,
        0.6,
        heatmap,
        0.4,
        0
    )

    # Create output directory
    output_dir = Path(__file__).resolve().parents[1] / "gradcam_outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate a unique filename
    save_path = output_dir / f"gradcam_{uuid.uuid4().hex}.jpg"

    # Encode image in memory
    # This avoids Windows Unicode-path issues with cv2.imwrite()
    success, encoded_image = cv2.imencode(
        ".jpg",
        cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR)
    )

    if not success:
        raise RuntimeError("OpenCV failed to encode Grad-CAM image")

    # Save using Python's Unicode-safe file handling
    save_path.write_bytes(encoded_image.tobytes())

    # Verify saved image
    if not save_path.exists():
        raise RuntimeError(
            f"Grad-CAM image could not be saved: {save_path}"
        )

    if save_path.stat().st_size == 0:
        raise RuntimeError(
            f"Grad-CAM image is empty: {save_path}"
        )

    return str(save_path)