
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from PIL import Image
from pathlib import Path

from app.inference import predict_image
from app.gradcam import generate_gradcam


app = FastAPI(
    title="Chest X-ray AI API",
    description="AI-powered multi-label chest X-ray screening with Grad-CAM explainability",
    version="1.0.0"
)


# ---------------- CORS ---------------- #

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://lung-xray-ai-app.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- STATIC FILES ---------------- #

# Resolve the absolute Grad-CAM output directory
BASE_DIR = Path(__file__).resolve().parents[1]
GRADCAM_DIR = BASE_DIR / "gradcam_outputs"

# Ensure the directory exists
GRADCAM_DIR.mkdir(parents=True, exist_ok=True)

# Serve generated Grad-CAM images
app.mount(
    "/gradcam",
    StaticFiles(directory=str(GRADCAM_DIR)),
    name="gradcam"
)


# ---------------- HOME ROUTE ---------------- #

@app.get("/")
def home():
    return {
        "message": "Chest X-ray AI API is running"
    }


# ---------------- PREDICTION ROUTE ---------------- #

@app.post("/predict")
async def predict(file: UploadFile = File(...)):

    # Read uploaded X-ray image
    image = Image.open(file.file).convert("RGB")

    # Generate model predictions
    results = predict_image(image)

    # Identify highest scoring class
    top_class = max(
        results,
        key=results.get
    )

    class_index = list(results.keys()).index(top_class)

    # Generate Grad-CAM visualization
    gradcam_path = generate_gradcam(
        image,
        class_idx=class_index
    )

    # Extract generated image filename
    gradcam_filename = Path(gradcam_path).name

    return {
        "predictions": results,
        "gradcam": f"/gradcam/{gradcam_filename}"
    }
