# record_voice.py
import os
import sounddevice as sd
import soundfile as sf
import webrtcvad
import numpy as np
import noisereduce as nr

def record_voice(filename="temp.wav", fs=16000, aggressiveness=2, max_duration=10):
    folder = "recordings"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)

    vad = webrtcvad.Vad(aggressiveness)
    print("🎙️ Speak now...")

    audio = sd.rec(int(max_duration * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()
    audio = audio.flatten()

    frame_length = int(fs * 30 / 1000)
    frames = [audio[i:i+frame_length].tobytes() for i in range(0, len(audio), frame_length)]
    voiced_frames = [f for f in frames if vad.is_speech(f, fs)]

    if len(voiced_frames) == 0:
        print("❌ No speech detected!")
        return None

    voiced_audio = np.frombuffer(b''.join(voiced_frames), dtype='int16').astype(np.float32)
    voiced_audio /= np.max(np.abs(voiced_audio))

    reduced_audio = nr.reduce_noise(y=voiced_audio, sr=fs)

    sf.write(path, reduced_audio, fs)
    print(f"✅ Saved cleaned voice to {path}")
    return path

if __name__ == "__main__":
    record_voice()
