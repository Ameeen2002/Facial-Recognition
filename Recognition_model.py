# pip install opencv-python face-recognition dlib numpy pandas cryptography
import json
import sqlite3
import sys

import cv2
import face_recognition
import os
import csv
from datetime import datetime
import numpy as np
import time
import tkinter as tk
from tkinter import filedialog
from cryptography.fernet import Fernet
from flask import Flask, Response, render_template
#from Start_up import Start_up
root = tk.Tk()
root.withdraw()
IsSystemActive = True
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class Recognition_model():
    def __init__(self, userId=0):
        super().__init__()
        self.userId = userId

    def generate_frames(self, the_source, frame_scale, tolerance, detection_model, known_ids, known_encodings, logged_ids):
        print(f"started video : {the_source}")
        video_capture = cv2.VideoCapture(the_source)
        frameCount = 0
        total_frames = int(video_capture.get(cv2.CAP_PROP_FRAME_COUNT))

        while True:
            ret, frame = video_capture.read()
            if not ret:
                break
            frameCount += 1
            if frameCount % 160 == 0:
                small_frame = cv2.resize(frame, (0, 0), fx=frame_scale, fy=frame_scale)
                rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_small_frame, model=detection_model)
                face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)


                for (encoding, location) in zip(face_encodings, face_locations):
                    global IsSystemActive
                    if not IsSystemActive:
                        print("System has stopped")
                        return None
                    distances = face_recognition.face_distance(known_encodings, encoding)
                    best_match_index = np.argmin(distances)
                    Student_id = "Unknown"
                    date_only_str = datetime.now().strftime("%Y-%m-%d")
                    if distances[best_match_index] < tolerance:
                        Student_id = known_ids[best_match_index]
                        Student_Name=""
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        if Student_id not in logged_ids:
                            conn2 = sqlite3.connect(resource_path('Local_DB'))
                            cursor = conn2.cursor()
                            try:
                                Student_Name=cursor.execute('SELECT Student_Name FROM Students WHERE Student_id = ?',(Student_id,)).fetchall()[0][0]
                                room_id=cursor.execute('SELECT Room_id FROM Rooms WHERE Room_cam = ?',(the_source,)).fetchall()[0][0]
                                Session_id=cursor.execute('SELECT Session_id FROM Attendance_sessions'
                                                          ' WHERE Room_id = ? AND Session_date = ?',(room_id,date_only_str)).fetchall()[0][0]
                                cursor.execute('INSERT INTO Attendance_log (Session_id, Student_id, timestamp) '
                                               'VALUES (?, ?, ?);', (Session_id, Student_id, timestamp))
                                cursor.execute("""
                                INSERT INTO Recent_recognitions (Student_id, name, timestamp)
                                VALUES (?, ?, datetime('now'))
                                """, (Student_id, Student_Name))

                                cursor.execute(
                                    "DELETE FROM Recent_recognitions WHERE timestamp < date('now', '-1 day')")

                                conn2.commit()
                            except:
                                print(Exception)
                            conn2.close()
                            with open(resource_path("attendance.csv"), "a", newline="") as csvfile:
                                csv.writer(csvfile).writerow([Student_id, timestamp])
                            logged_ids.add(Student_id)
                            print(f"NEW ATTENDANCE: {Student_Name} at {timestamp}")

        video_capture.release()

    def initiate_recognition_model(self,THE_SOURCE):
        FRAME_SCALE = 1
        TOLERANCE = 0.5
        DETECTION_MODEL = "hog"

        student_cursor = sqlite3.connect(resource_path('Local_DB'), check_same_thread=False).cursor()
        encrypted_data = student_cursor.execute("SELECT Facial_encoding FROM Students").fetchall()
        KEY_FILE = ""
        with open(resource_path("static/Key.json"), "r", newline="") as jsonfile:
            KEY_FILE = jsonfile.readline()
        jsonfile.close()
        with open(resource_path(KEY_FILE), "rb") as key_file:
            ENCRYPTION_KEY = key_file.read()
        cipher_suite = Fernet(ENCRYPTION_KEY)
        print("Encryption key loaded from file.")
        cipher_suite_s = cipher_suite
        known_encodings = []
        for encrypted_encoding_str in encrypted_data:
            try:
                decrypted_encoding_bytes = cipher_suite_s.decrypt(encrypted_encoding_str[0].encode())
                encoding_list = json.loads(decrypted_encoding_bytes.decode())
                known_encodings.append(np.array(encoding_list, dtype=np.float64))
            except Exception as e:
                print(f"Error decrypting encoding: {e}")
                continue

        known_ids = [name[0] for name in student_cursor.execute("SELECT Student_id FROM Students").fetchall()]
        logged_ids = set()

        with open(resource_path("attendance.csv"), "w", newline="") as csvfile:
            csv.writer(csvfile).writerow(["Name", "Timestamp"])

        student_cursor.close()
        return Response(self.generate_frames(THE_SOURCE, FRAME_SCALE, TOLERANCE, DETECTION_MODEL, known_ids, known_encodings, logged_ids),
                        mimetype='multipart/x-mixed-replace; boundary=frame')


def Set_System_Active():
    global IsSystemActive
    IsSystemActive = True
def Set_System_Inactive():
    global IsSystemActive
    IsSystemActive = False

if __name__ == "__main__":
    window = Recognition_model().initiate_recognition_model()