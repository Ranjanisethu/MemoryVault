# recognize_voice.py
import os
import numpy as np
import librosa
import noisereduce as nr
import joblib
from collections import Counter
from resemblyzer import VoiceEncoder, preprocess_wav
from scipy.spatial.distance import cosine

# Paths
RECORDING = "recordings/temp.wav"
EMB_DIR = "voice_embeddings"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLASSIFIER_PATH = os.path.join(BASE_DIR, "voice_classifier.pkl")

# Parameters
CHUNK_DURATION = 1.5
VOTE_THRESHOLD = 0.6
SIM_THRESHOLD = 0.75

# Load models
encoder = VoiceEncoder()
clf = joblib.load(CLASSIFIER_PATH)
print("✅ Encoder & classifier loaded")

# Load speaker embeddings (X.npy, y.npy)
X = np.load(os.path.join(EMB_DIR, "X.npy"))
y = np.load(os.path.join(EMB_DIR, "y.npy"))

# Build speaker centroids
centroids = {}
for speaker in set(y):
    centroids[speaker] = np.mean(X[y == speaker], axis=0)

# Load and preprocess audio
wav, _ = librosa.load(RECORDING, sr=16000)
wav = nr.reduce_noise(y=wav, sr=16000)
wav = preprocess_wav(wav)

# Split into chunks
chunk_size = int(CHUNK_DURATION * 16000)
chunks = [wav[i:i+chunk_size] for i in range(0, len(wav), chunk_size)]
embs = [encoder.embed_utterance(c) for c in chunks if len(c) > 16000]

if len(embs) < 2:
    print("❌ Unknown Speaker (too little speech)")
    exit()

# Classifier predictions
preds = clf.predict(embs)
speaker, count = Counter(preds).most_common(1)[0]
vote_conf = count / len(preds)

# Cosine similarity verification
centroid = centroids[speaker]
sims = [1 - cosine(e, centroid) for e in embs]
avg_sim = np.mean(sims)

# Debug info
print(f"🔍 Predicted: {speaker}")
print(f"📊 Vote confidence: {vote_conf:.2f}")
print(f"🔗 Avg similarity: {avg_sim:.2f}")

# Final decision
if vote_conf >= VOTE_THRESHOLD and avg_sim >= SIM_THRESHOLD:
    print(f"\n🎤 Recognized Speaker: {speaker}")
else:
    print("\n❌ Unknown Speaker")
