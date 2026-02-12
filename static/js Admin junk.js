        const roomList = [
            { id: 'room-101', name: 'Room 101' },
            { id: 'room-102', name: 'Room 102' },
            { id: 'room-103', name: 'Room 103' },
        ];

        const studentList = [
            { id: '20201234', name: 'Alice Smith', facialEncoding: 'base64_encoded_face_1' },
            { id: '20205678', name: 'Bob Johnson', facialEncoding: 'base64_encoded_face_2' },
            { id: '20219012', name: 'Charlie Brown', facialEncoding: 'base64_encoded_face_3' },
        ];

        let attendanceRecords = [];
        let systemStatus = 'Inactive';

        const dashboardRoomList = document.getElementById('room-list');
        const filterRoomDropdown = document.getElementById('filter-room');
        const attendanceTable = document.getElementById('attendance-table');
        const attendanceTableContainer = document.getElementById('attendance-table-container');
        const noRecordsMessage = document.getElementById('no-records-message');
        const startAttendanceButton = document.getElementById('start-attendance-button');
        const stopAttendanceButton = document.getElementById('stop-attendance-button');
        const systemStatusDisplay = document.getElementById('system-status');
        const totalStudentsDisplay = document.getElementById('total-students');
        const attendanceTodayDisplay = document.getElementById('attendance-today');
        const exportCsvButton = document.getElementById('export-csv-button');
        const logoutButton = document.getElementById('logout-button');


        const studentsTableBody = document.querySelector('#students-table tbody');
        const addStudentForm = document.getElementById('add-student-form');
        const newStudentImageInput = document.getElementById('new-student-image');
        const fileNameDisplay = document.querySelector('.file-name');
        const imagePreview = document.getElementById('image-preview');
        const imagePreviewContainer = document.getElementById('image-preview-container');


        function updateSystemStatusDisplay() {
            systemStatusDisplay.textContent = systemStatus;
            systemStatusDisplay.classList.toggle('text-green-400', systemStatus === 'Active');
            systemStatusDisplay.classList.toggle('text-red-400', systemStatus === 'Inactive');
        }

        function updateDashboard() {
            totalStudentsDisplay.textContent = studentList.length;
            attendanceTodayDisplay.textContent = attendanceRecords.filter(record => record.date === new Date().toISOString().split('T')[0]).length;
        }

        function renderRoomList() {
            dashboardRoomList.innerHTML = '';
            filterRoomDropdown.innerHTML = '<option value="">All Rooms</option>';
            roomList.forEach(room => {
                const roomItem = document.createElement('li');
                roomItem.className = 'bg-gray-700 rounded-md py-3 px-4 flex justify-between items-center shadow-md slide-in-left border border-gray-600';
                roomItem.textContent = room.name;
                dashboardRoomList.appendChild(roomItem);

                const dropdownOption = document.createElement('option');
                dropdownOption.value = room.id;
                dropdownOption.textContent = room.name;
                filterRoomDropdown.appendChild(dropdownOption);
            });
        }

        function displayAttendanceRecords() {
            const filteredRecords = filterAttendanceRecords();
            const tableBody = attendanceTable.querySelector('tbody');
            tableBody.innerHTML = '';

            if (filteredRecords.length === 0) {
                attendanceTable.classList.add('hidden');
                noRecordsMessage.classList.remove('hidden');
            } else {
                attendanceTable.classList.remove('hidden');
                noRecordsMessage.classList.add('hidden');
                filteredRecords.forEach(record => {
                    const row = document.createElement('tr');
                    row.className = 'border-b border-gray-700';
                    row.innerHTML = `
                        <td class="px-4 py-3">${record.studentId}</td>
                        <td class="px-4 py-3">${record.studentName}</td>
                        <td class="px-4 py-3">${record.room}</td>
                        <td class="px-4 py-3">${record.timestamp}</td>
                        <td class="px-4 py-3"><span class="${record.status === 'Present' ? 'text-green-400' : 'text-red-400'} font-semibold">${record.status}</span></td>
                    `;
                    tableBody.appendChild(row);
                });
            }
        }

        function filterAttendanceRecords() {
            const filterDate = document.getElementById('filter-date').value;
            const filterRoom = document.getElementById('filter-room').value;
            const filterStudentId = document.getElementById('filter-student').value;

            return attendanceRecords.filter(record => {
                const dateMatch = !filterDate || record.date === filterDate;
                const roomMatch = !filterRoom || record.room === filterRoom;
                const studentIdMatch = !filterStudentId || record.studentId === filterStudentId;
                return dateMatch && roomMatch && studentIdMatch;
            });
        }

        function addAttendanceRecord(studentId, room, status) {
            const student = studentList.find(s => s.id === studentId);
            const studentName = student ? s.name : 'Unknown Student';
            const newRecord = {
                studentId: studentId,
                studentName: studentName,
                room: room,
                timestamp: new Date().toLocaleString(),
                date: new Date().toISOString().split('T')[0],
                status: status
            };
            attendanceRecords.push(newRecord);
            displayAttendanceRecords();
            updateDashboard();
        }

        function startAttendance() {
            if (systemStatus === 'Inactive') {
                systemStatus = 'Active';
            }
        }

        function stopAttendance() {
            if (systemStatus === 'Active') {
                systemStatus = 'Inactive';
                updateSystemStatusDisplay();
                startAttendanceButton.classList.remove('bg-gray-400', 'cursor-not-allowed');
                startAttendanceButton.classList.add('bg-green-600', 'hover:bg-green-700');
                stopAttendanceButton.classList.remove('bg-red-700');
                stopAttendanceButton.classList.add('bg-red-600', 'hover:bg-red-700');
            }
        }

        function exportAttendanceToCsv() {
            const filteredRecords = filterAttendanceRecords();
            if (filteredRecords.length === 0) {
                alert('No attendance records to export.');
                return;
            }

            let csvContent = "Student ID,Name,Room,Timestamp,Status\n";
            filteredRecords.forEach(record => {
                csvContent += `${record.studentId},${record.studentName},${record.room},${record.timestamp},${record.status}\n`;
            });

            const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            const fileName = `attendance_records_${new Date().toISOString().split('T')[0]}.csv`;
            link.setAttribute("href", url);
            link.setAttribute("download", fileName);
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }



        function renderStudentList() {
            studentsTableBody.innerHTML = '';
            studentList.forEach(student => {
                const row = document.createElement('tr');
                row.className = 'border-b border-gray-700';
                row.innerHTML = `
                    <td class="px-4 py-3">${student.id}</td>
                    <td class="px-4 py-3">${student.name}</td>
                    <td class="px-4 py-3">
                        <button class="delete-btn bg-red-500 hover:bg-red-600 text-white font-semibold py-2 px-3 rounded-md focus:outline-none focus:shadow-outline text-sm" onclick="deleteStudent('${student.id}')">Delete</button>
                    </td>
                `;
                studentsTableBody.appendChild(row);
            });
        }

        function deleteStudent(studentId) {
            const studentIndex = studentList.findIndex(student => student.id === studentId);
            if (studentIndex !== -1) {
                studentList.splice(studentIndex, 1);
                renderStudentList();
                updateDashboard();
            }
        }

        function addStudent(event) {
            event.preventDefault();
            const newStudentImage = newStudentImageInput.files[0];


            if (!newStudentImage) {
                alert('Please  select an image.');
                return;
            }

            if (!newStudentImage.type.startsWith('image/jpeg') &&
                !newStudentImage.type.startsWith('image/png') &&
                !newStudentImage.type.startsWith('image/gif')) {
                alert('Invalid file type. Please upload a JPEG, PNG, or GIF image.');
                return;
            }

            const reader = new FileReader();
            reader.onload = function() {
                const base64data = reader.result;
                const newStudent = {
                    id: Math.random().toString(36).substring(2, 9),
                    name: "Unknown Student",
                    facialEncoding: base64data,
                };

                studentList.push(newStudent);
                renderStudentList();
                updateDashboard();

                newStudentImageInput.value = '';
                fileNameDisplay.textContent = 'No file selected';
                imagePreviewContainer.style.display = 'none';
                imagePreview.src = '#';

            };
            reader.onerror = function(error) {
                console.error("Error reading image:", error);
                alert('Error reading image. Please try again.');
                newStudentImageInput.value = '';
                fileNameDisplay.textContent = 'No file selected';
                imagePreviewContainer.style.display = 'none';
                imagePreview.src = '#';
            };

            reader.readAsDataURL(newStudentImage);


        }



        // Initial setup
        renderRoomList();
        renderStudentList();
        updateSystemStatusDisplay();
        updateDashboard();
        displayAttendanceRecords();

        // Event Listeners
        startAttendanceButton.addEventListener('click', startAttendance);
        stopAttendanceButton.addEventListener('click', stopAttendance);
        exportCsvButton.addEventListener('click', exportAttendanceToCsv);
        addStudentForm.addEventListener('submit', addStudent);
        logoutButton.addEventListener('click', () => {
            alert('Logging out...');
        });

        filterDateDropdown.addEventListener('change', displayAttendanceRecords);
        filterRoomDropdown.addEventListener('change', displayAttendanceRecords);
        filterStudentIdInput.addEventListener('input', displayAttendanceRecords);

        newStudentImageInput.addEventListener('change', function() {
            if (this.files && this.files[0]) {
                fileNameDisplay.textContent = this.files[0].name;

                const reader = new FileReader();
                reader.onload = function(e) {
                    imagePreview.src = e.target.result;
                    imagePreviewContainer.style.display = 'block';
                };
                reader.readAsDataURL(this.files[0]);
            } else {
                fileNameDisplay.textContent = 'No file selected';
                imagePreviewContainer.style.display = 'none';
                imagePreview.src = '#';
            }
        });
        document.getElementById('login-form').addEventListener('submit', function(event) {
            event.preventDefault();  // Prevent the default form submission

            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;
            const credentials  = 0;

            // Send the form data to the Flask server via AJAX
            fetch('/login', {
                method: 'POST',
                body: new URLSearchParams({
                    'username': username,
                    'password': password,
                    'credentials': credentials
                }),
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded'
                }
            })
            .then(response => response.text())
            .then(data => {
                if (data === 'redirect_to_dashboard') {
                    credentials =1;
                    window.location.href = '/dashboard'; // Redirect to the dashboard if login is successful
                } else {
                    const errorMessageDiv = document.getElementById('error-message');
                    errorMessageDiv.textContent = data; // Display error message from Flask if login failed
                }
            })
            .catch(error => {
                console.error('Error:', error);
            });
        });