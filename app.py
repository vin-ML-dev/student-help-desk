import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

DATABASE = "helpdesk.db"
STATUSES = ["Open", "In Progress", "Resolved", "Closed"]
PRIORITIES = ["Low", "Medium", "High"]

# This query is used in many places, so we write it once.
# LEFT JOIN is used for staff because a new ticket has no staff yet.
TICKET_QUERY = """
    SELECT tickets.*,
           categories.name AS category_name,
           student.name AS student_name,
           staff.name AS staff_name
    FROM tickets
    JOIN categories ON tickets.category_id = categories.id
    JOIN users AS student ON tickets.student_id = student.id
    LEFT JOIN users AS staff ON tickets.staff_id = staff.id
"""


# ---------- Helper functions ----------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # lets us use row["column_name"]
    return conn


def get_role():
    # Returns "student", "staff" or "admin", or None if nobody is logged in
    return session.get("role")


def get_allowed_ticket(conn, ticket_id):
    # Returns the ticket only if the logged-in user is allowed to see it.
    # Admin sees all tickets, a student sees their own, staff see the ones assigned to them.
    ticket = conn.execute(TICKET_QUERY + " WHERE tickets.id = ?", (ticket_id,)).fetchone()

    if ticket is None:
        return None
    if get_role() == "admin":
        return ticket
    if get_role() == "student" and ticket["student_id"] == session["user_id"]:
        return ticket
    if get_role() == "staff" and ticket["staff_id"] == session["user_id"]:
        return ticket
    return None


def create_user(name, email, password, role):
    # Checks the form values and saves the new user.
    # Returns an error message, or None if the user was created.
    if not name or not email or not password:
        return "Please fill in all fields."
    if len(password) < 6:
        return "Password must be at least 6 characters."

    conn = get_db()
    existing_user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()

    if existing_user:
        conn.close()
        return "An account with this email already exists."

    conn.execute(
        "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (name, email, generate_password_hash(password), role),
    )
    conn.commit()
    conn.close()
    return None


# ---------- Login, sign up, logout ----------

