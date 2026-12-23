import urllib.request
import wave
import winsound
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

HERE = Path(__file__).parent
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
LINE = "Good evening, sir. All systems are online and ready when you are."

for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
    target = HERE / name
    if not target.exists():
        print("Downloading", name, "(one time only)...")
        partial = HERE / (name + ".part")
        urllib.request.urlretrieve(URL + name, partial)
        partial.rename(target)

kokoro = Kokoro(str(HERE / "kokoro-v1.0.onnx"), str(HERE / "voices-v1.0.bin"))
voices = [v for v in kokoro.get_voices() if v[:3] in ("af_", "am_", "bf_", "bm_")]

for number, voice in enumerate(voices, 1):
    print(number, voice)
print("a = American, b = British, f = female, m = male")

while True:
    choice = input("Voice number (or q to quit): ").strip()
    if choice.lower() == "q":
        break
    if not choice.isdigit() or not 1 <= int(choice) <= len(voices):
        continue
    voice = voices[int(choice) - 1]
    lang = "en-gb" if voice.startswith("b") else "en-us"
    samples, rate = kokoro.create(LINE, voice=voice, lang=lang)
    path = str(HERE / "sample.wav")
    with wave.open(path, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(rate)
        wav_file.writeframes((np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes())
    print("Playing", voice)
    winsound.PlaySound(path, winsound.SND_FILENAME)
