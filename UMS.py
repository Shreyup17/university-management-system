"""
University Course Management System

Designed by - Shreyansh Upadhyay 202369990146,
              Fernando Fernandes 202369990122,
              Pluzhnikov Mark 202369990117

Classs - 2023 Computer Science and Technology
SUbject - Database Course Design 2025
Teacher - 余志文 Yu Zhiwen，陈俊龙 Chen Junlong

"""




import mysql.connector
from mysql.connector import Error
import bcrypt
import os
from dotenv import load_dotenv
from decimal import Decimal, InvalidOperation


# Load environment variables
load_dotenv("universityCourseSystem.env")

def getDbConnection():
    """Establish and return a MySQL database connection"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )
        return connection
    except Error as e:
        print(f"Database connection error: {e}")
        return None

def hashPassword(password: str) -> str:
    hashed_bytes = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    return hashed_bytes.decode('utf-8')   # store as str


def verifyPassword(plain: str, stored_hash) -> bool:
    if stored_hash is None:
        return False
    # If DB returned bytes, use as-is
    if isinstance(stored_hash, bytes):
        hash_bytes = stored_hash
    else:
        # stored_hash is str
        s = str(stored_hash)
        # If someone accidentally stored the repr of bytes like "b'$2b$...'"
        if s.startswith("b'") and s.endswith("'"):
            # strip the leading b' and trailing '
            s = s[2:-1]
        # Now encode to bytes (bcrypt expects bytes)
        hash_bytes = s.encode('utf-8')
    try:
        return bcrypt.checkpw(plain.encode('utf-8'), hash_bytes)
    except ValueError:
        # invalid salt / malformed hash
        return False


#------STUDENT---------------
'''Register New Student'''
def studentRegister(studentId, name, gender, dob, contact, college, major, password):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # Check if student ID already exists
        cursor.execute("SELECT * FROM students WHERE student_id = %s", (studentId,))
        if cursor.fetchone():
            print("Error: Student ID already exists!")
            return False
        # Hash password and insert record
        hashedPw = hashPassword(password)
        query = """
                INSERT INTO students (student_id, name, gender, dob, contact, college, major, password)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) \
                """
        cursor.execute(query, (studentId, name, gender, dob, contact, college, major, hashedPw))
        connection.commit()
        print("Student account registered successfully!")
        return True
    except Error as e:
        print(f"Registration failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()


def studentLogin(studentId, password):
    connection = getDbConnection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM students WHERE student_id = %s", (studentId,))
        student = cursor.fetchone()
        if student and verifyPassword(password, student['password']):
            return student
        else:
            print("Invalid student ID or password!")
            return None
    except Error as e:
        print(f"Login error: {e}")
        return None
    finally:
        cursor.close()
        connection.close()


def viewStudentEnrollments(studentId):
    connection = getDbConnection()
    if not connection:
        return
    cursor = connection.cursor(dictionary=True)
    try:
        query = """
                SELECT c.course_id, \
                       c.course_name, \
                       c.credits, \
                       s.semester, \
                       s.time_slot,
                       e.enrollment_status, \
                       e.final_grade, \
                       e.grade_points
                FROM enrollments e
                         JOIN sections s ON e.section_id = s.section_id
                         JOIN courses c ON s.course_id = c.course_id
                WHERE e.student_id = %s
                ORDER BY s.semester DESC \
                """
        cursor.execute(query, (studentId,))
        enrollments = cursor.fetchall()

        if not enrollments:
            print("You have no course enrollments yet!")
            return
        print("\n=== Your Course Enrollments ===")
        for enr in enrollments:
            print(f"\nCourse ID: {enr['course_id']}")
            print(f"Course Name: {enr['course_name']}")
            print(f"Credits: {enr['credits']}")
            print(f"Semester: {enr['semester']}")
            print(f"Time Slot: {enr['time_slot']}")
            print(f"Status: {enr['enrollment_status']}")
            print(f"Final Grade: {enr['final_grade'] if enr['final_grade'] else 'Not released'}")
            print(f"Grade Points: {enr['grade_points'] if enr['grade_points'] else 'N/A'}")
    except Error as e:
        print(f"Error fetching enrollments: {e}")
    finally:
        cursor.close()
        connection.close()


def exportTranscript(studentId, isAdmin=False, targetStudentId=None):
    connection = getDbConnection()
    if not connection:
        return False
    # Determining the target Student
    exportId = targetStudentId if (isAdmin and targetStudentId) else studentId
    cursor = connection.cursor(dictionary=True)
    try:
        # Fetch student basic info
        cursor.execute("SELECT name, college, major FROM students WHERE student_id = %s", (exportId,))
        studentInfo = cursor.fetchone()
        if not studentInfo:
            print("Student not found!")
            return False

        # Fetch all completed/enrolled courses
        query = """
                SELECT c.course_id, 
                       c.course_name, 
                       c.credits, 
                       c.course_type,
                       s.semester, 
                       e.enrollment_status, 
                       e.final_grade, 
                       e.grade_points
                FROM enrollments e
                         JOIN sections s ON e.section_id = s.section_id
                         JOIN courses c ON s.course_id = c.course_id
                WHERE e.student_id = %s
                ORDER BY s.semester DESC, c.course_id ASC
                """
        cursor.execute(query, (exportId,))
        courses = cursor.fetchall()

        # ---------- Decimal-safe GPA calculation ----------
        totalGradePoints = Decimal('0')
        totalCredits = Decimal('0')
        for course in courses:
            if not course.get('final_grade') or course.get('grade_points') is None:
                continue
            #convert credits and grade_points to Decimal
            try:
                credits_dec = Decimal(str(course.get('credits')))
            except (InvalidOperation, TypeError):
                continue
            try:
                gradepoints_dec = Decimal(str(course.get('grade_points')))
            except (InvalidOperation, TypeError):
                continue

            totalCredits += credits_dec
            totalGradePoints += credits_dec * gradepoints_dec
        if totalCredits > 0:
            overallGpaDecimal = (totalGradePoints / totalCredits).quantize(Decimal('0.00'))
        else:
            overallGpaDecimal = Decimal('0.00')

        overallGpa_str = format(overallGpaDecimal, 'f')  # string like '3.50' or '0.00'
        # ---------- end GPA calculation ----------
        # Generate transcript file
        filename = f"transcript_{exportId}_{studentInfo['name'].replace(' ', '_')}.txt"
        with open(filename, 'w') as f:
            f.write("=== UNIVERSITY ACADEMIC TRANSCRIPT ===\n")
            f.write(f"Student ID: {exportId}\n")
            f.write(f"Student Name: {studentInfo['name']}\n")
            f.write(f"College/Department: {studentInfo['college']}\n")
            f.write(f"Major: {studentInfo['major']}\n")
            f.write(f"Overall GPA: {overallGpa_str}\n\n")
            f.write("=======================================\n")
            f.write(f"{'Course ID':<12}{'Course Name':<30}{'Credits':<8}{'Semester':<12}{'Status':<12}{'Grade':<8}{'Grade Pts':<10}\n")
            f.write("=======================================\n")
            for course in courses:
                grade = course['final_grade'] if course['final_grade'] else "N/A"
                gp_val = course['grade_points']
                if gp_val is None:
                    gpa_display = "N/A"
                else:
                    # format grade points (can be Decimal, float, etc.)
                    try:
                        gpa_display = str(Decimal(str(gp_val)).quantize(Decimal('0.00')))
                    except (InvalidOperation, TypeError):
                        gpa_display = "N/A"

                f.write(
                    f"{course['course_id']:<12}{course['course_name']:<30}{course['credits']:<8}{course['semester']:<12}{course['enrollment_status']:<12}{grade:<8}{gpa_display:<10}\n")
        print(f"Transcript exported successfully to {filename}!")
        return True
    except Error as e:
        print(f"Transcript export failed: {e}")
        return False
    finally:
        cursor.close()
        connection.close()


def checkCourseEligibility(studentId, courseId, sectionId, testMode=False):
    connection = getDbConnection()
    if not connection:
        return False, "Database connection failed"
    cursor = connection.cursor(dictionary=True)
    try:
        # 1. Check prerequisites (unchanged)
        cursor.execute("""
                       SELECT p.prereq_course_id, p.min_grade
                       FROM course_prereqs p
                       WHERE p.course_id = %s
                       """, (courseId,))
        prereqs = cursor.fetchall()
        for prereq in prereqs:
            cursor.execute("""
                           SELECT e.final_grade
                           FROM enrollments e
                                    JOIN sections s ON e.section_id = s.section_id
                           WHERE e.student_id = %s
                             AND s.course_id = %s
                             AND e.enrollment_status = 'Passed'
                           """, (studentId, prereq['prereq_course_id']))
            takenPrereq = cursor.fetchone()
            if not takenPrereq:
                return False, f"Prerequisite not met: Complete {prereq['prereq_course_id']} with min grade {prereq['min_grade']}"
            gradeOrder = ['F', 'D', 'C', 'B', 'A', 'P']
            if gradeOrder.index(takenPrereq['final_grade']) < gradeOrder.index(prereq['min_grade']):
                return False, f"Prerequisite grade insufficient: {prereq['prereq_course_id']} requires {prereq['min_grade']} (you got {takenPrereq['final_grade']})"

        # 2. Check time conflict
        cursor.execute("""
                       SELECT s.time_slot
                       FROM enrollments e
                                JOIN sections s ON e.section_id = s.section_id
                       WHERE e.student_id = %s
                         AND e.enrollment_status = 'Enrolling'
                       """, (studentId,))
        existingSlots = [row['time_slot'] for row in cursor.fetchall()]
        cursor.execute("SELECT time_slot FROM sections WHERE section_id = %s", (sectionId,))
        newSlot = cursor.fetchone()['time_slot']
        if newSlot in existingSlots:
            return False, "Time conflict: This course overlaps with existing enrollments"

        # 3. Check credit load
        if not testMode:
            cursor.execute("""
                           SELECT SUM(c.credits) as total_credits
                           FROM enrollments e
                                    JOIN sections s ON e.section_id = s.section_id
                                    JOIN courses c ON s.course_id = c.course_id
                           WHERE e.student_id = %s
                             AND e.enrollment_status = 'Enrolling'
                           """, (studentId,))
            currentCredits = cursor.fetchone()['total_credits'] or 0
            cursor.execute("SELECT credits FROM courses WHERE course_id = %s", (courseId,))
            newCredits = cursor.fetchone()['credits']
            if (currentCredits + newCredits) < 10 or (currentCredits + newCredits) > 40:
                return False, f"Credit load invalid: Current ({currentCredits}) + new ({newCredits}) must be 10-40"

        # 4. Check section capacity
        cursor.execute("""
                       SELECT current_enrollment, max_capacity
                       FROM sections
                       WHERE section_id = %s
                       """, (sectionId,))
        section = cursor.fetchone()
        if section['current_enrollment'] >= section['max_capacity']:
            return False, "Section is full (max capacity reached)"
        return True, "Eligible for enrollment"
    except Error as e:
        return False, f"Eligibility check failed: {e}"
    finally:
        cursor.close()
        connection.close()


def enrollInCourse(studentId, sectionId, testMode=False):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # Get course ID from section
        cursor.execute("SELECT course_id FROM sections WHERE section_id = %s", (sectionId,))
        courseId = cursor.fetchone()[0]
        # Check eligibility
        isEligible, message = checkCourseEligibility(studentId, courseId, sectionId, testMode)
        if not isEligible:
            print(f"Enrollment failed: {message}")
            return False

        # Rest of the function
        cursor.execute("""
                       SELECT *
                       FROM enrollments
                       WHERE student_id = %s
                         AND section_id = %s
                       """, (studentId, sectionId))
        if cursor.fetchone():
            print("You are already enrolled in this section!")
            return False
        cursor.execute("""
                       INSERT INTO enrollments (student_id, section_id, enrollment_status)
                       VALUES (%s, %s, 'Enrolling')
                       """, (studentId, sectionId))
        cursor.execute("""
                       UPDATE sections
                       SET current_enrollment = current_enrollment + 1
                       WHERE section_id = %s
                       """, (sectionId,))
        connection.commit()
        print("Enrollment successful!")
        return True
    except Error as e:
        print(f"Enrollment error: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def submitRetakeRequest(studentId, sectionId):
    """Requires admin approval"""
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor(dictionary=True)
    try:
        # Check if student already passed the course
        cursor.execute("""
                       SELECT c.course_id, e.enrollment_status
                       FROM enrollments e
                                JOIN sections s ON e.section_id = s.section_id
                                JOIN courses c ON s.course_id = c.course_id
                       WHERE e.student_id = %s
                         AND c.course_id = (SELECT course_id FROM sections WHERE section_id = %s)
                         AND e.enrollment_status = 'Passed'
                       """, (studentId, sectionId))
        passedCourse = cursor.fetchone()
        if not passedCourse:
            print("You cannot request a retake (you have not passed this course)!")
            return False
        # Check for existing retake request
        cursor.execute("""
                       SELECT *
                       FROM enrollments
                       WHERE student_id = %s
                         AND section_id = %s
                         AND is_retake = TRUE
                       """, (studentId, sectionId))
        if cursor.fetchone():
            print("Retake request already submitted for this section!")
            return False
        # Submit request (set is_retake=TRUE, retake_approved=NULL)
        cursor.execute("""
                       INSERT INTO enrollments (student_id, section_id, enrollment_status, is_retake, retake_approved)
                       VALUES (%s, %s, 'Enrolling', TRUE, NULL)
                       """, (studentId, sectionId))
        connection.commit()
        print("Retake request submitted (pending admin approval)!")
        return True
    except Error as e:
        print(f"Retake request failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

#-------INSTRUCTOR FUNCTIONS-------------
def instructorRegister(instructorId, name, department, contact, password):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT * FROM instructors WHERE instructor_id = %s", (instructorId,))
        if cursor.fetchone():
            print("Error: Instructor ID already exists!")
            return False
        hashedPw = hashPassword(password)
        query = """
                INSERT INTO instructors (instructor_id, name, department, contact, password, is_approved)
                VALUES (%s, %s, %s, %s, %s, FALSE) \
                """
        cursor.execute(query, (instructorId, name, department, contact, hashedPw))
        connection.commit()
        print("Instructor account registered (pending admin approval)!")
        return True
    except Error as e:
        print(f"Registration failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()


def instructorLogin(instructorId, password):
    connection = getDbConnection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM instructors WHERE instructor_id = %s", (instructorId,))
        instructor = cursor.fetchone()
        if not instructor:
            print("Invalid instructor ID!")
            return None
        if not verifyPassword(password, instructor['password']):
            print("Invalid password!")
            return None
        if not instructor['is_approved']:
            print("Account not approved by administrator!")
            return None
        return instructor
    except Error as e:
        print(f"Login error: {e}")
        return None
    finally:
        cursor.close()
        connection.close()


def enterCourseGrades(instructorId, sectionId, studentGrades):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # Verify instructor teaches this section
        cursor.execute("""
                       SELECT *
                       FROM sections
                       WHERE section_id = %s
                         AND instructor_id = %s
                       """, (sectionId, instructorId))
        if not cursor.fetchone():
            print("You are not the instructor for this section!")
            return False

        # Grade to GPA mapping
        gradeToGpa = {'A': 4.0, 'B': 3.0, 'C': 2.0, 'D': 1.0, 'F': 0.0, 'P': 0.0}

        for studentId, grade in studentGrades.items():
            if grade not in gradeToGpa:
                print(f"Invalid grade {grade} for student {studentId}")
                continue
            # Update enrollment record
            status = 'Passed' if grade in ['A', 'B', 'C', 'D', 'P'] else 'Failed'
            cursor.execute("""
                           UPDATE enrollments
                           SET final_grade       = %s,
                               grade_points      = %s,
                               enrollment_status = %s
                           WHERE student_id = %s
                             AND section_id = %s
                           """, (grade, gradeToGpa[grade], status, studentId, sectionId))
        connection.commit()
        print("Grades submitted successfully!")
        return True
    except Error as e:
        print(f"Grade entry failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

#-------STATISTICS MODULE------------
def getCoursePassRate(courseId, semester=None): #admin only
    connection = getDbConnection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        query = """
            SELECT 
                COUNT(CASE WHEN e.enrollment_status = 'Passed' THEN 1 END) as passed_count,
                COUNT(*) as total_enrolled
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            WHERE s.course_id = %s
            {semester_filter}
        """.format(semester_filter="AND s.semester = %s" if semester else "")
        params = (courseId, semester) if semester else (courseId,)
        cursor.execute(query, params)
        stats = cursor.fetchone()
        if stats['total_enrolled'] == 0:
            return 0.0
        passRate = (stats['passed_count'] / stats['total_enrolled']) * 100
        return round(passRate, 2)
    except Error as e:
        print(f"Failed to get pass rate: {e}")
        return None
    finally:
        cursor.close()
        connection.close()


def getGpaDistribution():
    connection = getDbConnection()
    if not connection:
        return None

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
                SELECT CASE \
                           WHEN gpa >= 3.5 THEN '3.5-4.0' \
                           WHEN gpa >= 3.0 THEN '3.0-3.49' \
                           WHEN gpa >= 2.5 THEN '2.5-2.99' \
                           WHEN gpa >= 2.0 THEN '2.0-2.49' \
                           ELSE '<2.0' \
                           END  as gpa_range, \
                       COUNT(*) as student_count
                FROM (SELECT s.student_id, SUM(e.grade_points * c.credits) / SUM(c.credits) as gpa \
                      FROM students s \
                               JOIN enrollments e ON s.student_id = e.student_id \
                               JOIN sections sec ON e.section_id = sec.section_id \
                               JOIN courses c ON sec.course_id = c.course_id \
                      WHERE e.final_grade IS NOT NULL \
                      GROUP BY s.student_id) as student_gpas
                GROUP BY gpa_range
                ORDER BY gpa_range DESC \
                """
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to get GPA distribution: {e}")
        return None
    finally:
        cursor.close()
        connection.close()

