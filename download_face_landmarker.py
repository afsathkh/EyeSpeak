"""Optional one-time download of Google's official MediaPipe Face Landmarker model."""
from pathlib import Path
from urllib.request import urlopen

MODEL_URL = "https://huggingface.co/litert-community/MediaPipe-FaceLandmarker/resolve/main/face_landmarker.task"
DESTINATION = Path(__file__).parent / "models" / "face_landmarker.task"

def main():
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading the official Face Landmarker model to {DESTINATION} ...")
    try:
        with urlopen(MODEL_URL, timeout=45) as response, DESTINATION.open("wb") as output:
            while block := response.read(1024 * 1024):
                output.write(block)
    except Exception:
        DESTINATION.unlink(missing_ok=True)
        raise
    if DESTINATION.stat().st_size < 1_000_000:
        DESTINATION.unlink(missing_ok=True)
        raise RuntimeError("Downloaded model is unexpectedly small; please retry with network access.")
    print("Face Landmarker model installed. Restart EyeSpeak to use it.")

if __name__ == "__main__":
    main()
