import os
import sqlite3
import sys


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class AttendanceCounter:

    def __init__(self, db_path=resource_path('Local_DB')):
        self.db_path = db_path
    def get_attendance_count_for_student(self, student_id, day_of_week=None, room_name=None, time_period=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        query = """
        SELECT *
        FROM Attendance_log
        JOIN Attendance_sessions ON Attendance_log.Session_id = Attendance_sessions.Session_id
        JOIN Rooms ON Attendance_sessions.Room_id = Rooms.Room_id
        WHERE Attendance_log.Student_id = ?
        """
        params = [student_id]

        if day_of_week:
            if isinstance(day_of_week, list):
                query += f" AND Attendance_sessions.day_of_week IN ({','.join(['?'] * len(day_of_week))})"
                params.extend(day_of_week)
            else:
                query += " AND Attendance_sessions.day_of_week = ?"
                params.append(day_of_week)

        if room_name:
            query += " AND Rooms.Room_name = ?"
            params.append(room_name)

        if time_period:
            try:
                start, end = [t.strip() for t in time_period.split('-')]
                query += " AND time(Attendance_log.timestamp) BETWEEN ? AND ?"#
                params.extend([start, end])
            except:
                pass




        cursor.execute(query, params)

        result = cursor.fetchall()
        couning_Datas=[]
        for i in result:
            if i[6] not in couning_Datas:
                couning_Datas.append(i[6])
        conn.close()



        return couning_Datas.__len__() if result else 0



    def get_total_sessions(self, day_of_week=None, room_name=None, time_period=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        query = """
                SELECT COUNT(*)
                FROM Attendance_sessions JOIN Rooms ON Attendance_sessions.Room_id = Rooms.Room_id
                WHERE 1 = 1
                """

        params = []

        if day_of_week:
            if isinstance(day_of_week, list):
                query += f" AND Attendance_sessions.day_of_week IN ({','.join(['?'] * len(day_of_week))})"
                params.extend(day_of_week)
            else:
                query += " AND Attendance_sessions.day_of_week = ?"
                params.append(day_of_week)

        if room_name:
            query += " AND Rooms.Room_name = ?"
            params.append(room_name)

        cursor.execute(query, params)
        result = cursor.fetchone()
        conn.close()

        return result[0] if result else 0

    def get_attendance_percentage(self, student_id, day_of_week=None, room_name=None, time_period=None):
        attended = self.get_attendance_count_for_student(student_id, day_of_week, room_name, time_period)
        total_sessions = self.get_total_sessions(day_of_week, room_name, time_period)
        if total_sessions == 0:
            return 0
        return (attended / total_sessions) * 100

    def get_attendance_records_for_student(self, student_id, day_of_week=None, room_name=None, time_period=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        query = """
                SELECT Attendance_log.Log_id, Attendance_log.timestamp, Rooms.Room_name, Attendance_sessions.day_of_week
                FROM Attendance_log
                         JOIN Attendance_sessions ON Attendance_log.Session_id = Attendance_sessions.Session_id
                         JOIN Rooms ON Attendance_sessions.Room_id = Rooms.Room_id
                WHERE Attendance_log.Student_id = ?
                """
        params = [student_id]

        if day_of_week:
            if isinstance(day_of_week, list):
                query += f" AND Attendance_sessions.day_of_week IN ({','.join(['?'] * len(day_of_week))})"
                params.extend(day_of_week)
            else:
                query += " AND Attendance_sessions.day_of_week = ?"
                params.append(day_of_week)

        if room_name:
            query += " AND Rooms.Room_name = ?"
            params.append(room_name)

        if time_period:
            try:
                start, end = [t.strip() for t in time_period.split('-')]
                query += " AND time(Attendance_log.timestamp) BETWEEN ? AND ?"
                params.extend([start, end])
            except:
                pass

        cursor.execute(query, params)
        records = cursor.fetchall()
        conn.close()
        return records
        # tuple (Log_id, timestamp, Room_name, day_of_week)

    def get_student_name(self, student_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT Student_Name FROM Students WHERE Student_id = ?", (student_id,))
        student = cursor.fetchone()
        conn.close()
        if student:
            return student[0]
        return None