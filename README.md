UNIVERSITY COURSE REGISTRATION AND GRADE MANAGEMENT SYSTEM

A database design project focused on managing university students, courses, course sections, enrollments, prerequisites, and academic results.
Overview
The University Course Registration and Grade Management System is designed to centralize academic records and support common university registration and grade-management workflows. It models the relationships between students, instructors, courses, course sections, semesters, and enrollment records, while defining rules to help maintain accurate and consistent data.

The project explores the database lifecycle, including requirements analysis, data modeling, relational schema design, SQL development, integrity constraints, transaction handling, indexing, query optimization, and application integration.
Key Features and Specialities
- Student records: Maintain student identifiers, personal details, contact information, college, and major.
- Course and section management: Store course names, credits, departments, course types, semesters, instructors, and section capacities.
- Enrollment management: Record student registrations and statuses such as enrolling, dropped, passed, and failed.
- Prerequisite validation: Represent course prerequisites and minimum required passing grades.
- Timetable conflict checks: Detect conflicts between a student's selected course time slots and, where implemented, instructor teaching schedules.
- Credit-load validation: Enforce the specified term credit-load range before timetable creation or export.
- Retake handling: Support retake requests for previously passed courses, subject to academic administrator approval.
- Grade and GPA management: Store final grades and grade points, support grade lookup, and calculate or display academic results.
- Academic statistics: Support reporting such as course pass rates and GPA distributions.
- Role-based responsibilities: Define different permissions and workflows for students, instructors, and academic administrators.
- Testing with edge cases: Use sample data to test scenarios such as schedule conflicts, unmet prerequisites, capacity limits, and insufficient prerequisite grades.
Note: The project specification describes the intended system requirements. Update this README to distinguish implemented features from planned or partially implemented features before publishing the repository.

Database Concepts Demonstrated
- Relational data modeling and entity relationships
- Primary keys and foreign-key relationships
- Integrity constraints and validation rules
- Normalized schema design
- SQL CREATE, SELECT, INSERT, UPDATE, and related operations
- Multi-table queries and joins
- Transactions and concurrency considerations
- Indexing and query optimization
- Test-data generation and edge-case validation
Main Data Entities
The design is expected to represent entities such as:
Entity	-Purpose
Student -	Stores student records
Instructor - Stores instructor details and department affiliation
Department -Represents academic departments
Course - Stores course information, credits, and course type
Section - Represents a course offering for a semester, including instructor and capacity
Semester - Represents academic terms
Enrollment - Connects students with sections and stores enrollment status and results
CoursePrereq - Records prerequisite relationships and minimum passing requirements


Actual table names and fields may differ depending on the implemented schema.
User Roles
Student
- Register an account, subject to the system's account rules.
- View personal enrollments and completed-course grades.
- Update contact information and modify selected courses.
- Submit course registration and retake requests.
- Cannot modify official grade records.
Instructor
- Register an account subject to administrator approval.
- Update personal information.
- Enter or maintain final grades for courses they teach.
- Cannot change their affiliated department.
Academic Administrator
- Maintain core academic data, including departments, courses, semesters, and instructor affiliations.
- Approve account registrations.
- Set course capacities and prerequisite requirements.
- Manage enrollment status and approve eligible retake requests.
Business Rules
The system specification includes the following rules:
1. Each student, instructor, and course has a unique identifier.
2. A course section is associated with a semester and an instructor and has a maximum enrollment capacity.
3. A student cannot enroll in a course when its time slot conflicts with another selected course.
4. A timetable cannot be created or exported when the planned term load is below 10 credits or above 40 credits.
5. Enrollment is rejected when required prerequisites have not been completed or the recorded grade does not meet the minimum requirement.
6. Retaking a course that the student has already passed requires academic administrator approval.
7. Students cannot change official grade records.
8. An instructor cannot be assigned to teach multiple courses at the same time.
These rules should be enforced by the application, database constraints, transactions, or a suitable combination of these mechanisms.
Technology Stack
The assignment specification permits several database and programming-language options. Fill in the exact technologies used in this repository:
- Database: [MySQL / SQL Server / Oracle / SQLite / other]
- Programming language: [Python / Java / PHP / other]
- Application interface: [CLI / web application / desktop application / other]
- Supporting tools: [e.g., Git, GitHub, IDE, database client]
Do not list a technology as part of the implemented stack unless the project actually uses it.
Project Structure
The exact structure depends on the files in this repository. A possible layout is:
.
├── README.md
├── database/
│   ├── schema.sql
│   ├── sample_data.sql
│   └── queries.sql
├── src/
│   └── ...
├── docs/
│   ├── database_design.md
│   └── er_diagram.png
└── tests/
    └── ...
Adjust this example to match the actual repository. Remove sections for files or folders that do not exist.
Setup and Usage
Setup instructions depend on the selected database and application implementation. Before publishing, document:
1. Prerequisites and required software.
2. How to create the database.
3. How to execute the schema and sample-data scripts.
4. How to configure database connection settings.
5. How to run the application.
6. How to execute tests or example queries.
Security: Do not commit database passwords, API keys, or other secrets. Use environment variables or a local configuration file excluded from version control.
Testing
Testing should cover both normal workflows and invalid cases, including:
- Successful registration for an eligible course
- Enrollment when a prerequisite is missing or the grade is insufficient
- Student timetable conflicts
- Instructor timetable conflicts
- Course-section capacity limits
- Term credit loads below 10 or above 40 credits
- Retake requests requiring approval
- Grade and GPA queries
- Permission checks for student, instructor, and administrator roles
Only mark a test as passed if it has actually been executed and verified.

Learning Outcomes
This project provides practical experience in translating university requirements into a relational data model, expressing relationships and constraints in SQL, implementing academic business rules, testing edge cases, and considering data integrity, concurrency, and query performance.
Future Improvements
Possible extensions include:
- A web-based interface for each user role
- More comprehensive audit logging for grade changes and administrative actions
- Stronger authentication and authorization
- Automated database tests and integration tests
- Query-performance benchmarks and index comparisons
- Transcript export and degree-plan progress tracking
- More detailed analytics for course outcomes and GPA distributions
Project Status
Status: [ Completed]

Academic Context
Prepared as part of a university database design project. The system requirements cover student and instructor records, course registration, prerequisite rules, grade management, and academic administration.
