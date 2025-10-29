import os
import cv2

DATA_DIR = './data'
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

dataset_size = 100

# Automatically find working camera index
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open camera.")
    exit()

# Ask how many classes you want to collect
num_classes = int(input("Enter the number of classes to collect: "))

for i in range(num_classes):
    class_name = input(f"Enter name for class {i + 1}: ").strip()

    if not class_name:
        print("Class name cannot be empty. Skipping...")
        continue

    class_dir = os.path.join(DATA_DIR, class_name)
    if not os.path.exists(class_dir):
        os.makedirs(class_dir)

    print(f"\nCollecting data for class '{class_name}'")

    # Wait for user to press 'Q' to start collecting
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to read frame. Check camera connection.")
            break

        cv2.putText(frame, f"Ready to record '{class_name}'? Press 'Q' to start.",
                    (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2, cv2.LINE_AA)
        cv2.imshow('frame', frame)

        if cv2.waitKey(25) & 0xFF == ord('q'):
            break

    counter = 0
    while counter < dataset_size:
        ret, frame = cap.read()
        if not ret:
            print("Failed to capture image.")
            continue

        cv2.imshow('frame', frame)
        cv2.imwrite(os.path.join(class_dir, f'{counter}.jpg'), frame)
        counter += 1

        # Press 'Q' to stop early if needed
        if cv2.waitKey(25) & 0xFF == ord('q'):
            break

    print(f"✅ Done collecting {counter} images for '{class_name}'.")

cap.release()
cv2.destroyAllWindows()
print("\nAll data collection complete!")
