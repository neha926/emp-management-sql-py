import sqlite3
import hashlib
import tkinter as tk
from tkinter import messagebox, ttk


# ==================================================
# 1. DATABASE CONNECTION
# ==================================================

def connect_db():
    conn = sqlite3.connect("company.db")
    return conn


# ==================================================
# 2. CREATE TABLES
# ==================================================

def create_tables():
    conn = connect_db()
    cursor = conn.cursor()

    # Employee table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            salary INTEGER,
            department TEXT
        )
    """)

    # Users/Login table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT UNIQUE NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ==================================================
# 3. HASH PASSWORD
# ==================================================

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# ==================================================
# 4. REGISTER USER
# ==================================================

def register_user(username, password):

    # Password hash karo
    password_hash = hash_password(password)

    conn = connect_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT 1
            FROM users
            WHERE username = ? OR password_hash = ?
        """, (username, password_hash))

        if cursor.fetchone() is not None:
            return False

        cursor.execute("""
            INSERT INTO users
                (username, password_hash)
                VALUES (?, ?)
            """, (username, password_hash))

        conn.commit()

        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


# ==================================================
# 5. VERIFY PASSWORD
# ==================================================

def verify_password(password, stored_hash):
    return hash_password(password) == stored_hash


# ==================================================
# 6. LOGIN
# ==================================================

def login(username, password):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT password_hash
        FROM users
        WHERE username = ?
    """, (username,))

    user = cursor.fetchone()

    conn.close()

    # Username nahi mila
    if user is None:
        return False

    stored_hash = user[0]

    # Password verify
    if verify_password(password, stored_hash):
        return True

    return False


# ==================================================
# 7. CREATE EMPLOYEE
# ==================================================

def insert_employee(name, salary, department):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO employees
        (name, salary, department)
        VALUES (?, ?, ?)
    """, (name, salary, department))

    conn.commit()
    conn.close()


def delete_employee(employee_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def update_employee(employee_id, name, salary, department):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE employees
        SET name = ?, salary = ?, department = ?
        WHERE id = ?
    """, (name, salary, department, employee_id))
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return updated


# ==================================================
# 8. GET EMPLOYEES
# ==================================================

def get_employees():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM employees")

    data = cursor.fetchall()

    conn.close()

    return data


# ==================================================
# 9. CREATE VIEW
# ==================================================

def create_view():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE VIEW IF NOT EXISTS it_employees AS
        SELECT id, name, salary
        FROM employees
        WHERE department = 'IT'
    """)

    conn.commit()
    conn.close()


# ==================================================
# 10. GET IT EMPLOYEES
# ==================================================

