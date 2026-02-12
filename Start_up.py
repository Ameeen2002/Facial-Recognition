import json
import os
import sqlite3
import sys

import face_recognition
import bcrypt
import numpy as np
from cryptography.fernet import Fernet

# Define a file to store the encryption key
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class Start_up():
    def __init__(self):
        super().__init__()
        # Initialize db_face_recognition, ENCRYPTION_KEY, and cipher_suite to None
        # They will be properly set when Constructing_database is called.
        self.db_face_recognition = None
        self.ENCRYPTION_KEY = None
        self.cipher_suite = None

    # Modified: Removed the default argument for db_face_recognition.
    # Now, the caller MUST provide a connection, or the method will create one.
    def Constructing_database(self, db_connection=None):
        # Establish the database connection if not provided
        if db_connection is None:
            print("No database connection provided. Creating a new one.")
            self.db_face_recognition = sqlite3.connect(resource_path('Local_DB'), check_same_thread=False)
        else:
            print("Using provided database connection.")
            self.db_face_recognition = db_connection

        # Ensure the cipher_suite is initialized before proceeding with encryption/decryption
        self.ENCRYPTION_KEY = None
        self.cipher_suite = None

        theCursor = self.db_face_recognition.cursor() # Use self.db_face_recognition

        KEY_FILE = ""
        with open(resource_path("static/Key.json"), "r", newline="") as jsonfile:
            KEY_FILE = jsonfile.readline()
        jsonfile.close()

        try:
            # Try to select from Admins table to check if DB structure exists
            theCursor.execute("SELECT * FROM Admins")
            # If successful, database structure exists. Try to load the key.
            try:
                with open(resource_path(KEY_FILE), "rb") as key_file:
                    self.ENCRYPTION_KEY = key_file.read()
                self.cipher_suite = Fernet(self.ENCRYPTION_KEY)
                print("Encryption key loaded from file.")
            except FileNotFoundError:
                print(f"Encryption key file '{KEY_FILE}' not found. Generating a new key.")
                self._generate_and_store_key()
            except Exception as e:
                print(f"Error loading encryption key: {e}. Generating a new key.")
                self._generate_and_store_key()

        except sqlite3.OperationalError:
            # If SELECT * FROM Admins failed, the table (or database) doesn't exist.
            print("Database or Admins table not found. Initializing new database structure.")
            self._generate_and_store_key() # Generate key first for encryption during setup

            # Create tables
            self.db_face_recognition.execute(
                "CREATE TABLE Admins (Admin_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "Admin_name VARCHAR(100) NOT NULL,"
                "User_name VARCHAR(50) NOT NULL UNIQUE,"
                "User_password BLOB NOT NULL"
                ");")
            self.db_face_recognition.execute(
                "CREATE TABLE Rooms ("
                "Room_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "Room_name VARCHAR(100) NOT NULL,"
                "Room_cam VARCHAR(100) NOT NULL"
                ");")
            self.db_face_recognition.execute(
                "CREATE TABLE Attendance_sessions ("
                "Session_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "Room_id INT NOT NULL,"
                "Session_date TIMESTAMP NOT NULL,"
                "day_of_week VARCHAR(10),"
                "FOREIGN KEY (Room_id) REFERENCES Rooms(Room_id)"
                ");")
            self.db_face_recognition.execute(
                "CREATE TABLE Students ("
                "Student_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "Student_Name VARCHAR(100) NOT NULL,"
                "Student_College_id  VARCHAR(100) NOT NULL,"
                "Facial_encoding TEXT NOT NULL"
                ");")
            self.db_face_recognition.execute(
                "CREATE TABLE Attendance_log ("
                "Log_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "Session_id INT NOT NULL,"
                "Student_id INT NOT NULL,"
                "timestamp TIMESTAMP NOT NULL,"
                "FOREIGN KEY (Session_id) REFERENCES Attendance_sessions(Session_id),"
                "FOREIGN KEY (Student_id) REFERENCES Students(Student_id)"
                ");")
            #To store the latest recognized students
            self.db_face_recognition.execute(
                "CREATE TABLE Recent_recognitions ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "Student_id TEXT,"
                "name TEXT,"
                "timestamp TEXT"
                ");")
            #Clean up the history older than the day
            self.db_face_recognition.execute(
                "DELETE FROM Recent_recognitions WHERE timestamp < date('now', '-1 day')"
            )

            theCursor.execute(
                "INSERT INTO Rooms (Room_name,Room_cam) VALUES ( ?, ?)",
                ("K516",r"C:\College\Final Project\Face_recognition\FRT\movie clip test(2).mkv")
            )

            theCursor.execute(
                "INSERT INTO Rooms (Room_name,Room_cam) VALUES ( ?, ?)",
                ("K517", r"C:\College\Final Project\Face_recognition\FRT\Movie clip test(1).mkv")
            )#to be deleted!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
            self.db_face_recognition.commit()


    def Generate_face_encodings(self):
        KEY_FILE = ""
        with open(resource_path("static/Key.json"), "r", newline="") as jsonfile:
            KEY_FILE = jsonfile.readline()
        jsonfile.close()
        try:
            with open(resource_path(KEY_FILE), "rb") as key_file:
                self.ENCRYPTION_KEY = key_file.read()
            self.cipher_suite = Fernet(self.ENCRYPTION_KEY)
            print("Encryption key loaded from file.")
        except FileNotFoundError:
            print(f"Encryption key file '{KEY_FILE}' not found. Generating a new key.")
            self._generate_and_store_key()
        except Exception as e:
            print(f"Error loading encryption key: {e}. Generating a new key.")
            self._generate_and_store_key()
        KNOWN_FACES_DIR = ""
        with open(resource_path("static/Known_faces.json"), "r", newline="") as known_face:
            KNOWN_FACES_DIR = known_face.readline()
        known_face.close()
        if not os.path.exists(KNOWN_FACES_DIR):
            print(f"Error: Directory '{KNOWN_FACES_DIR}' not found!")
            os.makedirs(KNOWN_FACES_DIR)
            print(f"Directory '{KNOWN_FACES_DIR}' created. Please add face images.")

        # Ensure cipher_suite is available for encryption before this loop

        if self.cipher_suite is None:
            raise RuntimeError("Cipher suite not initialized before processing known faces.")

        known_encodings = []
        known_names = []
        # No need for logged_names if only inserting/updating
        self.db_face_recognition = sqlite3.connect(resource_path('Local_DB'), check_same_thread=False)
        theCursor = self.db_face_recognition.cursor()

        for filename in os.listdir(KNOWN_FACES_DIR):
            try:
                image_path = os.path.join(KNOWN_FACES_DIR, filename)
                if os.path.isfile(image_path):
                    image = face_recognition.load_image_file(image_path)
                    encodings = face_recognition.face_encodings(image)
                    if encodings:
                        encoding = encodings[0]
                        known_encodings.append(encoding)
                        student_name_and_College_id = os.path.splitext(filename)[0]
                        student_name = student_name_and_College_id.split("_")[0]
                        Student_College_id = student_name_and_College_id.split("_")[1]
                        known_names.append(student_name)

                        # Convert numpy array to a JSON string
                        encoding_json = json.dumps(encoding.tolist())
                        # Encrypt the JSON string using the class's cipher_suite
                        encrypted_encoding = self.cipher_suite.encrypt(encoding_json.encode()).decode()

                        # Insert or Update student in the database
                        try:
                            theCursor.execute(
                                "INSERT INTO Students (Student_Name, Facial_encoding,Student_College_id) VALUES (?, ?, ?)",
                                (student_name, encrypted_encoding, Student_College_id)
                            )
                            print(f"Added {student_name} to the database (encrypted).")
                        except sqlite3.IntegrityError:
                            print(
                                f"Student {student_name} already exists in the database. Skipping.")
                            # In a real scenario, you might want to update the encrypted encoding here.
                            pass

                    else:
                        print(f"No face found in {filename}. Skipping.")
            except Exception as e:
                print(f"Error processing {filename}: {str(e)}")

        self.db_face_recognition.commit()  # Commit changes after all inserts

        if not known_encodings:
            print("No valid faces processed from known_faces directory!")
        else:
            print(
                f"Processed {len(known_names)} known faces from directory and attempted to add/update in DB (encrypted).")

        print("Database initialization and face loading complete (with encryption).")
        self.db_face_recognition.close()
        # Final check to ensure cipher_suite is always initialized

        if self.cipher_suite is None:
            raise RuntimeError("Cipher suite not initialized! Check key loading/generation logic.")

    def _generate_and_store_key(self):
        self.ENCRYPTION_KEY = Fernet.generate_key()
        self.cipher_suite = Fernet(self.ENCRYPTION_KEY)
        KEY_FILE = ""
        with open(resource_path("static/Key.json"), "r", newline="") as jsonfile:
            KEY_FILE = jsonfile.readline()
        jsonfile.close()
        print(KEY_FILE)
        try:
            with open(resource_path(KEY_FILE), "wb") as key_file:
                key_file.write(self.ENCRYPTION_KEY)
            print("New encryption key generated and stored.")
        except Exception as e:
            print(f"Error storing encryption key: {e}")
            # If key storage fails, it's critical. You might want to handle this more severely.
            raise RuntimeError("Failed to store encryption key! Cannot proceed without a key.")

    def Add_admin(self,name,username,password):
        conn = sqlite3.connect(resource_path('Local_DB'))
        cursor = conn.cursor()
        hashed_password = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        cursor.execute('INSERT INTO Admins (Admin_name,User_name,User_password) VALUES ( ?, ?, ?) '
                       ,(name,username, hashed_password))
        conn.commit()
        conn.close()

    def Add_room(self,name,camera):

        conn = sqlite3.connect(resource_path('Local_DB'))
        cursor = conn.cursor()
        cursor.execute('INSERT INTO Rooms (Room_name,Room_cam) VALUES ( ?, ?) '
                       ,(name,camera))
        conn.commit()
        conn.close()

    def Change_known_facses(self,dir="known_faces"):
        with open(resource_path("static/Known_faces.json"), "w", newline="") as jasonfile:
            jasonfile.write(dir)
        jasonfile.close()
    def Set_key_default(self, dir):
        with open(resource_path("static/Key.json"), "w", newline="") as jasonfile:
            jasonfile.write(dir)
        jasonfile.close()
    def Change_key_location(self,dir):#when there is internet this method is meant to delete the data base and reacle Set_key_default(dir) and Constructing_database() that is it
        os.remove(resource_path("static/encryption.key"))
        os.remove(resource_path("Local_DB"))
        print(dir)
        self.Set_key_default(dir)
        self.Constructing_database()




