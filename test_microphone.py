import sounddevice as sd
import json
from vosk import Model, KaldiRecognizer

MODEL_PATH = "vosk-model-small-en-us-0.15"

print("Loading Vosk model...")
model = Model(MODEL_PATH)
recognizer = KaldiRecognizer(model, 16000)

print("\nAvailable audio devices:")
print(sd.query_devices())

print("\nMicrophone test started!")
print("Speak something. Press Ctrl+C to stop.\n")


def callback(indata, frames, time, status):
    if status:
        print("Audio status:", status)

    if recognizer.AcceptWaveform(bytes(indata)):
        result = json.loads(recognizer.Result())
        text = result.get("text", "")

        if text:
            print("Recognized:", text)


try:
    with sd.RawInputStream(
        samplerate=16000, blocksize=8000, dtype="int16", channels=1, callback=callback
    ):
        while True:
            sd.sleep(1000)

except KeyboardInterrupt:
    print("\nMicrophone test stopped.")

except Exception as e:
    print("Error:", e)
