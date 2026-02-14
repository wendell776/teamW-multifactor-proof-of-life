import requests
import cv2
import base64
import time

# A. Ask the server for a challenge
response = requests.get("http://127.0.0.1:8000/generate-challenge")
data = response.json()
challenge = data["challenge"]
session_id = data["session_id"]

print(f"ACTION REQUIRED: Please {challenge} at the camera!")
time.sleep(2)  # Give user time to prepare

# B. Capture a photo (Automatic Camera Selector)
# We try indices 0, 1, and 2 to find your active webcam
cam = None
for index in [0, 1, 2]:
    cam = cv2.VideoCapture(700)
    if cam.isOpened():
        break

if not cam or not cam.isOpened():
    print("Error: Could not access any webcam.")
    exit()

ret, frame = cam.read()
cam.release()

if ret:
    # C. Prepare the image for the internet
    _, buffer = cv2.imencode('.jpg', frame)
    img_str = "data:image/jpeg;base64," + base64.b64encode(buffer).decode()

    # D. Send data to server (URL now includes session_id)
    payload = {"image": img_str, "challenge": challenge}
    result = requests.post(f"http://127.0.0.1:8000/verify-live/{session_id}", json=payload)

    # E. Print the server's verdict
    print("SERVER RESPONSE:", result.json())
else:
    print("Error: Failed to capture image from webcam.")