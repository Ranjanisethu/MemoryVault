# scripts/create_embeddings.py
from keras_facenet import FaceNet
from mtcnn import MTCNN
from PIL import Image
import numpy as np
import os
from tqdm import tqdm

dataset_dir = '../dataset'
out_file = '../models/faces_embeddings.npz'
required_size = (160, 160)

detector = MTCNN()
embedder = FaceNet()

def extract_face(img_path, required_size=(160,160)):
    image = Image.open(img_path).convert('RGB')
    pixels = np.asarray(image)
    results = detector.detect_faces(pixels)
    if len(results) == 0:
        return None
    x1, y1, w, h = results[0]['box']
    x1, y1 = abs(x1), abs(y1)
    x2, y2 = x1 + w, y1 + h
    face = pixels[y1:y2, x1:x2]
    image = Image.fromarray(face)
    image = image.resize(required_size)
    return np.asarray(image)

faces = []
labels = []

for person in os.listdir(dataset_dir):
    person_path = os.path.join(dataset_dir, person)
    if not os.path.isdir(person_path):
        continue
    print(f"[INFO] Processing {person}")
    for img_file in tqdm(os.listdir(person_path)):
        img_path = os.path.join(person_path, img_file)
        try:
            face = extract_face(img_path, required_size)
            if face is not None:
                faces.append(face)
                labels.append(person)
        except Exception as e:
            print("Error processing:", img_path, e)

faces = np.array(faces)
print("[INFO] Number of faces found:", len(faces))
if len(faces) == 0:
    raise SystemExit("No faces found. Check dataset images and MTCNN output.")

# get embeddings
embeddings = embedder.embeddings(faces)  # shape (N, 512)
np.savez(out_file, embeddings=embeddings, labels=np.array(labels))
print(f"[INFO] Saved embeddings to {out_file}")
