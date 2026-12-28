# Run this file once to create the database with sample data:
#     python init_db.py
# Running it again will delete all data and start fresh.

import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("helpdesk.db")

# Create the tables
with open("schema.sql") as file:
    conn.executescript(file.read())

# Users: (name, email, password, role)
users = [
    ("Admin", "admin@helpdesk.com", "admin123", "admin"),
    ("Priya Sharma", "priya@helpdesk.com", "staff123", "staff"),
    ("Arjun Mehta", "arjun@helpdesk.com", "staff123", "staff"),
    ("Rahul Verma", "rahul@student.com", "student123", "student"),
    ("Sneha Iyer", "sneha@student.com", "student123", "student"),
]

for name, email, password, role in users:
    conn.execute(
        "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (name, email, generate_password_hash(password), role),
    )

categories = ["Class Recording", "Certificate", "Course Access", "Lab Computer", "Student Portal"]

for category in categories:
    conn.execute("INSERT INTO categories (name) VALUES (?)", (category,))

# Tickets: (subject, description, category_id, status, priority, student_id, staff_id)
# User ids: 1 = Admin, 2 = Priya, 3 = Arjun, 4 = Rahul, 5 = Sneha
tickets = [
    ("Python class recording will not open",
     "The recording of the Python class on Monday shows an error when I click play.",
     1, "In Progress", "High", 4, 2),
    ("Need my course completion certificate",
     "I finished the SQL course last week but I have not received my certificate.",
     2, "Open", "Medium", 4, None),
    ("Cannot log in to the student portal",
     "The portal says my password is wrong, even after I reset it.",
     5, "Resolved", "High", 5, 3),
    ("Computer 12 in Lab B is not starting",
     "The computer turns on but the screen stays black.",
     4, "Open", "Low", 5, None),
]

for ticket in tickets:
    conn.execute(
        """INSERT INTO tickets (subject, description, category_id, status, priority, student_id, staff_id)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ticket,
    )

# Comments: (ticket_id, user_id, message)
comments = [
    (1, 2, "Thanks Rahul, I am checking the video file now."),
    (3, 3, "I have reset your account. Please try logging in again."),
    (3, 5, "Thank you, I will try it now."),
]

for comment in comments:
    conn.execute("INSERT INTO comments (ticket_id, user_id, message) VALUES (?, ?, ?)", comment)

conn.commit()
conn.close()

print("Database created: helpdesk.db")
