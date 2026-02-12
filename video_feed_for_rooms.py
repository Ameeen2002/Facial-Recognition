import json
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

root = tk.Tk()
root.withdraw()
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class video_feed_for_rooms():
    def __init__(self, userId=0):
        super().__init__()
        self.userId = userId

    def generate_frames(self, the_source):
        video_capture = cv2.VideoCapture(the_source)
        frame_delay = 1 / 30
        last_frame_time = time.time()
        frameCount = 0

        while True:
            current_time = time.time()
            elapsed = current_time - last_frame_time
            if elapsed < frame_delay:
                time.sleep(frame_delay - elapsed)
            last_frame_time = time.time()

            ret, frame = video_capture.read()
            if not ret:
                break
            frameCount += 1
            try:
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            except Exception as e:
                    print(f"Error encoding frame: {e}")
                    break

        video_capture.release()

    def initiate_Video_feed(self,THE_SOURCE):
        return Response(self.generate_frames(THE_SOURCE),
                        mimetype='multipart/x-mixed-replace; boundary=frame')


if __name__ == "__main__":
    window = video_feed_for_rooms().initiate_Video_feed()