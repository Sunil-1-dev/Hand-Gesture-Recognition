import os
import sys
import json
import queue
import sounddevice as sd

from vosk import Model, KaldiRecognizer

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MODEL_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "vosk-model-small-en-us-0.15"
)

SAMPLE_RATE = 16000
BLOCK_SIZE = 8000

audio_queue = queue.Queue()

model = None
recognizer = None


# --------------------------------------------------
# LOAD VOSK MODEL
# --------------------------------------------------


def load_model():
    global model, recognizer

    if not os.path.isdir(MODEL_PATH):
        raise FileNotFoundError(
            f"Vosk model not found at:\n{MODEL_PATH}\n\n"
            "Please download and extract the Vosk model "
            "inside your project folder."
        )

    print("Loading Vosk model...")

    model = Model(MODEL_PATH)
    recognizer = KaldiRecognizer(model, SAMPLE_RATE)

    print("Vosk model loaded successfully.")


# --------------------------------------------------
# AUDIO CALLBACK
# --------------------------------------------------


def audio_callback(indata, frames, time_info, status):
    if status:
        print(f"Audio status: {status}", file=sys.stderr)

    audio_queue.put(bytes(indata))


# --------------------------------------------------
# VOICE ASSISTANT
# --------------------------------------------------


def listen_for_command(start_signal, exit_signal):

    load_model()

    camera_started = False
    audio_queue.queue.clear()

    print("\nVoice assistant is ready.")
    print("Say 'open' to start gesture control.")
    print("Say 'stop' to exit the application.\n")

    try:
        with sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            blocksize=BLOCK_SIZE,
            dtype="int16",
            channels=1,
            callback=audio_callback,
        ):

            while True:

                data = audio_queue.get()

                if recognizer.AcceptWaveform(data):

                    result = json.loads(recognizer.Result())
                    recognized_text = result.get("text", "").lower()

                    if not recognized_text:
                        continue

                    print(f"Recognized: {recognized_text}")

                    # Start camera
                    if "open" in recognized_text and not camera_started:

                        print("Starting gesture control...")
                        start_signal.emit()

                        camera_started = True

                    # Exit application
                    elif "stop" in recognized_text:

                        print("Exiting application...")

                        exit_signal.emit()
                        break

    except Exception as error:
        print(f"Voice assistant error: {error}")

        # Notify the GUI to exit cleanly
        exit_signal.emit()


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    print("This module is designed to run through main.py.")
