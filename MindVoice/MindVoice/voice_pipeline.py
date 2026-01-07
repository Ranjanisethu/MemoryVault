import os
import numpy as np
import sounddevice as sd
import soundfile as sf
import webrtcvad
import noisereduce as nr
import librosa
import joblib
from collections import Counter
from resemblyzer import VoiceEncoder, preprocess_wav
from sklearn.ensemble import RandomForestClassifier
from scipy.spatial.distance import cosine

# =========================
# PATHS & CONSTANTS
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_PATH = os.path.join(BASE_DIR, "dataset")
RECORDINGS_DIR = os.path.join(BASE_DIR, "recordings")
EMB_DIR = os.path.join(BASE_DIR, "voice_embeddings")

CLASSIFIER_PATH = os.path.join(BASE_DIR, "voice_classifier.pkl")
TEMP_RECORDING = os.path.join(RECORDINGS_DIR, "temp.wav")

FS = 16000
MAX_DURATION = 10
CHUNK_DURATION = 1.5
VOTE_THRESHOLD = 0.6
SIM_THRESHOLD = 0.75

os.makedirs(RECORDINGS_DIR, exist_ok=True)
os.makedirs(EMB_DIR, exist_ok=True)

# =========================
# LOAD MODELS
# =========================
encoder = VoiceEncoder()
print("✅ Loaded Resemblyzer model")

# =========================
# RECORD VOICE
# =========================
def record_voice():
    vad = webrtcvad.Vad(2)
    print("🎙️ Speak now...")

    audio = sd.rec(int(MAX_DURATION * FS), samplerate=FS, channels=1, dtype='int16')
    sd.wait()
    audio = audio.flatten()

    frame_length = int(FS * 30 / 1000)
    frames = [audio[i:i+frame_length].tobytes() for i in range(0, len(audio), frame_length)]
    voiced_frames = [f for f in frames if vad.is_speech(f, FS)]

    if not voiced_frames:
        print("❌ No speech detected")
        return None

    voiced_audio = np.frombuffer(b''.join(voiced_frames), dtype='int16').astype(np.float32)
    voiced_audio /= np.max(np.abs(voiced_audio))

    reduced = nr.reduce_noise(y=voiced_audio, sr=FS)
    sf.write(TEMP_RECORDING, reduced, FS)

    print(f"✅ Voice saved to {TEMP_RECORDING}")
    return TEMP_RECORDING

# =========================
# CREATE VOICE EMBEDDINGS
# =========================
def create_voice_embeddings():
    X, y = [], []

    for speaker in os.listdir(DATASET_PATH):
        speaker_path = os.path.join(DATASET_PATH, speaker)
        if not os.path.isdir(speaker_path):
            continue

        print(f"Processing speaker: {speaker}")
        for file in os.listdir(speaker_path):
            if file.endswith(".wav"):
                wav_path = os.path.join(speaker_path, file)
                wav, _ = librosa.load(wav_path, sr=FS)
                wav = nr.reduce_noise(y=wav, sr=FS)
                wav = preprocess_wav(wav)
                emb = encoder.embed_utterance(wav)

                X.append(emb)
                y.append(speaker)

        print(f"✅ Finished {speaker}")

    X = np.vstack(X)
    y = np.array(y)

    np.save(os.path.join(EMB_DIR, "X.npy"), X)
    np.save(os.path.join(EMB_DIR, "y.npy"), y)

    clf = RandomForestClassifier(n_estimators=200, random_state=42)
    clf.fit(X, y)
    joblib.dump(clf, CLASSIFIER_PATH)

    print("✅ Embeddings & classifier saved")

# =========================
# RECOGNIZE VOICE
# =========================
def recognize_voice():
    if not os.path.exists(CLASSIFIER_PATH):
        print("⚠️ No classifier found. Creating embeddings...")
        create_voice_embeddings()

    clf = joblib.load(CLASSIFIER_PATH)
    X = np.load(os.path.join(EMB_DIR, "X.npy"))
    y = np.load(os.path.join(EMB_DIR, "y.npy"))

    # Centroids
    centroids = {s: np.mean(X[y == s], axis=0) for s in set(y)}

    wav, _ = librosa.load(TEMP_RECORDING, sr=FS)
    wav = nr.reduce_noise(y=wav, sr=FS)
    wav = preprocess_wav(wav)

    chunk_size = int(CHUNK_DURATION * FS)
    chunks = [wav[i:i+chunk_size] for i in range(0, len(wav), chunk_size)]
    embs = [encoder.embed_utterance(c) for c in chunks if len(c) > FS]

    if len(embs) < 2:
        print("❌ Unknown Speaker (too little speech)")
        return "Unknown"

    preds = clf.predict(embs)
    speaker, count = Counter(preds).most_common(1)[0]
    vote_conf = count / len(preds)

    sims = [1 - cosine(e, centroids[speaker]) for e in embs]
    avg_sim = np.mean(sims)

    print(f"🔍 Predicted: {speaker}")
    print(f"📊 Vote confidence: {vote_conf:.2f}")
    print(f"🔗 Avg similarity: {avg_sim:.2f}")

    if vote_conf >= VOTE_THRESHOLD and avg_sim >= SIM_THRESHOLD:
         return speaker
    else:
         return "Unknown"


# =========================
# MAIN
# =========================
def run_voice_pipeline():
    path = record_voice()
    if path is None:
        return "Unknown"

    speaker = recognize_voice()
    return speaker

