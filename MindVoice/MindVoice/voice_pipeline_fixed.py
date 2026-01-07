import os
import numpy as np
import noisereduce as nr
import soundfile as sf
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

FS = 16000
CHUNK_DURATION = 1.5
VOTE_THRESHOLD = 0.6
SIM_THRESHOLD = 0.75

os.makedirs(RECORDINGS_DIR, exist_ok=True)
os.makedirs(EMB_DIR, exist_ok=True)

# =========================
# LOAD MODELS
# =========================
# Initialize encoder globally to avoid reloading
encoder = VoiceEncoder()
print("✅ Loaded Resemblyzer model")

# =========================
# CREATE VOICE EMBEDDINGS
# =========================
def create_voice_embeddings():
    X, y = [], []

    if not os.path.exists(DATASET_PATH):
        print(f"❌ Dataset directory not found: {DATASET_PATH}")
        return

    for speaker in os.listdir(DATASET_PATH):
        speaker_path = os.path.join(DATASET_PATH, speaker)
        if not os.path.isdir(speaker_path):
            continue

        print(f"Processing speaker: {speaker}")
        for file in os.listdir(speaker_path):
            if file.endswith(".wav") or file.endswith(".mp3"):
                wav_path = os.path.join(speaker_path, file)
                try:
                    wav, _ = librosa.load(wav_path, sr=FS)
                    wav = nr.reduce_noise(y=wav, sr=FS)
                    wav = preprocess_wav(wav)
                    emb = encoder.embed_utterance(wav)

                    X.append(emb)
                    y.append(speaker)
                except Exception as e:
                    print(f"⚠️ Error processing {file}: {e}")

        print(f"✅ Finished {speaker}")

    if not X:
        print("❌ No embeddings created. Check dataset.")
        return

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
def recognize_voice(file_path):
    """
    Recognizes the speaker in the given audio file.
    Args:
        file_path (str): Path to the audio file to analyze.
    Returns:
        str: Detected speaker name or 'Unknown'.
    """
    if not os.path.exists(CLASSIFIER_PATH):
        print("⚠️ No classifier found. Creating embeddings...")
        create_voice_embeddings()
        if not os.path.exists(CLASSIFIER_PATH):
             return "Unknown" # Failed to create

    clf = joblib.load(CLASSIFIER_PATH)
    
    # Load embeddings safely
    try:
        X = np.load(os.path.join(EMB_DIR, "X.npy"))
        y = np.load(os.path.join(EMB_DIR, "y.npy"))
    except FileNotFoundError:
        print("❌ Embedding files (X.npy, y.npy) not found.")
        return "Unknown"

    # Calculate Centroids
    centroids = {s: np.mean(X[y == s], axis=0) for s in set(y)}

    # Process the input file
    try:
        wav, _ = librosa.load(file_path, sr=FS)
    except Exception as e:
        print(f"❌ Error loading file {file_path}: {e}")
        return "Unknown"

    wav = nr.reduce_noise(y=wav, sr=FS)
    wav = preprocess_wav(wav)

    chunk_size = int(CHUNK_DURATION * FS)
    chunks = [wav[i:i+chunk_size] for i in range(0, len(wav), chunk_size)]
    
    # Filter valid chunks
    embs = []
    for c in chunks:
        if len(c) > FS: # Ensure chunk is long enough
            embs.append(encoder.embed_utterance(c))

    if len(embs) == 0:
        print("❌ Unknown Speaker (too little speech or silent)")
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
# PIPELINE ENTRY POINT
# =========================
def run_voice_pipeline(file_path):
    """
    Runs the full voice recognition pipeline on a file.
    """
    if not file_path or not os.path.exists(file_path):
        print("❌ Invalid file path provided to pipeline.")
        return "Unknown"

    speaker = recognize_voice(file_path)
    return speaker

def convert_to_wav(source_path, target_path):
    """
    Converts any compatible audio file to 16kHz WAV.
    """
    try:
        # Load with librosa (handles m4a, mp3, etc.)
        y, sr = librosa.load(source_path, sr=FS)
        
        # Save as WAV using soundfile
        sf.write(target_path, y, sr)
        print(f"✅ Converted {os.path.basename(source_path)} to WAV")
        return True
    except Exception as e:
        print(f"❌ Conversion failed for {source_path}: {e}")
        return False
