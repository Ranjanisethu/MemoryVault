# =========================================
# FACE PIPELINE (CAPTURE + EMBED + RECOGNIZE)
# =========================================
import base64
import os
import cv2
import time
import argparse
import numpy as np
from tqdm import tqdm
from PIL import Image
import pyttsx3

from mtcnn import MTCNN
from keras_facenet import FaceNet

# -------------------- CONSTANTS --------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_DIR = os.path.join(
    BASE_DIR,
    "..", "..",
    "static", "uploads"
)

REQUIRED_SIZE = (160, 160)
SIMILARITY_THRESHOLD = 0.60
SPEAK_COOLDOWN = 5

# -------------------- MODELS --------------------
detector = MTCNN()
embedder = FaceNet()

# -------------------- UTILS --------------------
def cosine_similarity(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b, axis=1, keepdims=True)
    return np.dot(b, a)
def get_embed_path(user_id):
    return os.path.join(
        BASE_DIR,
        "..", "..",
        "static", "uploads",
        f"user_{user_id}",
        "face_embeddings.npz"
    )

def extract_face(img_path):
    image = Image.open(img_path).convert("RGB")
    pixels = np.asarray(image)
    results = detector.detect_faces(pixels)
    if not results:
        return None
    x, y, w, h = results[0]["box"]
    x, y = abs(x), abs(y)
    face = pixels[y:y+h, x:x+w]
    face = Image.fromarray(face).resize(REQUIRED_SIZE)
    return np.asarray(face)

# ==================================================
# 1️⃣ CAPTURE IMAGES
# ==================================================
def capture_images(name, count):
    person_dir = os.path.join(DATASET_DIR, name)
    os.makedirs(person_dir, exist_ok=True)

    cap = cv2.VideoCapture(0)
    saved = 0

    print("Press SPACE to capture | ESC to exit")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow("Capture", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == 27:
            break
        if key == 32:
            saved += 1
            path = os.path.join(person_dir, f"{name}_{saved}.jpg")
            cv2.imwrite(path, frame)
            print(f"Saved {path}")
            if saved >= count:
                break

    cap.release()
    cv2.destroyAllWindows()
    print("Capture completed")

# ==================================================
# 2️⃣ CREATE EMBEDDINGS
# ==================================================
def create_embeddings(user_id):
    faces, labels = [], []

    user_dir = os.path.join(DATASET_DIR, f"user_{user_id}", "photos")

    if not os.path.exists(user_dir):
        raise RuntimeError("No photos uploaded")

    for img in os.listdir(user_dir):
        img_path = os.path.join(user_dir, img)
        face = extract_face(img_path)

        if face is not None:
            faces.append(face)
            labels.append(img.split("_")[0])  # name from filename

    if not faces:
      return False   # 👈 do NOT crash

    faces = np.array(faces)
    embeddings = embedder.embeddings(faces)

    embed_path = get_embed_path(user_id)
    os.makedirs(os.path.dirname(embed_path), exist_ok=True)

    np.savez(embed_path,
             embeddings=embeddings,
             labels=np.array(labels))
    return True

# ==================================================
# 3️⃣ REAL-TIME RECOGNITION
# ==================================================
def recognize_realtime():
    data = np.load(EMBED_PATH, allow_pickle=True)
    known_embeddings = data["embeddings"]
    known_labels = data["labels"]

    engine = pyttsx3.init()
    engine.setProperty("rate", 150)

    last_spoken = {}

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Camera not accessible")

    print("Press Q to quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = detector.detect_faces(rgb)

        for res in results:
            x, y, w, h = res["box"]
            x, y = abs(x), abs(y)
            face = rgb[y:y+h, x:x+w]
            if face.size == 0:
                continue

            face = cv2.resize(face, REQUIRED_SIZE)
            emb = embedder.embeddings(np.expand_dims(face, axis=0))[0]

            sims = cosine_similarity(emb, known_embeddings)
            idx = np.argmax(sims)
            label = "Unknown"
            if sims[idx] >= SIMILARITY_THRESHOLD:
                label = known_labels[idx]

            cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)
            cv2.putText(frame, f"{label} {sims[idx]:.2f}", (x,y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

            now = time.time()
            if now - last_spoken.get(label, 0) > SPEAK_COOLDOWN:
                engine.say(f"This is {label}" if label != "Unknown" else "Unknown person")
                engine.runAndWait()
                last_spoken[label] = now

        cv2.imshow("Face Recognition", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    
def recognize_once(user_id, image_base64):

    embed_path = get_embed_path(user_id)

    # Auto-train if embeddings not found
    if not os.path.exists(embed_path):
        trained = create_embeddings(user_id)
        if not trained:
            return "No face data available. Ask caregiver to upload clear photos."

    # Load embeddings
    data = np.load(embed_path, allow_pickle=True)
    known_embeddings = data["embeddings"]
    known_labels = data["labels"]

    # 🔑 Decode base64 image
    try:
        img_bytes = base64.b64decode(image_base64.split(",")[1])
        img_array = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    except Exception:
        return "Invalid image data"

    if frame is None:
        return "Invalid frame"

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = detector.detect_faces(rgb)

    if not results:
        return "Unknown"

    x, y, w, h = results[0]["box"]
    x, y = abs(x), abs(y)
    face = rgb[y:y+h, x:x+w]

    if face.size == 0:
        return "Unknown"

    face = cv2.resize(face, REQUIRED_SIZE)
    emb = embedder.embeddings(np.expand_dims(face, axis=0))[0]

    sims = cosine_similarity(emb, known_embeddings)
    idx = np.argmax(sims)

    if sims[idx] >= SIMILARITY_THRESHOLD:
        return str(known_labels[idx])
    else:
        return "Unknown"



# ==================================================
# CLI ENTRY
# ==================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True,
                        choices=["capture", "embed", "recognize", "all"])
    parser.add_argument("--name", help="Person name")
    parser.add_argument("--count", type=int, default=50)

    args = parser.parse_args()

    if args.mode == "capture":
        if not args.name:
            raise ValueError("--name required for capture")
        capture_images(args.name, args.count)

    elif args.mode == "embed":
        create_embeddings()

    elif args.mode == "recognize":
        recognize_realtime()
    elif args.mode == "all":
          if not args.name:
              raise ValueError("--name is required for --mode all")

          print("📸 STEP 1: Capturing images")
          capture_images(args.name, args.count)

          print("🧠 STEP 2: Creating embeddings")
          create_embeddings()

          print("🎥 STEP 3: Starting recognition")
          recognize_realtime()
