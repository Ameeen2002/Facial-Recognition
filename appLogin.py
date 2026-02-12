#pip install flask
import csv
import io
import sys
import threading
import datetime
import webbrowser

import bcrypt
from cryptography.fernet import Fernet
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, make_response, send_file
import face_recognition
from flask import Flask, render_template, request, redirect, url_for,session
import sqlite3
import os
import json
from Recognition_model import Recognition_model
import Recognition_model
from video_feed_for_rooms import video_feed_for_rooms
from AttendanceCounter import AttendanceCounter
import Start_up

app = Flask(__name__)
import secrets
app.secret_key = secrets.token_hex(32)
#---

Recognition_model.IsSystemActive=False
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def check_user_credentials(username, password):
    conn = sqlite3.connect(resource_path('Local_DB'))
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Admins WHERE User_name = ?", (username,))
    user = cursor.fetchone()
    if user:
        stored_hash = user[3]
        if bcrypt.checkpw(password.encode(), stored_hash):
            return user

    return None
@app.route('/')
def home():
    if os.path.exists(resource_path("Local_DB")):
        print("database found!")
        return render_template('login.html')
    else:
        print("Starting database construction in background")
        thread = threading.Thread(target=db_construction)
        thread.daemon = True  # Allows the main program to exit even if this thread is running
        thread.start()
        return render_template('ConfigurationUI.html')

def db_construction():
    print("Constructing database in a background...")
    Start_up.Start_up().Change_known_facses()
    Start_up.Start_up().Set_key_default(resource_path("static\encryption.key"))
    Start_up.Start_up().Constructing_database()
    print("Database construction complete.")

@app.route('/db_construction_done')
def db_construction_done():
    print("done with construction loading login.")
    Start_up.Start_up().Generate_face_encodings()
    return render_template('login.html')


@app.route('/add-admin', methods=['POST'])
def add_admin():
    data = request.get_json()
    if not data or 'name' not in data or 'username' not in data or 'password' not in data:
        return jsonify({"message": "Missing administrator fields."}), 400
    name = data['name']
    username = data['username']
    password = data['password']
    try:
        Start_up.Start_up().Add_admin(name, username, password)
        return jsonify({"message": f"{name} has been added successfully!", "status": "success"}), 200
    except Exception as e:
        return jsonify({"message": f"An error occurred: {str(e)}", "status": "error"}), 500

@app.route('/add-room', methods=['POST'])
def add_room():
    data = request.get_json()
    if not data or 'room_name' not in data or 'camera_link' not in data:
        return jsonify({"message": "Missing administrator fields."}), 400
    name = data['room_name']
    camera = data['camera_link']
    try:
        Start_up.Start_up().Add_room(name, camera)
        return jsonify({"message": f"{name} has been added successfully!", "status": "success"}), 200
    except Exception as e:
        return jsonify({"message": f"An error occurred: {str(e)}", "status": "error"}), 500


@app.route('/change_known_facses', methods=['POST'])
def change_known_facses():
    data = request.get_json()
    if not data or 'directory_path' not in data :
        return jsonify({"message": "Missing administrator fields."}), 400
    dir = data['directory_path']
    try:
        Start_up.Start_up().Change_known_facses(dir)
        return jsonify({"message": f"{dir} has been set successfully!", "status": "success"}), 200
    except Exception as e:
        return jsonify({"message": f"An error occurred: {str(e)}", "status": "error"}), 500

@app.route('/set_encryption_key_directory', methods=['POST'])
def set_encryption_key_directory():
    data = request.get_json()
    if not data or 'encryption_directory' not in data :
        return jsonify({"message": "Missing administrator fields."}), 400
    dir = data['encryption_directory']
    try:
        Start_up.Start_up().Change_key_location(dir)
        return jsonify({"message": f"{dir} has been set successfully!", "status": "success"}), 200
    except Exception as e:
        return jsonify({"message": f"An error occurred: {str(e)}", "status": "error"}), 500



@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    user = check_user_credentials(username, password)

    if user:
        session['loggedInViaForm'] = 'true'

        return "redirect_to_dashboard"
    else:
        return "Invalid username or password"

