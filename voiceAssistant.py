import os
import sys
import json
import queue

import sounddevice as sd
from vosk import Model, KaldiRecognizer


# --------------------------------------------------
# VOSK MODEL
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "vosk-model-small-en-us-0.15"
)


# --------------------------------------------------
# CHECK VOSK MODEL
# --------------------------------------------------

if not os.path.exists(MODEL_PATH):
    print("Vosk model not found.")
    print()
    print("Please download:")
    print("vosk-model-small-en-us-0.15")
    print()
    print("Then place the extracted folder inside:")
    print(BASE_DIR)

    sys.exit(1)


# --------------------------------------------------
# LOAD MODEL
# --------------------------------------------------

print("Loading Vosk model...")

model = Model(MODEL_PATH)

recognizer = KaldiRecognizer(model, 16000)

audio_queue = queue.Queue()


# --------------------------------------------------
# AUDIO CALLBACK
# --------------------------------------------------

def callback(indata, frames, time, status):

    if status:
        print(status, file=sys.stderr)

    audio_queue.put(bytes(indata))


# --------------------------------------------------
# VOICE COMMAND LISTENER
# --------------------------------------------------

def listen_for_command(start_signal, exit_signal):

    camera_started = False

    print()
    print("Voice assistant started.")
    print("Say 'open' to start the camera.")
    print("Say 'stop' to exit.")
    print()

    try:

        with sd.RawInputStream(
            samplerate=16000,
            blocksize=8000,
            dtype="int16",
            channels=1,
            callback=callback
        ):

            while True:

                data = audio_queue.get()

                if recognizer.AcceptWaveform(data):

                    result = json.loads(
                        recognizer.Result()
                    )

                    text = result.get(
                        "text",
                        ""
                    ).lower().strip()

                    if not text:
                        continue

                    print(f"Recognized: {text}")

                    # ----------------------------------
                    # OPEN CAMERA
                    # ----------------------------------

                    if "open" in text:

                        if not camera_started:

                            print("Starting camera...")

                            start_signal.emit()

                            camera_started = True

                        else:

                            print(
                                "Camera is already running."
                            )

                    # ----------------------------------
                    # STOP APPLICATION
                    # ----------------------------------

                    elif "stop" in text:

                        print(
                            "Stopping application..."
                        )

                        exit_signal.emit()

                        break

    except Exception as error:

        print(
            f"Voice assistant error: {error}"
        )