def getInstructorSectionStats(instructorId):
    connection = getDbConnection()
    if not connection:
        return None

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
                SELECT s.section_id, \
                       c.course_name, \
                       s.semester, \
                       COUNT(CASE WHEN e.enrollment_status = 'Passed' THEN 1 END) as passed, \
                       COUNT(*)                                                   as total
                FROM sections s
                         JOIN courses c ON s.course_id = c.course_id
                         JOIN enrollments e ON s.section_id = e.section_id
                WHERE s.instructor_id = %s
                GROUP BY s.section_id, c.course_name, s.semester \
                """
        cursor.execute(query, (instructorId,))
        stats = cursor.fetchall()

        # Calculate pass rate for each section
        for section in stats:
            section['pass_rate'] = round((section['passed'] / section['total']) * 100, 2) if section[
                                                                                                 'total'] > 0 else 0.0
        return stats
    except Error as e:
        print(f"Failed to get section stats: {e}")
        return None
    finally:
        cursor.close()
        connection.close()

#-------ADMIN FUNCTIONS-----------
def adminLogin(adminId, password):
    connection = getDbConnection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM admins WHERE admin_id = %s", (adminId,))
        admin = cursor.fetchone()
        if admin and verifyPassword(password, admin['password']):
            return admin
        else:
            print("Invalid admin ID or password!")
            return None
    except Error as e:
        print(f"Login error: {e}")
        return None
    finally:
        cursor.close()
        connection.close()


def generateTestData():
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # 1. Add test department
        cursor.execute(
            "INSERT IGNORE INTO departments (dept_id, dept_name) VALUES ('CSE', 'Computer Science & Engineering')")

        # 2. Add test students
        testStudents = [
            ('S001', 'Alice Smith', 'Female', '2003-05-15', '1234567890', 'CSE', 'Computer Science',
             hashPassword('student123')),
            ('S002', 'Bob Johnson', 'Male', '2002-11-22', '0987654321', 'CSE', 'Software Engineering',
             hashPassword('student123')),
        ]
        cursor.executemany("""
                           INSERT
                           IGNORE INTO students (student_id, name, gender, dob, contact, college, major, password)
            VALUES (
                           %s,
                           %s,
                           %s,
                           %s,
                           %s,
                           %s,
                           %s,
                           %s
                           )
                           """, testStudents)

        # 3. Add test instructor
        cursor.execute("""
                       INSERT
                       IGNORE INTO instructors (instructor_id, name, department, contact, password, is_approved)
            VALUES ('I001', 'Dr. Lee', 'CSE', '1122334455',
                       %s,
                       TRUE
                       )
                       """, (hashPassword('instructor123'),))

        # 4. Add test courses
        testCourses = [
            ('CS101', 'Intro to Programming', 3, 'CSE', 'General Required'),
            ('CS201', 'Data Structures', 4, 'CSE', 'Major Required'),
            ('CS301', 'Algorithms', 4, 'CSE', 'Major Required'),
        ]
        cursor.executemany("""
                           INSERT
                           IGNORE INTO courses (course_id, course_name, credits, dept_id, course_type)
            VALUES (
                           %s,
                           %s,
                           %s,
                           %s,
                           %s
                           )
                           """, testCourses)

        # 5. Add course prereqs
        cursor.execute("INSERT IGNORE INTO course_prereqs VALUES ('CS201', 'CS101', 'C')")
        cursor.execute("INSERT IGNORE INTO course_prereqs VALUES ('CS301', 'CS201', 'B')")

        # 6. Add test sections
        testSections = [
            ('CS101-F2025', 'CS101', 'Fall 2025', 'I001', 10, 'Mon/Wed 10:00-11:30', 1),  # Not full
            ('CS201-F2025', 'CS201', 'Fall 2025', 'I001', 10, 'Tue/Thu 10:00-11:30', 1),  # No time conflict
            ('CS301-F2025', 'CS301', 'Fall 2025', 'I001', 10, 'Wed/Fri 14:00-15:30', 0),
        ]
        cursor.executemany("""
                           INSERT
                           IGNORE INTO sections (section_id, course_id, semester, instructor_id, max_capacity, time_slot, current_enrollment)
            VALUES (
                           %s,
                           %s,
                           %s,
                           %s,
                           %s,
                           %s,
                           %s
                           )
                           """, testSections)

        # 7. ADD BASELINE CREDITS (3 enrollments of CS101 = 9 credits)
        cursor.execute("""
                       INSERT
                       IGNORE INTO enrollments (student_id, section_id, enrollment_status, final_grade, grade_points)
            VALUES 
            ('S001', 'CS101-F2025', 'Passed', 'A', 4.0),
            ('S001', 'CS101-F2025', 'Enrolling', NULL, NULL),  # Dummy enrollment for credits
            ('S001', 'CS101-F2025', 'Enrolling', NULL, NULL)   # Total: 3*3=9 credits
                       """)

        connection.commit()
        print("Test data generated (includes baseline credits for enrollment)!")
        return True
    except Error as e:
        print(f"Test data generation failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def approveInstructor(instructorId):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("""
                       UPDATE instructors
                       SET is_approved = TRUE
                       WHERE instructor_id = %s
                       """, (instructorId,))
        if cursor.rowcount == 0:
            print("Instructor ID not found!")
            return False

        connection.commit()
        print("Instructor account approved successfully!")
        return True
    except Error as e:
        print(f"Approval failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def addCourse(courseId, courseName, credits, deptId, courseType):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("""
                       INSERT INTO courses (course_id, course_name, credits, dept_id, course_type)
                       VALUES (%s, %s, %s, %s, %s)
                       """, (courseId, courseName, credits, deptId, courseType))
        connection.commit()
        print("Course added successfully!")
        return True
    except Error as e:
        print(f"Course creation failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()


def setCoursePrereq(courseId, prereqCourseId, minGrade):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("""
                       INSERT INTO course_prereqs (course_id, prereq_course_id, min_grade)
                       VALUES (%s, %s, %s)
                       """, (courseId, prereqCourseId, minGrade))
        connection.commit()
        print("Course prerequisite set successfully!")
        return True
    except Error as e:
        print(f"Prerequisite setup failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def approveRetakeRequest(studentId, sectionId, approve=True):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("""
                       UPDATE enrollments
                       SET retake_approved = %s
                       WHERE student_id = %s
                         AND section_id = %s
                         AND is_retake = TRUE
                         AND retake_approved IS NULL
                       """, (approve, studentId, sectionId))

        if cursor.rowcount == 0:
            print("No pending retake request found for this student/section!")
            return False

        connection.commit()
        action = "approved" if approve else "rejected"
        print(f"Retake request {action} successfully!")
        return True
    except Error as e:
        print(f"Retake approval failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def viewPendingRetakeRequests():
    connection = getDbConnection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        query = """
                SELECT e.student_id, s.name as student_name, e.section_id, c.course_name, sec.semester
                FROM enrollments e
                         JOIN students s ON e.student_id = s.student_id
                         JOIN sections sec ON e.section_id = sec.section_id
                         JOIN courses c ON sec.course_id = c.course_id
                WHERE e.is_retake = TRUE \
                  AND e.retake_approved IS NULL \
                """
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to fetch retake requests: {e}")
        return None
    finally:
        cursor.close()
        connection.close()

def addDepartment(deptId, deptName, deptHead):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO departments VALUES (%s, %s, %s)", (deptId, deptName, deptHead))
        connection.commit()
        print("Department added successfully!")
        return True
    except Error as e:
        print(f"Add department failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def updateStudentEnrollmentStatus(studentId, newStatus):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # Extend students table with enrollment_status first (run this SQL once: ALTER TABLE students ADD COLUMN enrollment_status VARCHAR(20) DEFAULT 'Active')
        cursor.execute("UPDATE students SET enrollment_status = %s WHERE student_id = %s", (newStatus, studentId))
        connection.commit()
        print("Student enrollment status updated!")
        return True
    except Error as e:
        print(f"Update failed: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def getStudentTotalCredits(studentId):
    connection = getDbConnection()
    if not connection:
        return 0
    cursor = connection.cursor(dictionary=True)
    try:
        # 1. Get course credits (passed courses)
        cursor.execute("""
            SELECT SUM(c.credits) as course_credits
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            JOIN courses c ON s.course_id = c.course_id
            WHERE e.student_id = %s AND e.enrollment_status = 'Passed'
        """, (studentId,))
        courseCredits = cursor.fetchone()['course_credits'] or 0

        # 2. Get transfer credits
        cursor.execute("""
            SELECT transfer_credits
            FROM students
            WHERE student_id = %s
        """, (studentId,))
        transferCredits = cursor.fetchone()['transfer_credits'] or 0

        # Total credits = course credits + transfer credits
        totalCredits = courseCredits + transferCredits
        return totalCredits

    except Error as e:
        print(f"Failed to calculate credits: {e}")
        return 0
    finally:
        cursor.close()
        connection.close()

def setStudentCurrentCredits(studentId, targetCredits):
    connection = getDbConnection()
    if not connection:
        return False
    # Use a dict cursor so fetchone() returns a dict (keys by column names)
    cursor = connection.cursor(dictionary=True)
    try:
        # 1. Check if student exists
        cursor.execute("SELECT * FROM students WHERE student_id = %s", (studentId,))
        if not cursor.fetchone():
            print("Error: Student ID not found!")
            return False

        # 2. Get dummy course credits (use a small existing course like 'CS101')
        cursor.execute("SELECT course_id, credits FROM courses WHERE course_id = %s", ('CS101',))
        dummyCourse = cursor.fetchone()
        if not dummyCourse:
            print("Error: Dummy course CS101 not found (run generateTestData() first)!")
            return False

        dummyCredits = int(dummyCourse['credits'])
        if dummyCredits <= 0:
            print("Error: Dummy course has non-positive credits.")
            return False

        # Compute how many full dummy enrollments we need
        neededEnrollments = targetCredits // dummyCredits
        remainder = targetCredits % dummyCredits
        if remainder != 0:
            print("Warning: targetCredits is not a multiple of dummy course credits; final credits will be floored.")

        # 3. Create separate dummy sections and enroll once in each
        for i in range(1, neededEnrollments + 1):
            dummySectionId = f"CS101-TEST-{i}"
            # Create dummy section if not exists
            cursor.execute("""
                INSERT IGNORE INTO sections
                  (section_id, course_id, semester, instructor_id, max_capacity, time_slot, current_enrollment)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (dummySectionId, dummyCourse['course_id'], 'Test Term', 'I001', 100, f'Fri 09:00-10:0{i}', 0))
            # Enroll the student (unique pair will be new because section_id differs each iteration)
            cursor.execute("""
                INSERT IGNORE INTO enrollments (student_id, section_id, enrollment_status)
                VALUES (%s, %s, 'Enrolling')
            """, (studentId, dummySectionId))

        connection.commit()
        print(f"Success! Student {studentId} now has ~{neededEnrollments * dummyCredits} current credits (dummy enrollments).")
        return True

    except Exception as e:
        print(f"Failed to set student credits: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def updateStudentTransferCredits(studentId, newTransferCredits):
    connection = getDbConnection()
    if not connection:
        return False

    cursor = connection.cursor()
    try:
        # Validate: Transfer credits can't be negative
        if newTransferCredits < 0:
            print("Error: Transfer credits cannot be negative!")
            return False

        # SQL Query to update transfer credits (direct student column update)
        cursor.execute("""
            UPDATE students
            SET transfer_credits = %s
            WHERE student_id = %s
        """, (newTransferCredits, studentId))

        if cursor.rowcount == 0:
            print(f"Error: Student ID '{studentId}' not found!")
            return False

        connection.commit()
        print(f"Success! Student {studentId} has {newTransferCredits} transfer credits.")
        return True

    except Error as e:
        print(f"Failed to update transfer credits: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

def updateCourseCredits(courseId, newCredits):
    connection = getDbConnection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # Validate: Credits must be a positive number
        if newCredits <= 0:
            print("Error: Credits must be greater than 0!")
            return False

        # SQL Query to update course credits (core change)
        cursor.execute("""
            UPDATE courses
            SET credits = %s
            WHERE course_id = %s
        """, (newCredits, courseId))

        # Check if the course exists
        if cursor.rowcount == 0:
            print(f"Error: Course ID '{courseId}' not found!")
            return False
        connection.commit()
        print(f"Success! Course {courseId} updated to {newCredits} credits.")
        return True

    except Error as e:
        print(f"Failed to update course credits: {e}")
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()

#----MAIN CONSOLE INTERFACE
def main():
    print("=== University Course Registration and Grade Management System ===")
    while True:
        print("\nSelect Role:")
        print("1. Student")
        print("2. Instructor")
        print("3. Academic Administrator")
        print("4. Exit")

        choice = input("Enter your choice (1-4): ")
        if choice == '1':
            studentMenu()
        elif choice == '2':
            instructorMenu()
        elif choice == '3':
            adminMenu()
        elif choice == '4':
            print("Exiting system...")
            break
        else:
            print("Invalid choice! Please enter 1-4.")


def studentMenu():
    print("\n=== Student Menu ===")
    print("1. Register Account")
    print("2. Login")
    choice = input("Enter choice (1-2): ")

    if choice == '1':
        studentId = input("Enter student ID: ")
        name = input("Enter full name: ")
        gender = input("Enter gender (Male/Female/Other): ")
        dob = input("Enter date of birth (YYYY-MM-DD): ")
        contact = input("Enter contact number: ")
        college = input("Enter college/department ID: ")
        major = input("Enter major: ")
        password = input("Enter password: ")
        studentRegister(studentId, name, gender, dob, contact, college, major, password)

    elif choice == '2':
        studentId = input("Enter student ID: ")
        password = input("Enter password: ")
        student = studentLogin(studentId, password)
        if student:
            while True:
                print("\n=== Student Dashboard ===")
                print("1. View Enrollments")
                print("2. Enroll in Course")
                print("3. Update Contact Info")
                print("4. Export Transcript")
                print("5. Submit Retake Request")
                print("6. LogOut")
                subChoice = input("Enter choice (1-5): ")

                if subChoice == '1':
                    viewStudentEnrollments(student['student_id'])
                elif subChoice == '2':
                    sectionId = input("Enter section ID to enroll: ")
                    courseId = input("Enter corresponding course ID: ")
                    enrollInCourse(student['student_id'], sectionId)
                elif subChoice == '3':
                    newContact = input("Enter new contact number: ")
                    updateStudentContact(student['student_id'], newContact)
                elif subChoice == '4':
                    exportTranscript(student['student_id'])
                elif subChoice == '5':
                    sectionId = input("Enter section ID for retake: ")
                    submitRetakeRequest(student['student_id'], sectionId)
                elif subChoice == '6':
                    print("Logged out successfully!")
                    break
                else:
                    print("Invalid choice!")


def instructorMenu():
    print("\n=== Instructor Menu ===")
    print("1. Register Account")
    print("2. Login")
    choice = input("Enter choice (1-2): ")
    if choice == '1':
        instructorId = input("Enter instructor ID: ")
        name = input("Enter full name: ")
        department = input("Enter department ID: ")
        contact = input("Enter contact number: ")
        password = input("Enter password: ")
        instructorRegister(instructorId, name, department, contact, password)
    elif choice == '2':
        instructorId = input("Enter instructor ID: ")
        password = input("Enter password: ")
        instructor = instructorLogin(instructorId, password)
        if instructor:
            while True:
                print("\n=== Instructor Dashboard ===")
                print("1. View Taught Sections")
                print("2. Enter Course Grades")
                print("3. Update Contact Info")
                print("4. Instructor Section Stats")
                print("5. Logout")
                subChoice = input("Enter choice (1-5): ")

                if subChoice == '1':
                    viewInstructorSections(instructor['instructor_id'])
                elif subChoice == '2':
                    sectionId = input("Enter section ID to enter grades: ")
                    # Sample input: student_id1:A,student_id2:B
                    gradeInput = input("Enter student grades (format: id1:grade,id2:grade): ")
                    studentGrades = {pair.split(':')[0]: pair.split(':')[1] for pair in gradeInput.split(',')}
                    enterCourseGrades(instructor['instructor_id'], sectionId, studentGrades)
                elif subChoice == '3':
                    newContact = input("Enter new contact number: ")
                    updateInstructorContact(instructor['instructor_id'], newContact)
                elif subChoice == '4':
                    stats = getInstructorSectionStats(instructor['instructor_id'])
                    if stats:
                        print("\n=== Your Section Pass Rates ===")
                        for sec in stats:
                            print(
                                f"Section: {sec['section_id']} | Course: {sec['course_name']} | Semester: {sec['semester']} | Pass Rate: {sec['pass_rate']}%")
                elif subChoice == '5':
                    print("Logged out successfully!")
                    break
                else:
                    print("Invalid choice!")


def adminMenu():
    print("\n=== Admin Menu ===")
    adminId = input("Enter admin ID: ")
    password = input("Enter password: ")
    admin = adminLogin(adminId, password)
    if admin:
        while True:
            print("\n=== Admin Dashboard ===")
            print("1. Approve Instructor Accounts")
            print("2. Add New Course")
            print("3. Set Course Prerequisite")
            print("4. Export Student Transcript")
            print("5. Grade Statistics Menu")
            print("6. View Retake Requests")
            print("7. Generate test data")
            print("8. Base Data Management")
            print("9. Update Student Transfer Credits ")
            print("10. Update Course Credits")
            print("11. Set Student Credits")
            print("12. Logout")
            subChoice = input("Enter choice (1-12): ")
            if subChoice == '1':
                instructorId = input("Enter instructor ID to approve: ")
                approveInstructor(instructorId)
            elif subChoice == '2':
                courseId = input("Enter course ID: ")
                courseName = input("Enter course name: ")
                credits = int(input("Enter credit value: "))
                deptId = input("Enter department ID: ")
                courseType = input("Enter course type (General Required/Major Required/etc.): ")
                addCourse(courseId, courseName, credits, deptId, courseType)
            elif subChoice == '3':
                courseId = input("Enter course ID: ")
                prereqId = input("Enter prerequisite course ID: ")
                minGrade = input("Enter minimum required grade (A/B/C/D/P): ")
                setCoursePrereq(courseId, prereqId, minGrade)
            elif subChoice == '4':
                targetStudentId = input("Enter student ID to export transcript for: ")
                exportTranscript(admin['admin_id'], isAdmin=True, targetStudentId=targetStudentId)
            elif subChoice == '5':
                print("\n=== Grade Statistics Menu ===")
                print("1. Course Pass Rate")
                print("2. University GPA Distribution")
                statChoice = input("Enter choice (1-2): ")
                if statChoice == '1':
                    courseId = input("Enter course ID: ")
                    semester = input("Enter semester (leave blank for all): ")
                    passRate = getCoursePassRate(courseId, semester if semester else None)
                    print(f"Pass rate for {courseId}: {passRate}%")
                elif statChoice == '2':
                    gpaDist = getGpaDistribution()
                    if gpaDist:
                        print("\n=== GPA Distribution ===")
                        for rangeData in gpaDist:
                            print(f"GPA Range {rangeData['gpa_range']}: {rangeData['student_count']} students")
            elif subChoice == '6':
                requests = viewPendingRetakeRequests()
                if not requests:
                    print("No pending retake requests!")
                    continue
                print("\n=== Pending Retake Requests ===")
                for req in requests:
                    print(
                        f"Student ID: {req['student_id']} | Name: {req['student_name']} | Course: {req['course_name']} | Section: {req['section_id']} | Semester: {req['semester']}")

                studentId = input("Enter student ID to process: ")
                sectionId = input("Enter section ID to process: ")
                approve = input("Approve request? (y/n): ").lower() == 'y'
                approveRetakeRequest(studentId, sectionId, approve)
            elif subChoice == '7':
                generateTestData()
            elif subChoice == '8':
                print("\n=== Base Data Management ===")
                print("1. Add Department")
                print("2. Update Student Enrollment Status")
                baseChoice = input("Enter choice (1-2): ")
                if baseChoice == '1':
                    deptId = input("Enter department ID: ")
                    deptName = input("Enter department name: ")
                    deptHead = input("Enter department head name: ")
                    addDepartment(deptId, deptName, deptHead)
                elif baseChoice == '2':
                    studentId = input("Enter student ID: ")
                    newStatus = input("Enter new status (Active/Inactive/Suspended): ")
                    updateStudentEnrollmentStatus(studentId, newStatus)
            elif subChoice == '9':
                studentId = input("Enter Student ID: ")
                newTransferCredits = int(input("Enter new transfer credit value (0 or positive): "))
                updateStudentTransferCredits(studentId, newTransferCredits)
            elif subChoice == '10':
                courseId = input("Enter Course ID to update (e.g., CS101): ")
                newCredits = int(input("Enter new credit value (positive number): "))
                updateCourseCredits(courseId, newCredits)
            elif subChoice == '11':
                studentId = input("Enter Student ID (e.g., S001): ")
                targetCredits = int(input("Enter target current credits (e.g., 10): "))
                setStudentCurrentCredits(studentId, targetCredits)
            elif subChoice == '12':
                print("Logged out successfully!")
                break
            else:
                print("Invalid choice!")

def updateStudentContact(studentId, newContact):
    connection = getDbConnection()
    if not connection:
        return
    cursor = connection.cursor()
    try:
        cursor.execute("UPDATE students SET contact = %s WHERE student_id = %s", (newContact, studentId))
        connection.commit()
        print("Contact info updated!")
    except Error as e:
        print(f"Update failed: {e}")
    finally:
        cursor.close()
        connection.close()

def updateInstructorContact(instructorId, newContact):
    connection = getDbConnection()
    if not connection:
        return
    cursor = connection.cursor()
    try:
        cursor.execute("UPDATE instructors SET contact = %s WHERE instructor_id = %s", (newContact, instructorId))
        connection.commit()
        print("Contact info updated!")
    except Error as e:
        print(f"Update failed: {e}")
    finally:
        cursor.close()
        connection.close()

def viewInstructorSections(instructorId):
    connection = getDbConnection()
    if not connection:
        return
    cursor = connection.cursor(dictionary=True)
    try:
        query = """
                SELECT s.section_id, c.course_name, s.semester, s.time_slot, s.current_enrollment, s.max_capacity
                FROM sections s
                         JOIN courses c ON s.course_id = c.course_id
                WHERE s.instructor_id = %s \
                """
        cursor.execute(query, (instructorId,))
        sections = cursor.fetchall()
        if not sections:
            print("You are not assigned to any sections!")
            return
        print("\n=== Your Taught Sections ===")
        for sec in sections:
            print(f"\nSection ID: {sec['section_id']}")
            print(f"Course: {sec['course_name']}")
            print(f"Semester: {sec['semester']}")
            print(f"Time Slot: {sec['time_slot']}")
            print(f"Enrollment: {sec['current_enrollment']}/{sec['max_capacity']}")
    except Error as e:
        print(f"Error fetching sections: {e}")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()