def get_it_employees():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM it_employees
    """)

    data = cursor.fetchall()

    conn.close()

    return data


# ==================================================
# 11. TKINTER UI
# ==================================================

class CompanyApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Employee Management System")
        self.root.geometry("900x600")
        self.root.minsize(760, 500)

        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 11))
        style.configure("Treeview", rowheight=28)

        create_tables()
        create_view()
        self.show_auth_screen()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_auth_screen(self):
        self.clear_window()

        container = ttk.Frame(self.root, padding=40)
        container.pack(expand=True)

        ttk.Label(
            container,
            text="Company Management System",
            style="Title.TLabel"
        ).pack(pady=(0, 6))
        ttk.Label(
            container,
            text="Login or create an account to continue",
            style="Subtitle.TLabel"
        ).pack(pady=(0, 24))

        notebook = ttk.Notebook(container, width=360, height=220)
        notebook.pack()

        login_tab = ttk.Frame(notebook, padding=24)
        register_tab = ttk.Frame(notebook, padding=24)
        notebook.add(login_tab, text="Login")
        notebook.add(register_tab, text="Register")

        self.username_entry = self.create_auth_form(
            login_tab, "Username", "Password", self.handle_login
        )
        self.register_username_entry = self.create_auth_form(
            register_tab, "Username", "Password", self.handle_register
        )

    def create_auth_form(self, parent, username_label, password_label, command):
        ttk.Label(parent, text=username_label).pack(anchor="w", pady=(0, 4))
        username_entry = ttk.Entry(parent, width=32)
        username_entry.pack(fill="x", pady=(0, 12))

        ttk.Label(parent, text=password_label).pack(anchor="w", pady=(0, 4))
        password_entry = ttk.Entry(parent, width=32, show="*")
        password_entry.pack(fill="x", pady=(0, 18))
        ttk.Button(
            parent,
            text="Continue",
            command=lambda: command(username_entry.get(), password_entry.get())
        ).pack(fill="x")

        username_entry.focus_set()
        return username_entry, password_entry

    def handle_login(self, username, password):
        if not username or not password:
            messagebox.showwarning("Missing details", "Enter username and password.")
            return
        if login(username, password):
            self.show_dashboard(username)
        else:
            messagebox.showerror("Login failed", "Invalid username or password.")

    def handle_register(self, username, password):
        if not username or not password:
            messagebox.showwarning("Missing details", "Enter username and password.")
            return
        if register_user(username, password):
            messagebox.showinfo("Success", "User registered successfully.")
        else:
            messagebox.showerror(
                "Registration failed",
                "Username or password already exists."
            )

    def show_dashboard(self, username):
        self.clear_window()

        header = ttk.Frame(self.root, padding=(24, 18))
        header.pack(fill="x")
        ttk.Label(header, text="Dashboard", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text=f"Logged in as: {username}").pack(side="left", padx=20)
        ttk.Button(header, text="Logout", command=self.show_auth_screen).pack(side="right")

        content = ttk.Frame(self.root, padding=(24, 0, 24, 24))
        content.pack(fill="both", expand=True)

        form = ttk.LabelFrame(content, text="Add Employee", padding=14)
        form.pack(fill="x", pady=(0, 16))

        self.name_entry = self.add_labeled_entry(form, "Name", 0)
        self.salary_entry = self.add_labeled_entry(form, "Salary", 1)
        self.department_entry = self.add_labeled_entry(form, "Department", 2)
        ttk.Button(form, text="Add Employee", command=self.handle_add_employee).grid(
            row=0, column=6, rowspan=2, padx=(18, 0), sticky="ns"
        )

        self.employee_table = ttk.Treeview(
            content,
            columns=("id", "name", "salary", "department"),
            show="headings"
        )
        for column, heading, width in (
            ("id", "ID", 70),
            ("name", "Name", 220),
            ("salary", "Salary", 160),
            ("department", "Department", 180),
        ):
            self.employee_table.heading(column, text=heading)
            self.employee_table.column(column, width=width, anchor="center")
        self.employee_table.pack(fill="both", expand=True)

        ttk.Button(
            content, text="Show IT Employees", command=self.show_it_employees
        ).pack(anchor="e", pady=(12, 0))
        ttk.Button(
            content, text="Delete Selected", command=self.handle_delete_employee
        ).pack(anchor="e", pady=(8, 0))
        ttk.Button(
            content, text="Update Selected", command=self.handle_update_employee
        ).pack(anchor="e", pady=(8, 0))
        self.employee_table.bind("<<TreeviewSelect>>", self.load_selected_employee)
        self.refresh_employees()

    def add_labeled_entry(self, parent, label, column):
        ttk.Label(parent, text=label).grid(row=0, column=column * 2, sticky="w")
        entry = ttk.Entry(parent, width=18)
        entry.grid(row=1, column=column * 2, padx=(0, 10), pady=(5, 0))
        return entry

    def handle_add_employee(self):
        name = self.name_entry.get().strip()
        salary = self.salary_entry.get().strip()
        department = self.department_entry.get().strip()

        if not name or not salary or not department:
            messagebox.showwarning("Missing details", "Fill all employee fields.")
            return
        try:
            salary = int(salary)
        except ValueError:
            messagebox.showwarning("Invalid salary", "Salary must be a number.")
            return

        insert_employee(name, salary, department)
        for entry in (self.name_entry, self.salary_entry, self.department_entry):
            entry.delete(0, tk.END)
        self.refresh_employees()

    def refresh_employees(self):
        for item in self.employee_table.get_children():
            self.employee_table.delete(item)
        for employee in get_employees():
            self.employee_table.insert("", tk.END, values=employee)

    def load_selected_employee(self, _event=None):
        selected = self.employee_table.selection()
        if not selected:
            return

        employee = self.employee_table.item(selected[0], "values")
        for entry, value in zip(
            (self.name_entry, self.salary_entry, self.department_entry),
            employee[1:],
        ):
            entry.delete(0, tk.END)
            entry.insert(0, value)

    def handle_update_employee(self):
        selected = self.employee_table.selection()
        if not selected:
            messagebox.showwarning("No selection", "Select an employee to update.")
            return

        employee = self.employee_table.item(selected[0], "values")
        name = self.name_entry.get().strip()
        salary = self.salary_entry.get().strip()
        department = self.department_entry.get().strip()

        if not name or not salary or not department:
            messagebox.showwarning("Missing details", "Fill all employee fields.")
            return
        try:
            salary = int(salary)
        except ValueError:
            messagebox.showwarning("Invalid salary", "Salary must be a number.")
            return

        if update_employee(int(employee[0]), name, salary, department):
            self.refresh_employees()
            for entry in (self.name_entry, self.salary_entry, self.department_entry):
                entry.delete(0, tk.END)
            messagebox.showinfo("Updated", "Employee updated successfully.")

    def handle_delete_employee(self):
        selected = self.employee_table.selection()
        if not selected:
            messagebox.showwarning("No selection", "Select an employee to delete.")
            return

        employee = self.employee_table.item(selected[0], "values")
        if not messagebox.askyesno(
            "Confirm delete",
            f"Delete employee {employee[1]}?"
        ):
            return

        if delete_employee(int(employee[0])):
            self.refresh_employees()
            messagebox.showinfo("Deleted", "Employee deleted successfully.")

    def show_it_employees(self):
        rows = get_it_employees()
        if not rows:
            messagebox.showinfo("IT Employees", "No IT employees found.")
            return
        details = "\n".join(f"{row[1]} - {row[2]}" for row in rows)
        messagebox.showinfo("IT Employees", details)


def main():
    root = tk.Tk()
    CompanyApp(root)
    root.geometry('1200x1000')
    root.mainloop()


# ==================================================
# 12. PROGRAM START
# ==================================================

if __name__ == "__main__":
    main()