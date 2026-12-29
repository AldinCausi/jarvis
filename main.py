import os, sysconfig
from pathlib import Path

nvidia = Path(sysconfig.get_paths()["purelib"]) / "nvidia"
for lib in ("cublas", "cudnn"):
    os.environ["PATH"] = str(nvidia / lib / "bin") + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel

import sounddevice as sd
import soundfile as sf

import numpy as np
import sys
import queue
from pynput import keyboard

from openai import OpenAI
import tools
from tools import TOOLS, FUNCTIONS
from dotenv import load_dotenv

import json

from pathlib import Path
import platform

from database import ConversationDatabase

load_dotenv()

SAMPLE_RATE = 16000
BLOCK_SIZE = 512

audio_buffer = []
recorded_chunks = []

def callback(indata, frames, time_info, status):
    audio_chunk = indata[:,0]
    audio_buffer.append(audio_chunk.copy())


assistant_speaking = False

whisper_model = WhisperModel("large-v3-turbo", "cuda", compute_type="int8_float16")
def transcribe_speech(audio_data):
    global assistant_speaking

    if not assistant_speaking:
        segments, _ = whisper_model.transcribe(audio_data, language="de")
        transcribed_text = " ".join(segment.text for segment in segments)
        print("\nTranskript: ", transcribed_text)
        return transcribed_text

client = OpenAI()
db = ConversationDatabase()

home = Path.home()

instructions = f"""You write Code sometimes to carry out tasks on my PC.
OS: Windows
Home: {home}
Downloads: {home / "Downloads" }
Documents: {home / "Documents"}
Music app: Spotify
Save new files to {home / "jarvis_files"} unless I say otherwise.

Antworte wie ein britischer Butler: höflich, knapp, mit trockenem Humor. Sieze mich.
"""


conversation_history = db.load_history()

def get_response(user_speech):
    if not user_speech:
        return

    conversation_history.append({"role": "user", "content": user_speech})
    db.add_message("user", user_speech)

    print("Denkt nach...\n")
    while True:

        assistant_response = client.responses.create(
            model="gpt-5.6-luna",
            instructions=instructions,
            input=conversation_history,
            tools=TOOLS
        )

        # print(assistant_response.output)

        conversation_history.extend(assistant_response.output)

        function_calls = [
            item for item in assistant_response.output
            if item.type == "function_call"
        ]

        if not function_calls:
            break

        tool_outputs = []
        for item in function_calls:
            function = FUNCTIONS.get(item.name)
            args = json.loads(item.arguments)
            if function:
                result = function(**args)
                tool_outputs.append(
                    {
                        "type": "function_call_output",
                        "call_id": item.call_id,
                        "output": str(result)
                    }
                )

        conversation_history.extend(tool_outputs)

    assistant_text = assistant_response.output_text

    conversation_history.append({"role": "assistant", "content": assistant_text})
    db.add_message("assistant", assistant_text)
    return assistant_text

def stream_response_to_file(assistant_response, file_path):
    print("Verarbeitet...")

    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        input=assistant_response,
        instructions="""
                        Voice: a distinguished English butler speaking fluent German.
                        Tone: calm, dry, polite, slightly formal. Never cheerful or salesy.
                        Pacing: brisk but unhurried, with a short pause before important details.
                        Intonation: restrained, sentences end with a falling pitch.
                        """,
        voice="onyx"
    ) as response:
        response.stream_to_file(file_path)
        return response

def play_response(file_path: str):
    global assistant_speaking

    assistant_speaking = True
    data, samplerate = sf.read(file_path)
    sd.play(data, samplerate)
    sd.wait()
    assistant_speaking = False

if __name__ == "__main__":

    events = queue.Queue()

    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        blocksize=BLOCK_SIZE,
        channels=1,
        dtype="float32",
        callback=callback
    )

    def on_press(key):
        if key == keyboard.Key.f9 and not stream.active:
            audio_buffer.clear()
            print("\nRede...\n")
            stream.start()

    def on_release(key):
        if key == keyboard.Key.f9 and stream.active:
            stream.stop()
            print("Aufnahme beendet\n")
            if audio_buffer:
                events.put(np.concatenate(audio_buffer))

    keyboard.Listener(on_press=on_press, on_release=on_release).start()
    print("Bereit. Halte F9 gedrückt, um zu sprechen.")

    try:
        while True:
            try:
                recorded_chunks = events.get(timeout=0.2)
            except queue.Empty:
                continue

            text = transcribe_speech(recorded_chunks)
            if not text:
                continue
            response = get_response(text)
            stream_response_to_file(response, "response.wav")
            print("Antwort: ", response)
            play_response("response.wav")
            if tools.stop_program_flag:
                sys.exit(0)

    except KeyboardInterrupt:
        sys.exit(0)
