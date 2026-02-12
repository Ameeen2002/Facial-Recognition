-- Rooms table
CREATE TABLE Rooms (
    Room_id INT PRIMARY KEY,
    Room_name VARCHAR(100) NOT NULL
);

-- Attendance Sessions table 
CREATE TABLE Attendance_sessions (
    Session_id INT PRIMARY KEY,
    Room_id INT NOT NULL,
    Session_date TIMESTAMP NOT NULL,
    day_of_week VARCHAR(10),
    FOREIGN KEY (Room_id) REFERENCES Rooms(Room_id)
);

-- Admins table
CREATE TABLE Admins (
    Admin_id INT PRIMARY KEY,
    Admin_name VARCHAR(100) NOT NULL,
    User_name VARCHAR(50) NOT NULL UNIQUE,
    User_password VARCHAR(255) NOT NULL  -- Should store hashed passwords in practice
);

-- Students table
CREATE TABLE Students (
    Student_id INT PRIMARY KEY,
     Student_Name VARCHAR(100) NOT NULL,
    Facial_encoding TEXT NOT NULL
);

-- Attendance Log table
CREATE TABLE Attendance_log (
    Log_id INT PRIMARY KEY,
    Session_id INT NOT NULL,
    Student_id INT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    FOREIGN KEY (Session_id) REFERENCES Attendance_sessions(Session_id),
    FOREIGN KEY (Student_id) REFERENCES Students(Student_id)
);
-- Insertion 
INSERT INTO Students 
VALUES 
    (1, 'ameen', 'xfd'),
    (2, 'kamal', 'fdd'),
    (3, 'MOHAMD', 'gfh'),
    (4, 'Robert Downey JRR', 'kjb'),
    (5, 'Susan Downey', 'ase');