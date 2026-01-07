# scripts/capture_images.py
import cv2
import os
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--name', required=True, help='Person name (folder will be created under dataset/)')
parser.add_argument('--count', type=int, default=50, help='Number of photos to capture')
parser.add_argument('--dataset', default='../dataset', help='Path to dataset folder')
args = parser.parse_args()

person_dir = os.path.join(args.dataset, args.name)
os.makedirs(person_dir, exist_ok=True)

cap = cv2.VideoCapture(0)
count = 0
print("Press SPACE to capture. Press ESC to exit early.")
while True:
    ret, frame = cap.read()
    if not ret:
        break
    cv2.imshow('Capture - Press SPACE to save', frame)
    key = cv2.waitKey(1) & 0xFF
    if key == 27:  # ESC
        break
    if key == 32:  # SPACE
        filename = os.path.join(person_dir, f'{args.name}_{count+1}.jpg')
        cv2.imwrite(filename, frame)
        count += 1
        print(f"Saved {filename} ({count}/{args.count})")
        if count >= args.count:
            break

cap.release()
cv2.destroyAllWindows()
print("Done.")
