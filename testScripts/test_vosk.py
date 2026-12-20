from vosk import Model
import os

MODEL_PATH = "vosk-model-small-en-us-0.15"

if os.path.exists(MODEL_PATH):
    model = Model(MODEL_PATH)
    print("Vosk model loaded successfully!")
else:
    print("Vosk model not found!")
