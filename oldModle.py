#pip install opencv-python face-recognition dlib numpy pandas cryptography
import json

import cv2
import face_recognition
import os
import csv
from datetime import datetime
import numpy as np
import time
import tkinter as tk
from tkinter import filedialog
from Start_up import Start_up
from cryptography.fernet import Fernet
root = tk.Tk()
root.withdraw()

class LogIn(Start_up):
    def __init__(self,userId=0):
        super().__init__()
        self.userId=userId


    def initiate_recognition_model(self):
        file_path = filedialog.askopenfilename(
            title="Select a File",
            filetypes=[("All Files", "*.*"), ("Text Files", "*.txt")]
        )
        # Configuration - Adjust these values as needed
        THE_SOURCE = file_path # 0 for webcam
        FRAME_SCALE = 1  # Reduce to 0.1 for lower quality but faster processing
        TOLERANCE = 0.5  # Lower is stricter (0.6 is typical)
        DETECTION_MODEL = "hog"  # "cnn" for better accuracy (slower) and "hog" for better speed
        video_capture = ""

        # Initialize known faces
        student_cursor = LogIn().db_face_recognition.cursor()
        encrypted_data = student_cursor.execute("SELECT Facial_encoding FROM Students").fetchall()
        cipher_suite_s=LogIn().cipher_suite
        known_encodings = []
        for encrypted_encoding_str in encrypted_data:
            try:
                # Decrypt the encoding
                decrypted_encoding_bytes = cipher_suite_s.decrypt(encrypted_encoding_str[0].encode())
                decrypted_encoding_json = decrypted_encoding_bytes.decode()
                encoding_list = json.loads(decrypted_encoding_json)
                known_encodings.append(np.array(encoding_list, dtype=np.float64))
            except Exception as e:
                print(f"Error decrypting encoding: {e}")
                continue  # Skip this encoding if decryption fails

        known_names = [name[0] for name in student_cursor.execute("SELECT Student_Name FROM Students").fetchall()]
        logged_names = set()

        # Create or reset attendance file
        with open("attendance.csv", "w", newline="") as csvfile:
            csv_writer = csv.writer(csvfile)
            csv_writer.writerow(["Name", "Timestamp"])
        try:
            if THE_SOURCE.__contains__(".jpg"):
                process_IMG(THE_SOURCE,FRAME_SCALE,TOLERANCE,DETECTION_MODEL,known_names,known_encodings,logged_names)
            else:
                process_video(THE_SOURCE,FRAME_SCALE,TOLERANCE,DETECTION_MODEL,known_names,known_encodings,logged_names)
        finally:
            cv2.destroyAllWindows()
            print("Attendance tracking completed")


def process_video(THE_SOURCE,FRAME_SCALE,TOLERANCE,DETECTION_MODEL,known_names,known_encodings,logged_names):
    video_capture = cv2.VideoCapture(THE_SOURCE)
    the_cursor = LogIn().db_face_recognition.cursor()

    video_fps = video_capture.get(cv2.CAP_PROP_FPS)
    frame_delay = 1 / 30  # Target 30 FPS
    last_frame_time = time.time()
    frameCount = 0

    while True:
        # Maintain frame rate
        current_time = time.time()
        elapsed = current_time - last_frame_time

        if elapsed < frame_delay:
            time.sleep(frame_delay - elapsed)

        last_frame_time = time.time()

        ret, frame = video_capture.read()
        if not ret:
            break
        frameCount = frameCount + 1
        if frameCount % 30==0:
            small_frame = cv2.resize(frame, (0, 0), fx=FRAME_SCALE, fy=FRAME_SCALE)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            face_locations = face_recognition.face_locations(rgb_small_frame, model=DETECTION_MODEL)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

            annotated_frame = frame.copy()

            for (encoding, location) in zip(face_encodings, face_locations):
                distances = face_recognition.face_distance(known_encodings, encoding)
                best_match_index = np.argmin(distances)

                name="Unknown"

                if distances[best_match_index] < TOLERANCE:
                    name = known_names[best_match_index]
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    # Log attendance if new detection
                    if name not in logged_names:
                        with open("attendance.csv", "a", newline="") as csvfile:
                            csv_writer = csv.writer(csvfile)
                            csv_writer.writerow([name, timestamp])
                        logged_names.add(name)
                        print(f"NEW ATTENDANCE: {name} at {timestamp}")

                # Scale coordinates back to original frame size
                top, right, bottom, left = location
                top = int(top / FRAME_SCALE)
                right = int(right / FRAME_SCALE)
                bottom = int(bottom / FRAME_SCALE)
                left = int(left / FRAME_SCALE)

                # Draw green rectangle and name
                cv2.rectangle(annotated_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.putText(annotated_frame, name, (left + 6, bottom - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                cv2.imshow('Attendance System', annotated_frame)
        else:
            cv2.imshow('Attendance System', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    video_capture.release()
    cv2.destroyAllWindows()
    print("Attendance tracking completed")

    return annotated_frame
def process_IMG(THE_SOURCE,FRAME_SCALE,TOLERANCE,DETECTION_MODEL,known_names,known_encodings,logged_names):
    imageToRead = cv2.imread(THE_SOURCE)


    frame = imageToRead

    small_frame = cv2.resize(frame, (0, 0), fx=FRAME_SCALE, fy=FRAME_SCALE)
    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    face_locations = face_recognition.face_locations(rgb_small_frame, model=DETECTION_MODEL)
    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

    annotated_frame = frame.copy()
    faceID=0

    for (encoding, location) in zip(face_encodings, face_locations):
        faceID=faceID+1
        print(faceID)
        distances = face_recognition.face_distance(known_encodings, encoding)
        best_match_index = np.argmin(distances)

        name = "Unknown"

        if distances[best_match_index] < TOLERANCE:
            name = known_names[best_match_index]
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Log attendance if new detection
            if name not in logged_names:
                with open("attendance.csv", "a", newline="") as csvfile:
                    csv_writer = csv.writer(csvfile)
                    csv_writer.writerow([name, timestamp])
                logged_names.add(name)
                print(f"NEW ATTENDANCE: {name} at {timestamp}")

        # Scale coordinates back to original frame size
        top, right, bottom, left = location
        top = int(top / FRAME_SCALE)
        right = int(right / FRAME_SCALE)
        bottom = int(bottom / FRAME_SCALE)
        left = int(left / FRAME_SCALE)

        # Draw green rectangle and name
        cv2.rectangle(annotated_frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(annotated_frame, name, (left + 6, bottom - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    newSizeFrame=cv2.resize(annotated_frame,(800,600))
    cv2.imshow('Attendance System', newSizeFrame)
    cv2.waitKey(0)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("errors!!")


def start_recognition():
    login = LogIn()
    login.initiate_recognition_model()

if __name__ == "__main__":
    window = LogIn().initiate_recognition_model()
