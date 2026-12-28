# Student Help Desk

A web app where students can ask for help and track their requests.

A student creates a ticket for a problem, like a class recording that will not open. The admin gives the ticket to a staff member. The staff member replies and fixes the problem, and the student closes the ticket.

## Tech stack

- Python
- Flask
- SQLite
- HTML and CSS

## Features

- Students can sign up, log in and create tickets
- Students and staff can reply on a ticket
- Admin can give a ticket to a staff member and set its priority
- Staff can change the status of their tickets
- Students can close a ticket when the problem is fixed
- Filter tickets by status, category and priority
- Dashboard with ticket counts for the admin
- Admin can add and remove staff members

## Roles

**Student** - creates tickets, sees only their own tickets, replies, and closes a ticket when it is fixed.

**Staff** - sees only the tickets given to them, replies, and changes the status.

**Admin** - sees all tickets, gives tickets to staff, sets priority, sees the dashboard, and adds or removes staff.

Students create their own account on the Sign Up page. Staff accounts are added by the admin. The admin account is created by `init_db.py`.

## Ticket status

Open -> In Progress -> Resolved -> Closed

- **Open:** the student created the ticket
- **In Progress:** staff are working on it
- **Resolved:** staff have fixed the problem
- **Closed:** the student agrees it is fixed

## How to run

1. Open a terminal in the project folder.

2. Create and activate a virtual environment:

   ```
   python -m venv venv
   ```

   Windows:
   ```
   venv\Scripts\activate
   ```

   Mac / Linux:
   ```
   source venv/bin/activate
   ```

3. Install Flask:

   ```
   pip install -r requirements.txt
   ```

4. Create the database with sample data:

   ```
   python init_db.py
   ```

5. Run the app:

   ```
   python app.py
   ```

6. Open `http://127.0.0.1:5000` in your browser.

To start again with fresh sample data, run `python init_db.py` again.

## Sample logins

| Role    | Email              | Password   |
|---------|--------------------|------------|
| Admin   | admin@helpdesk.com | admin123   |
| Staff   | priya@helpdesk.com | staff123   |
| Staff   | arjun@helpdesk.com | staff123   |
| Student | rahul@student.com  | student123 |
| Student | sneha@student.com  | student123 |

## Project files

```
student-help-desk/
  app.py              # all the routes and Python code
  init_db.py          # creates the database and sample data
  schema.sql          # SQL for the tables
  requirements.txt    # Python packages
  static/
    style.css         # design of all pages
  templates/          # HTML pages
```

## Database tables

- **users** - id, name, email, password_hash, role
- **categories** - id, name
- **tickets** - id, subject, description, category_id, status, priority, student_id, staff_id, created_at
- **comments** - id, ticket_id, user_id, message, created_at

One student can have many tickets, and one ticket can have many comments.
