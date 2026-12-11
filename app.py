import hashlib
import sqlite3

import streamlit as st


DB_PATH = "company.db"


def connect_db():
    return sqlite3.connect(DB_PATH)


def create_tables():
    with connect_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                salary INTEGER,
                department TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE VIEW IF NOT EXISTS it_employees AS
            SELECT id, name, salary
            FROM employees
            WHERE department = 'IT'
            """
        )


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def register_user(username, password):
    try:
        with connect_db() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def login(username, password):
    with connect_db() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    return row is not None and hash_password(password) == row[0]


def get_employees():
    with connect_db() as conn:
        return conn.execute(
            "SELECT id, name, salary, department FROM employees ORDER BY id"
        ).fetchall()


def get_it_employees():
    with connect_db() as conn:
        return conn.execute(
            "SELECT id, name, salary FROM it_employees ORDER BY id"
        ).fetchall()


def add_employee(name, salary, department):
    with connect_db() as conn:
        conn.execute(
            "INSERT INTO employees (name, salary, department) VALUES (?, ?, ?)",
            (name, salary, department),
        )


def update_employee(employee_id, name, salary, department):
    with connect_db() as conn:
        cursor = conn.execute(
            """
            UPDATE employees
            SET name = ?, salary = ?, department = ?
            WHERE id = ?
            """,
            (name, salary, department, employee_id),
        )
        return cursor.rowcount > 0


def delete_employee(employee_id):
    with connect_db() as conn:
        cursor = conn.execute(
            "DELETE FROM employees WHERE id = ?",
            (employee_id,),
        )
        return cursor.rowcount > 0


st.set_page_config(
    page_title="Employee Management System",
    page_icon=":busts_in_silhouette:",
    layout="wide",
)

create_tables()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""

st.title("Employee Management System")

if not st.session_state.logged_in:
    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
        if submitted:
            if login(username.strip(), password):
                st.session_state.logged_in = True
                st.session_state.username = username.strip()
                st.rerun()
            else:
                st.error("Invalid username or password.")

    with register_tab:
        with st.form("register_form"):
            username = st.text_input("Choose a username")
            password = st.text_input("Choose a password", type="password")
            submitted = st.form_submit_button("Register")
        if submitted:
            if not username.strip() or not password:
                st.warning("Enter a username and password.")
            elif register_user(username.strip(), password):
                st.success("Account created. You can now log in.")
            else:
                st.error("That username is already registered.")
else:
    col1, col2 = st.columns([5, 1])
    with col1:
        st.write(f"Logged in as: **{st.session_state.username}**")
    with col2:
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.rerun()

    st.subheader("Add Employee")
    with st.form("employee_form", clear_on_submit=True):
        name = st.text_input("Name")
        salary = st.number_input("Salary", min_value=0, step=1000)
        department = st.text_input("Department")
        submitted = st.form_submit_button("Add Employee")
    if submitted:
        if not name.strip() or not department.strip():
            st.warning("Enter a name and department.")
        else:
            add_employee(name.strip(), int(salary), department.strip())
            st.success("Employee added.")
            st.rerun()

    st.subheader("Employees")
    employees = get_employees()
    if employees:
        selected_employee = st.selectbox(
            "Select employee",
            employees,
            format_func=lambda employee: (
                f"{employee[0]} - {employee[1]} ({employee[3]})"
            ),
        )

        with st.form("edit_employee_form"):
            st.write("Update selected employee")
            employee_key = selected_employee[0]
            updated_name = st.text_input(
                "Name",
                value=selected_employee[1],
                key=f"edit_name_{employee_key}",
            )
            updated_salary = st.number_input(
                "Salary",
                min_value=0,
                step=1000,
                value=max(0, selected_employee[2] or 0),
                key=f"edit_salary_{employee_key}",
            )
            updated_department = st.text_input(
                "Department",
                value=selected_employee[3] or "",
                key=f"edit_department_{employee_key}",
            )
            update_submitted = st.form_submit_button("Save changes")
        if update_submitted:
            if not updated_name.strip() or not updated_department.strip():
                st.warning("Enter a name and department.")
            elif update_employee(
                selected_employee[0],
                updated_name.strip(),
                int(updated_salary),
                updated_department.strip(),
            ):
                st.success("Employee updated.")
                st.rerun()
            else:
                st.error("Employee could not be found.")

        st.dataframe(
            {
                "ID": [employee[0] for employee in employees],
                "Name": [employee[1] for employee in employees],
                "Salary": [employee[2] for employee in employees],
                "Department": [employee[3] for employee in employees],
            },
            use_container_width=True,
            hide_index=True,
        )

        if st.button("Delete selected employee", type="primary"):
            if delete_employee(selected_employee[0]):
                st.success("Employee deleted.")
                st.rerun()
    else:
        st.info("No employees found.")

    if st.button("Show IT Employees"):
        it_employees = get_it_employees()
        if it_employees:
            st.dataframe(
                {
                    "ID": [employee[0] for employee in it_employees],
                    "Name": [employee[1] for employee in it_employees],
                    "Salary": [employee[2] for employee in it_employees],
                },
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No IT employees found.")