@app.route("/")
def home():
    if get_role():
        return redirect(url_for("tickets"))
    return redirect(url_for("login"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        # Only students can sign up. Staff are added by the admin.
        error = create_user(name, email, password, "student")
        if error:
            flash(error, "error")
            return render_template("signup.html")

        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Wrong email or password.", "error")
            return render_template("login.html")

        # Remember the user until they log out
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]
        return redirect(url_for("tickets"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# ---------- Tickets ----------

@app.route("/tickets")
def tickets():
    if not get_role():
        return redirect(url_for("login"))

    # Filter values come from the URL, for example /tickets?status=Open
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    priority = request.args.get("priority", "")

    # "WHERE 1 = 1" is always true. It lets us add each filter with "AND".
    sql = TICKET_QUERY + " WHERE 1 = 1"
    params = []

    if get_role() == "student":
        sql += " AND tickets.student_id = ?"
        params.append(session["user_id"])
    elif get_role() == "staff":
        sql += " AND tickets.staff_id = ?"
        params.append(session["user_id"])

    if status:
        sql += " AND tickets.status = ?"
        params.append(status)
    if category:
        sql += " AND tickets.category_id = ?"
        params.append(category)
    if priority:
        sql += " AND tickets.priority = ?"
        params.append(priority)

    sql += " ORDER BY tickets.id DESC"

    conn = get_db()
    ticket_list = conn.execute(sql, params).fetchall()
    categories = conn.execute("SELECT * FROM categories ORDER BY name").fetchall()
    conn.close()

    return render_template(
        "tickets.html",
        tickets=ticket_list,
        categories=categories,
        statuses=STATUSES,
        priorities=PRIORITIES,
        selected_status=status,
        selected_category=category,
        selected_priority=priority,
    )


@app.route("/tickets/new", methods=["GET", "POST"])
def new_ticket():
    if get_role() != "student":
        return redirect(url_for("tickets"))

    conn = get_db()
    categories = conn.execute("SELECT * FROM categories ORDER BY name").fetchall()
    conn.close()

    if request.method == "POST":
        subject = request.form["subject"].strip()
        description = request.form["description"].strip()
        category_id = request.form.get("category_id", "")

        if not subject or not description or not category_id:
            flash("Please fill in all fields.", "error")
            return render_template("new_ticket.html", categories=categories)

        if len(subject) > 100:
            flash("Subject must be 100 characters or less.", "error")
            return render_template("new_ticket.html", categories=categories)

        conn = get_db()
        cursor = conn.execute(
            "INSERT INTO tickets (subject, description, category_id, student_id) VALUES (?, ?, ?, ?)",
            (subject, description, category_id, session["user_id"]),
        )
        conn.commit()
        ticket_id = cursor.lastrowid
        conn.close()

        flash(f"Ticket TKT-{ticket_id} created.", "success")
        return redirect(url_for("ticket_details", ticket_id=ticket_id))

    return render_template("new_ticket.html", categories=categories)


@app.route("/tickets/<int:ticket_id>")
def ticket_details(ticket_id):
    if not get_role():
        return redirect(url_for("login"))

    conn = get_db()
    ticket = get_allowed_ticket(conn, ticket_id)

    if ticket is None:
        conn.close()
        flash("Ticket not found.", "error")
        return redirect(url_for("tickets"))

    # LEFT JOIN keeps the replies of a staff member who has been removed
    comments = conn.execute(
        """SELECT comments.*, users.name AS user_name, users.role AS user_role
           FROM comments
           LEFT JOIN users ON comments.user_id = users.id
           WHERE comments.ticket_id = ?
           ORDER BY comments.id""",
        (ticket_id,),
    ).fetchall()

    staff_members = conn.execute("SELECT id, name FROM users WHERE role = 'staff' ORDER BY name").fetchall()
    conn.close()

    return render_template(
        "ticket.html",
        ticket=ticket,
        comments=comments,
        staff_members=staff_members,
        priorities=PRIORITIES,
    )


@app.route("/tickets/<int:ticket_id>/reply", methods=["POST"])
def add_reply(ticket_id):
    if not get_role():
        return redirect(url_for("login"))

    conn = get_db()
    ticket = get_allowed_ticket(conn, ticket_id)
    if ticket is None:
        conn.close()
        return redirect(url_for("tickets"))

    message = request.form["message"].strip()

    if ticket["status"] == "Closed":
        flash("This ticket is closed.", "error")
    elif not message:
        flash("Reply cannot be empty.", "error")
    else:
        conn.execute(
            "INSERT INTO comments (ticket_id, user_id, message) VALUES (?, ?, ?)",
            (ticket_id, session["user_id"], message),
        )
        conn.commit()
        flash("Reply added.", "success")

    conn.close()
    return redirect(url_for("ticket_details", ticket_id=ticket_id))


@app.route("/tickets/<int:ticket_id>/assign", methods=["POST"])
def assign_ticket(ticket_id):
    if get_role() != "admin":
        return redirect(url_for("tickets"))

    staff_id = request.form.get("staff_id", "")
    priority = request.form.get("priority", "")

    if not staff_id or priority not in PRIORITIES:
        flash("Please choose a staff member and a priority.", "error")
    else:
        conn = get_db()
        conn.execute(
            "UPDATE tickets SET staff_id = ?, priority = ? WHERE id = ?",
            (staff_id, priority, ticket_id),
        )
        conn.commit()
        conn.close()
        flash("Ticket updated.", "success")

    return redirect(url_for("ticket_details", ticket_id=ticket_id))


@app.route("/tickets/<int:ticket_id>/status", methods=["POST"])
def change_status(ticket_id):
    if not get_role():
        return redirect(url_for("login"))

    conn = get_db()
    ticket = get_allowed_ticket(conn, ticket_id)
    if ticket is None:
        conn.close()
        return redirect(url_for("tickets"))

    new_status = request.form["status"]

    # Staff can move their ticket to In Progress or Resolved
    staff_can_change = (get_role() == "staff"
                        and ticket["status"] != "Closed"
                        and new_status in ["In Progress", "Resolved"])

    # A student can close their ticket after staff mark it Resolved
    student_can_change = (get_role() == "student"
                          and ticket["status"] == "Resolved"
                          and new_status == "Closed")

    if staff_can_change or student_can_change:
        conn.execute("UPDATE tickets SET status = ? WHERE id = ?", (new_status, ticket_id))
        conn.commit()
        flash(f"Status changed to {new_status}.", "success")
    else:
        flash("You cannot make this change.", "error")

    conn.close()
    return redirect(url_for("ticket_details", ticket_id=ticket_id))


# ---------- Admin pages ----------

@app.route("/dashboard")
def dashboard():
    if get_role() != "admin":
        return redirect(url_for("tickets"))

    conn = get_db()
    rows = conn.execute("SELECT status, COUNT(*) AS total FROM tickets GROUP BY status").fetchall()
    unassigned = conn.execute("SELECT COUNT(*) FROM tickets WHERE staff_id IS NULL").fetchone()[0]
    conn.close()

    # Start every status at 0, then fill in the numbers from the database
    counts = {}
    for status in STATUSES:
        counts[status] = 0
    for row in rows:
        counts[row["status"]] = row["total"]

    total = sum(counts.values())

    return render_template("dashboard.html", counts=counts, total=total, unassigned=unassigned)


@app.route("/users")
def users():
    if get_role() != "admin":
        return redirect(url_for("tickets"))

    conn = get_db()
    user_list = conn.execute("SELECT id, name, email, role FROM users ORDER BY role, name").fetchall()
    conn.close()

    return render_template("users.html", users=user_list)


@app.route("/users/new", methods=["GET", "POST"])
def add_staff():
    if get_role() != "admin":
        return redirect(url_for("tickets"))

    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        error = create_user(name, email, password, "staff")
        if error:
            flash(error, "error")
            return render_template("add_staff.html")

        flash(f"Staff member {name} added.", "success")
        return redirect(url_for("users"))

    return render_template("add_staff.html")


@app.route("/users/<int:user_id>/remove", methods=["POST"])
def remove_staff(user_id):
    if get_role() != "admin":
        return redirect(url_for("tickets"))

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    # Only staff accounts can be removed
    if user is None or user["role"] != "staff":
        flash("Only staff members can be removed.", "error")
    else:
        # Their tickets become unassigned, so the admin can give them to someone else
        conn.execute("UPDATE tickets SET staff_id = NULL WHERE staff_id = ?", (user_id,))
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        flash(f"{user['name']} has been removed. Their tickets are now not assigned.", "success")

    conn.close()
    return redirect(url_for("users"))


if __name__ == "__main__":
    app.run(debug=True)
