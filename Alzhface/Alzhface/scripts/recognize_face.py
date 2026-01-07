# scripts/recognize_realtime.py
import cv2
import numpy as np
from mtcnn import MTCNN
from keras_facenet import FaceNet
import time
import pyttsx3
import os

EMBED_PATH = '../models/faces_embeddings.npz'
DETECTION_SIZE = (160, 160)
SIMILARITY_THRESHOLD = 0.60  # start here, tune between 0.5-0.75

# load known embeddings
data = np.load(EMBED_PATH, allow_pickle=True)
known_embeddings = data['embeddings']
known_labels = data['labels']

detector = MTCNN()
embedder = FaceNet()
engine = pyttsx3.init()
engine.setProperty('rate', 150)

# cooldown to avoid repeating speech often (seconds)
SPEAK_COOLDOWN = 5
last_spoken = {}  # label -> last spoken time

def cosine_similarity(a, b):
    # a: (512,) b:(N,512) -> returns (N,)
    a_norm = a / np.linalg.norm(a)
    b_norm = b / np.linalg.norm(b, axis=1, keepdims=True)
    sims = np.dot(b_norm, a_norm)
    return sims

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise SystemExit("Cannot open webcam")

print("Press 'q' to quit.")

while True:
    ret, frame = cap.read()
    if not ret:
        break
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = detector.detect_faces(rgb)
    for res in results:
        x, y, w, h = res['box']
        x, y = abs(x), abs(y)
        x2, y2 = x + w, y + h
        face = rgb[y:y2, x:x2]
        if face.size == 0:
            continue
        face = cv2.resize(face, DETECTION_SIZE)
        face = np.expand_dims(face, axis=0)
        emb = embedder.embeddings(face)[0]  # (512,)
        sims = cosine_similarity(emb, known_embeddings)  # (N,)
        best_idx = np.argmax(sims)
        best_sim = sims[best_idx]
        label = "Unknown"
        if best_sim >= SIMILARITY_THRESHOLD:
            label = str(known_labels[best_idx])
        # draw box and label
        cv2.rectangle(frame, (x, y), (x2, y2), (0,255,0), 2)
        cv2.putText(frame, f"{label} {best_sim:.2f}", (x, y-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

        # speech (with cooldown)
        now = time.time()
        last = last_spoken.get(label, 0)
        if now - last > SPEAK_COOLDOWN:
            if label == "Unknown":
                engine.say("Unknown person")
            else:
                # customize message
                engine.say(f"This is {label}")
            engine.runAndWait()
            last_spoken[label] = now

    cv2.imshow('Recognize (press q to quit)', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