@app.route('/dashboard')
def dashboard():
    try:
        print("attempting to get loggedInViaForm from session")
        logged_in = session.get('loggedInViaForm')  # Get the value from the session
        print(f"loggedInViaForm value: {logged_in}")
        if logged_in == 'true':
            print("rendering AdminUi.html with valid session")
            #session.pop('loggedInViaForm', None)  # Clear the session variable
            rooms = get_rooms()
            return render_template('AdminUi.html', rooms=rooms)
        else:
            print("redirecting to login due to missing or invalid session")
            return redirect('/')  # Redirect back to the login page
    except Exception as e:
        print(f"Error in dashboard: {e}")
        return "Error occurred while rendering dashboard."

@app.route('/video_feed')
def video_feed():
    camera_url = request.args.get('camera_url', '0')
    login = video_feed_for_rooms()
    return login.initiate_Video_feed(camera_url)

@app.route('/Start_recognition_model', methods=['GET'])
def Start_recognition_model():
    login = Recognition_model
    Create_sessions()
    if Recognition_model.IsSystemActive:
        print("System Already Active")
        return make_response("", 204)
    else:
        Recognition_model.IsSystemActive = True
    conn = sqlite3.connect(resource_path('Local_DB'))
    listOfRoomsCams = conn.execute('SELECT Room_cam FROM rooms').fetchall()
    conn.close()

    for i in listOfRoomsCams:
        if not Recognition_model.IsSystemActive:
            return make_response("", 204)
        login.Recognition_model().initiate_recognition_model(i[0])

    Set_System_Inactive()
    return make_response("", 204)

@app.route('/Set_System_Active', methods=['GET'])# so far not needed but i will keep just in case!
def Set_System_Active():
    Recognition_model.Set_System_Active()
    return make_response("", 204)

@app.route('/Set_System_Inactive', methods=['GET'])
def Set_System_Inactive():
    Recognition_model.Set_System_Inactive()
    return make_response("", 204)

