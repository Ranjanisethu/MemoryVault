# create_voice_embedding.py
import os
import numpy as np
import librosa
from resemblyzer import VoiceEncoder, preprocess_wav
import noisereduce as nr
from sklearn.ensemble import RandomForestClassifier
import joblib
DATASET_PATH = os.path.join("..", "dataset")
EMBEDDINGS_PATH = "voice_embeddings"
CLASSIFIER_PATH = "voice_classifier.pkl"

os.makedirs(EMBEDDINGS_PATH, exist_ok=True)

encoder = VoiceEncoder()
print("✅ Loaded Resemblyzer model")

X = []  # embeddings
y = []  # labels

for speaker in os.listdir(DATASET_PATH):
    speaker_path = os.path.join(DATASET_PATH, speaker)
    if not os.path.isdir(speaker_path):
        continue

    print(f"Processing speaker: {speaker}")
    for file in os.listdir(speaker_path):
        if file.endswith(".wav"):
            wav_path = os.path.join(speaker_path, file)
            wav, _ = librosa.load(wav_path, sr=16000)
            wav = nr.reduce_noise(y=wav, sr=16000)
            wav = preprocess_wav(wav)
            emb = encoder.embed_utterance(wav)
            X.append(emb)
            y.append(speaker)

    print(f"✅ Finished {speaker}")

X = np.vstack(X)
y = np.array(y)

# Save embeddings
np.save(os.path.join(EMBEDDINGS_PATH, "X.npy"), X)
np.save(os.path.join(EMBEDDINGS_PATH, "y.npy"), y)

# Train Random Forest classifier
clf = RandomForestClassifier(n_estimators=200, random_state=42)
clf.fit(X, y)
joblib.dump(clf, CLASSIFIER_PATH)
print(f"✅ Classifier trained and saved to {CLASSIFIER_PATH}")