@app.route('/recent_students')
def recent_students():
    db_path = resource_path("Local_DB")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
            SELECT name, timestamp
            FROM Recent_recognitions
            ORDER BY id DESC
            LIMIT 4
        """)
    data = cursor.fetchall()
    conn.close()
    return jsonify([{"name": row[0], "timestamp": row[1]} for row in data])


def Create_sessions():
    current_date_obj = datetime.date.today()
    full_day_name = current_date_obj.strftime("%A")
    date_only_str = current_date_obj.strftime("%Y-%m-%d")
    conn = sqlite3.connect(resource_path('Local_DB'))
    cursor=conn.cursor()
    rooms=cursor.execute('SELECT Room_id FROM rooms').fetchall()
    try:
        Session_id = cursor.execute('SELECT Session_id FROM Attendance_sessions'
                                    ' WHERE Session_date = ?', (date_only_str,)).fetchall()[0][0]
    except:
        print("new session created!")
        for i in rooms:
            cursor.execute('INSERT INTO Attendance_sessions (Room_id, Session_date, day_of_week) '
                           'VALUES (?, ?, ?);', (i[0], date_only_str, full_day_name))
            conn.commit()
        conn.close()
        return None
    print("Recording to today's session")
    conn.close()


def get_rooms():
    conn = sqlite3.connect(resource_path('Local_DB'))
    rooms = conn.execute('SELECT Room_name ,Room_cam FROM rooms').fetchall()
    conn.close()
    return rooms
#  ---
@app.route('/add-student', methods=['POST'])
def add_student():
    student_image = request.files.get('student_image')
    # student_id = request.form.get('student_id')
    if not student_image or student_image.filename == '':
        return "Student image not selected !"

    base_name, ext = os.path.splitext(student_image.filename)
    try:
        student_name, student_college_id = base_name.rsplit('_', 1)
        student_college_id_int = int(student_college_id)
    except ValueError:
        return "Image name  should be like Name_ID."

    try:
        with open('static/Known_faces.json', 'r') as f:
            image_save_dir = f.read().strip()
            if not image_save_dir:
                return "No valid path found in Know_faces.json."
    except Exception as e:
        return f"Error loading JSON path: {str(e)}"

    save_dir = image_save_dir if image_save_dir else 'known_faces'
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, student_image.filename)
    student_image.save(save_path)


    image = face_recognition.load_image_file(save_path)
    encodings = face_recognition.face_encodings(image)
    if not encodings:
        os.remove(save_path)
        return "no faces detected"

    encoding = encodings[0]
    KEY_FILE = ""
    with open(resource_path("static/Key.json"), "r", newline="") as jsonfile:
        KEY_FILE = jsonfile.readline()
    jsonfile.close()
    with open(KEY_FILE, "rb") as key_file:
        ENCRYPTION_KEY = key_file.read()
    cipher_suite = Fernet(ENCRYPTION_KEY)

    encoding_json = json.dumps(encoding.tolist())
    encrypted_encoding = cipher_suite.encrypt(encoding_json.encode()).decode()
    conn =sqlite3.connect(resource_path('Local_DB'), check_same_thread=False)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO Students (Student_Name, Facial_encoding,Student_College_id) VALUES (?,?,?)",
                       (student_name, encrypted_encoding,student_college_id_int))
        conn.commit()
        s_id = cursor.lastrowid
        print(f"+++Student ID: {s_id}")
    except Exception as e:
        os.remove(save_path)
        print(str(e))
        return f"failed {str(e)}"
    cursor.close()
    conn.close()
    return f"{student_name} added successfully!"

@app.route('/get_student_attendance', methods=['POST'])
def get_student_attendance():
    data = request.get_json()
    student_college_id = data.get("student_id")
    day_of_week = data.get("day_of_week")
    if isinstance(day_of_week, str):
        day_of_week = [day_of_week]
    room_name = data.get("room_name")
    room_name = room_name.upper() if room_name else None
    time_period = data.get("time_period")

    conn = sqlite3.connect(resource_path('Local_DB'))
    counter = AttendanceCounter()
    attendance_data = []

    if student_college_id not in [None, '', '0']:
        result = conn.execute('SELECT Student_id, Student_Name FROM Students WHERE Student_College_id =?',(student_college_id,)).fetchone()
        if result is None:
            conn.close()
            return jsonify({"message": "Student not found"}), 404

        student_id = result[0]
        student_name = result[1]

        attended = counter.get_attendance_count_for_student(student_id, day_of_week, room_name, time_period)
        total_sessions = counter.get_total_sessions(day_of_week, room_name, time_period)
        percentage = counter.get_attendance_percentage(student_id, day_of_week, room_name, time_period)

        attendance_data.append({
                'success': True,
                'college_id': student_college_id,
                'name': student_name,
                'percentage': percentage,
                'attended': attended,
                'total_sessions': total_sessions
        })
    else:
        students = conn.execute('SELECT Student_id, Student_Name, Student_College_id FROM Students').fetchall()
        if not students:
            conn.close()
            return jsonify({"message": "No students found"}), 404

        for student_id, student_name, student_college_id in students:
            attended = counter.get_attendance_count_for_student(student_id, day_of_week, room_name, time_period)
            total_sessions = counter.get_total_sessions(day_of_week, room_name, time_period)
            percentage = counter.get_attendance_percentage(student_id, day_of_week, room_name, time_period)
            attendance_data.append({
                'success': True,
                'college_id': student_college_id,
                'name': student_name,
                'percentage': percentage,
                'attended': attended,
                'total_sessions': total_sessions
            })
    conn.close()
    return jsonify(attendance_data)

@app.route('/export_csv', methods=['POST'])
def export_csv():
        data = request.get_json()
        student_college_id = data.get('student_id')
        day_of_week = data.get('day_of_week')
        if isinstance(day_of_week, str):
            day_of_week = [day_of_week]
        room_name = data.get("room_name")
        room_name = room_name.upper() if room_name else None
        time_period = data.get('time_period')

        conn = sqlite3.connect(resource_path('Local_DB'))
        counter = AttendanceCounter()
        all_records = []

        if student_college_id not in [None, '', '0']:
            result = conn.execute('SELECT Student_id, Student_Name FROM Students WHERE Student_College_id = ?',(student_college_id,)).fetchone()

            if result is None:
                conn.close()
                return jsonify({"message": "Student not found"}), 404

            student_id = result[0]
            student_name = result[1]

            records = counter.get_attendance_records_for_student(student_id, day_of_week, room_name, time_period)
            for log_id, timestamp, room, day in records:
                all_records.append([student_college_id, student_name, room, timestamp, day])

        else:
            students = conn.execute('SELECT Student_id, Student_Name, Student_College_id FROM Students').fetchall()
            if not students:
                conn.close()
                return jsonify({"message": "No students found"}), 404
            for student_id, student_name, student_college_id in students:
                records = counter.get_attendance_records_for_student(student_id, day_of_week, room_name, time_period)
                for log_id, timestamp, room, day in records:
                    all_records.append([student_college_id, student_name, room, timestamp, day])
        conn.close()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Student ID', 'Name', 'Room', '     Timestamp    ', 'Day of Week'])

        for record in all_records:
            writer.writerow(record)

        output.seek(0)

        return send_file(

            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f"attendance_report_{student_college_id or 'all'}_{datetime.date.today().strftime('%Y-%m-%d')}.csv"


        )
@app.route('/export_json', methods=['POST'])
def export_json():
    data = request.get_json()
    student_college_id = data.get('student_id')
    day_of_week = data.get('day_of_week')
    room_name = data.get('room_name')
    room_name = room_name.upper() if room_name else None
    time_period = data.get('time_period')

    conn = sqlite3.connect(resource_path('Local_DB'))
    counter = AttendanceCounter()
    all_student_records = []

    if student_college_id not in [None, '', '0']:
        result = conn.execute('SELECT Student_id, Student_Name FROM Students WHERE Student_College_id = ?', (student_college_id,)).fetchone()
        if not result:
            conn.close()
            return jsonify({"error": "Student not found"}), 404

        student_id = result[0]
        student_name = result[1]
        records = counter.get_attendance_records_for_student(student_id, day_of_week, room_name, time_period)

        for log_id, timestamp, room, day in records:
            all_student_records.append({
                "student_id": student_college_id,
                "name": student_name,
                "room": room,
                "timestamp": timestamp,
                "day": day
        })
    else:
        students = conn.execute('SELECT Student_id, Student_Name, Student_College_id FROM Students').fetchall()
        if not students:
            conn.close()
            return jsonify({"error": "No students found"}), 404
        for student_id, student_name, student_college_id in students:
            records = counter.get_attendance_records_for_student(student_id, day_of_week, room_name, time_period)
            for log_id, timestamp, room, day in records:
                all_student_records.append({
                    "student_id": student_college_id,
                    "name": student_name,
                    "room": room,
                    "timestamp": timestamp,
                    "day": day
                })
    conn.close()
    return jsonify(all_student_records)

@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    Set_System_Inactive()
    return jsonify({'success': True, 'message': 'Logged out'})

@app.route('/dashboard_stats', methods=['GET'])
def dashboard_stats():
    import datetime
    today = datetime.date.today()
    start_of_day = f"{today} 00:00:00"
    end_of_day = f"{today} 23:59:59"

    conn = sqlite3.connect('Local_DB')
    cursor = conn.cursor()

    # Count total students
    cursor.execute("SELECT COUNT(*) FROM Students")
    total_students = cursor.fetchone()[0]

    # Count distinct students who attended today from Attendance_log
    cursor.execute("""
        SELECT COUNT(DISTINCT Student_id)
        FROM Attendance_log
        WHERE timestamp BETWEEN ? AND ?
    """, (start_of_day, end_of_day))
    attendance_today = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "total_students": total_students,
        "attendance_today": attendance_today
    })




if __name__ == '__main__':
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        url = "http://127.0.0.1:5000"
        print(f"Opening browser tab at {url}")
        webbrowser.open_new_tab(url)

    app.run(debug=True)
