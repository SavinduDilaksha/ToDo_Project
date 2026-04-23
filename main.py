import tkinter as tk
from tkinter import messagebox, simpledialog, ttk # ttk for advanced widgets like ComboBox and Notebook
import json
import os
import datetime
from tkcalendar import Calendar

FILE_NAME = 'storage.json'
# Hardcoded demo user for now (can be replaced with a real DB later)
DEMO_USER = {"username": "savindu", "password": "123"} 
ACTIVE_USER = None # Stores the currently logged-in username


def get_default_data():
    return {
        "users": {DEMO_USER["username"]: []},
        "credentials": {DEMO_USER["username"]: DEMO_USER["password"]},
        "categories": ["MTIT", "research"]
    }


def normalize_data(raw_data):
    """Normalize storage structure and keep backward compatibility with old/empty files."""
    default_data = get_default_data()

    if not isinstance(raw_data, dict):
        return default_data

    users = raw_data.get("users")
    if not isinstance(users, dict):
        users = {}

    # Keep only list-like task collections per user.
    cleaned_users = {}
    for username, tasks in users.items():
        if isinstance(tasks, list):
            cleaned_users[str(username)] = tasks

    credentials = raw_data.get("credentials")
    if not isinstance(credentials, dict):
        credentials = {}

    cleaned_credentials = {}
    for username, password in credentials.items():
        if isinstance(password, str) and password.strip():
            cleaned_credentials[str(username)] = password

    # Keep users and credentials in sync.
    for username in list(cleaned_users.keys()):
        if username not in cleaned_credentials:
            cleaned_credentials[username] = DEMO_USER["password"] if username == DEMO_USER["username"] else ""

    for username in list(cleaned_credentials.keys()):
        if username not in cleaned_users:
            cleaned_users[username] = []

    if DEMO_USER["username"] not in cleaned_users:
        cleaned_users[DEMO_USER["username"]] = []
    if DEMO_USER["username"] not in cleaned_credentials:
        cleaned_credentials[DEMO_USER["username"]] = DEMO_USER["password"]

    categories = raw_data.get("categories")
    if not isinstance(categories, list):
        categories = list(default_data["categories"])

    categories = [str(cat).strip() for cat in categories if str(cat).strip()]
    if not categories:
        categories = list(default_data["categories"])

    # Keep category list unique while preserving order.
    seen = set()
    unique_categories = []
    for cat in categories:
        if cat.lower() not in seen:
            seen.add(cat.lower())
            unique_categories.append(cat)

    return {
        "users": cleaned_users,
        "credentials": cleaned_credentials,
        "categories": unique_categories
    }


def user_exists(username):
    data = load_tasks()
    return username in data.get("credentials", {})


def register_new_user(username, password):
    data = load_tasks()
    username = username.strip()
    password = password.strip()

    if not username or not password:
        return False, "Username and password cannot be empty."
    if username in data.get("credentials", {}):
        return False, "This username already exists."

    data["credentials"][username] = password
    data["users"][username] = []
    save_tasks(data)
    return True, "Registration successful. You can now log in."


def validate_login(username, password):
    data = load_tasks()
    saved_password = data.get("credentials", {}).get(username)
    return saved_password is not None and saved_password == password

# --- 1. Data Management Functions ---
def load_tasks():
    if not os.path.exists(FILE_NAME):
        data = get_default_data()
        save_tasks(data)
        return data

    try:
        with open(FILE_NAME, 'r') as file:
            raw_data = json.load(file)
    except (json.JSONDecodeError, OSError):
        raw_data = get_default_data()

    data = normalize_data(raw_data)
    # Persist normalized shape so future reads are predictable.
    save_tasks(data)
    return data

def save_tasks(tasks):
    with open(FILE_NAME, 'w') as file:
        json.dump(tasks, file, indent=4)

# Get current active categories
def get_categories():
    data = load_tasks()
    return data["categories"]

# Add a new category
def add_new_category(new_cat_name):
    data = load_tasks()
    if new_cat_name is None:
        return False

    new_cat_name = new_cat_name.strip()
    existing_lower = {cat.lower() for cat in data["categories"]}

    if new_cat_name and new_cat_name.lower() not in existing_lower:
        data["categories"].append(new_cat_name)
        save_tasks(data)
        return True
    return False


def delete_category(category_name):
    data = load_tasks()
    if not category_name or category_name not in data["categories"]:
        return False

    data["categories"].remove(category_name)

    # Re-assign tasks that had the deleted category.
    fallback = data["categories"][0] if data["categories"] else "General"
    if not data["categories"]:
        data["categories"].append(fallback)

    for user_tasks in data["users"].values():
        for task in user_tasks:
            if task.get("category") == category_name:
                task["category"] = fallback

    save_tasks(data)
    return True

# --- 2. GUI Helper Function for Task Card Rendering ---
def create_task_card(parent_frame, task, index, main_app_instance):
    """Create a task card frame with status, details, and actions."""
    
    # Task frame container
    card = tk.Frame(parent_frame, bg="#1a1c31", highlightbackground="#008080", highlightthickness=1)
    card.pack(fill=tk.X, pady=10, padx=10)

    # status visual mark based on image: Green highlight for Done, Coral border for Pending
    status_color = "#32CD32" if task.get("status") == "completed" else "#FF6F61"
    status_card = tk.Frame(card, bg=status_color, width=5)
    status_card.pack(side=tk.LEFT, fill=tk.Y, padx=(0,10))

    # --- Title and category tag ---
    header_frame = tk.Frame(card, bg="#1a1c31")
    header_frame.pack(anchor=tk.W, pady=(10,0))
    
    title_label = tk.Label(header_frame, text=task.get("title", "(No title)"), font=('Arial', 14, 'bold'), fg="white", bg="#1a1c31")
    title_label.pack(side=tk.LEFT, padx=10)
    
    category_tag = tk.Label(header_frame, text=f"[{task.get('category', 'General')}]", font=('Arial', 10, 'italic'), fg="#FF7F50", bg="#1a1c31")
    category_tag.pack(side=tk.LEFT)

    # Status marker (visibly different from the text on image)
    status_mark = "Done" if task.get("status") == "completed" else "Pending"
    status_text_color = "#32CD32" if task.get("status") == "completed" else "#FFD700" # green/gold
    status_label = tk.Label(card, text=status_mark, font=('Arial', 11, 'bold'), fg=status_text_color, bg="#1a1c31")
    status_label.pack(pady=5, padx=10, anchor=tk.E)

    # --- Description ---
    desc_label = tk.Label(card, text=task.get("description", ""), font=('Arial', 11), fg="#b0b3c2", bg="#1a1c31", justify=tk.LEFT, anchor=tk.W)
    desc_label.pack(fill=tk.X, padx=10, pady=(5,0))

    # --- Due Date ---
    if task.get("due_date"):
        due_frame = tk.Frame(card, bg="#1a1c31")
        due_frame.pack(anchor=tk.W, pady=5)
        due_icon = tk.Label(due_frame, text="[Due]", font=('Arial', 11), fg="#b0b3c2", bg="#1a1c31")
        due_icon.pack(side=tk.LEFT, padx=(10,5))
        due_label = tk.Label(due_frame, text=f"Due: {task.get('due_date', '')}", font=('Arial', 11), fg="#b0b3c2", bg="#1a1c31")
        due_label.pack(side=tk.LEFT)

    # --- Buttons container frame (yatin Buttons) like Image ---
    button_frame = tk.Frame(card, bg="#1a1c31")
    button_frame.pack(anchor=tk.E, pady=(0,10), padx=10)

    # --- Conditional Buttons based on status ---
    if task.get("status") == "completed":
        # Change based on image: Undo button (Yellow) for completed tasks
        undo_button = tk.Button(button_frame, text="Undo", bg="#FFD700", fg="#11121d", font=('Arial', 10, 'bold'), command=lambda: main_app_instance.toggle_complete_task(index, "pending"))
        undo_button.pack(side=tk.LEFT, padx=5)
    else:
        # Change based on image: Complete button (Green) for pending tasks
        complete_button = tk.Button(button_frame, text="Complete", bg="#32CD32", fg="white", font=('Arial', 10, 'bold'), command=lambda: main_app_instance.toggle_complete_task(index, "completed"))
        complete_button.pack(side=tk.LEFT, padx=5)

    # Edit button (Blue like image)
    edit_button = tk.Button(button_frame, text="Edit", bg="#1E90FF", fg="white", font=('Arial', 10, 'bold'), command=lambda: main_app_instance.open_edit_popup(index, task))
    edit_button.pack(side=tk.LEFT, padx=5)

    # Delete button (Red like image)
    delete_button = tk.Button(button_frame, text="Delete", bg="#FF4500", fg="white", font=('Arial', 10, 'bold'), command=lambda: main_app_instance.delete_task(index))
    delete_button.pack(side=tk.LEFT, padx=5)

# --- 3. Login Screen Class (`image_2.png`) ---
class LoginScreen:
    def __init__(self, root):
        self.root = root
        self.root.title("TaskVault — Login")
        self.root.geometry("450x600")
        self.root.config(bg="#11121d") # Dark theme from images

        # Main Title (Large, Red like image)
        title_label = tk.Label(root, text="TASK", font=('Arial', 36, 'bold'), fg="#FF6F61", bg="#11121d")
        title_label.pack(pady=(60,0))
        title_label_2 = tk.Label(root, text="VAULT", font=('Arial', 36, 'bold'), fg="white", bg="#11121d")
        title_label_2.pack()

        # Tagline (Italic like image)
        tagline_label = tk.Label(root, text="Organise. Conquer. Repeat.", font=('Arial', 12, 'italic'), fg="#b0b3c2", bg="#11121d")
        tagline_label.pack(pady=(10,40))

        # Placeholder for Login/Register Tabs (visually separate frame)
        tab_frame = tk.Frame(root, bg="#1a1c31")
        tab_frame.pack()
        self.login_tab_btn = tk.Button(tab_frame, text="LOGIN", font=('Arial', 12, 'bold'), fg="white", bg="#1a1c31", relief=tk.FLAT, command=self.show_login_tab)
        self.login_tab_btn.pack(side=tk.LEFT, padx=20, pady=10)
        self.register_tab_btn = tk.Button(tab_frame, text="REGISTER", font=('Arial', 12), fg="#b0b3c2", bg="#1a1c31", relief=tk.FLAT, command=self.show_register_tab)
        self.register_tab_btn.pack(side=tk.LEFT, padx=20, pady=10)

        self.form_host = tk.Frame(root, bg="#11121d")
        self.form_host.pack(pady=(35, 0))

        self.login_form = tk.Frame(self.form_host, bg="#11121d")
        self.register_form = tk.Frame(self.form_host, bg="#11121d")

        self.build_login_form()
        self.build_register_form()
        self.show_login_tab()

    def build_login_form(self):
        u_frame = tk.Frame(self.login_form, bg="#11121d")
        u_frame.pack(pady=(0, 0))
        tk.Label(u_frame, text="Username", font=('Arial', 12), fg="#b0b3c2", bg="#11121d").pack(anchor=tk.W)
        self.username_entry = tk.Entry(u_frame, font=('Arial', 14), width=30, bg="#1a1c31", fg="white", insertbackground="white", highlightthickness=1, highlightbackground="#008080")
        self.username_entry.pack(pady=(5,20))

        p_frame = tk.Frame(self.login_form, bg="#11121d")
        p_frame.pack()
        tk.Label(p_frame, text="Password", font=('Arial', 12), fg="#b0b3c2", bg="#11121d").pack(anchor=tk.W)
        self.password_entry = tk.Entry(p_frame, font=('Arial', 14), width=30, bg="#1a1c31", fg="white", insertbackground="white", show="*", highlightthickness=1, highlightbackground="#008080")
        self.password_entry.pack(pady=(5,30))

        login_button = tk.Button(self.login_form, text="LOGIN", bg="#FF6F61", fg="white", font=('Arial', 14, 'bold'), width=25, command=self.attempt_login)
        login_button.pack(pady=10)

    def build_register_form(self):
        ru_frame = tk.Frame(self.register_form, bg="#11121d")
        ru_frame.pack()
        tk.Label(ru_frame, text="Username", font=('Arial', 12), fg="#b0b3c2", bg="#11121d").pack(anchor=tk.W)
        self.reg_username_entry = tk.Entry(ru_frame, font=('Arial', 14), width=30, bg="#1a1c31", fg="white", insertbackground="white", highlightthickness=1, highlightbackground="#008080")
        self.reg_username_entry.pack(pady=(5,15))

        rp_frame = tk.Frame(self.register_form, bg="#11121d")
        rp_frame.pack()
        tk.Label(rp_frame, text="Password", font=('Arial', 12), fg="#b0b3c2", bg="#11121d").pack(anchor=tk.W)
        self.reg_password_entry = tk.Entry(rp_frame, font=('Arial', 14), width=30, bg="#1a1c31", fg="white", insertbackground="white", show="*", highlightthickness=1, highlightbackground="#008080")
        self.reg_password_entry.pack(pady=(5,15))

        rcp_frame = tk.Frame(self.register_form, bg="#11121d")
        rcp_frame.pack()
        tk.Label(rcp_frame, text="Confirm Password", font=('Arial', 12), fg="#b0b3c2", bg="#11121d").pack(anchor=tk.W)
        self.reg_confirm_entry = tk.Entry(rcp_frame, font=('Arial', 14), width=30, bg="#1a1c31", fg="white", insertbackground="white", show="*", highlightthickness=1, highlightbackground="#008080")
        self.reg_confirm_entry.pack(pady=(5,25))

        register_btn = tk.Button(self.register_form, text="REGISTER", bg="#32CD32", fg="white", font=('Arial', 14, 'bold'), width=25, command=self.attempt_register)
        register_btn.pack(pady=10)

    def show_login_tab(self):
        self.register_form.pack_forget()
        self.login_form.pack()
        self.login_tab_btn.config(font=('Arial', 12, 'bold'), fg="white")
        self.register_tab_btn.config(font=('Arial', 12), fg="#b0b3c2")

    def show_register_tab(self):
        self.login_form.pack_forget()
        self.register_form.pack()
        self.register_tab_btn.config(font=('Arial', 12, 'bold'), fg="white")
        self.login_tab_btn.config(font=('Arial', 12), fg="#b0b3c2")

    def attempt_login(self):
        global ACTIVE_USER
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if validate_login(username, password):
            ACTIVE_USER = username
            self.root.destroy() # Close login root
            # Launch the main application
            main_window = tk.Tk()
            TaskVaultMain(main_window)
            main_window.mainloop()
        else:
            messagebox.showerror("Login Failed", "Incorrect username or password.")

    def attempt_register(self):
        username = self.reg_username_entry.get().strip()
        password = self.reg_password_entry.get().strip()
        confirm = self.reg_confirm_entry.get().strip()

        if password != confirm:
            messagebox.showwarning("Warning", "Password and confirm password must match.")
            return

        ok, msg = register_new_user(username, password)
        if ok:
            messagebox.showinfo("Success", msg)
            self.username_entry.delete(0, tk.END)
            self.username_entry.insert(0, username)
            self.password_entry.delete(0, tk.END)

            self.reg_username_entry.delete(0, tk.END)
            self.reg_password_entry.delete(0, tk.END)
            self.reg_confirm_entry.delete(0, tk.END)
            self.show_login_tab()
        else:
            messagebox.showwarning("Warning", msg)

# --- 4. Main Application Class (`image_0.png`) ---
class TaskVaultMain:
    def __init__(self, root):
        self.root = root
        self.root.title(f"TaskVault — {ACTIVE_USER}")
        self.root.geometry("1100x800")
        self.root.config(bg="#11121d")
        self.selected_category = None
        self.selected_status = "all"
        self.search_var = tk.StringVar()

        # --- Top Header Bar like Image ---
        header_bar = tk.Frame(root, bg="#0e0f18")
        header_bar.pack(fill=tk.X, padx=10, pady=10)
        
        logo_label = tk.Label(header_bar, text="TASKVAULT", font=('Arial', 24, 'bold'), fg="#FF6F61", bg="#0e0f18")
        logo_label.pack(side=tk.LEFT, padx=20)
        
        tk.Button(header_bar, text="Refresh", bg="#1E90FF", fg="white", font=('Arial', 11, 'bold'), command=self.update_tasks_display).pack(side=tk.LEFT, padx=10)
        
        user_label_top = tk.Label(header_bar, text=ACTIVE_USER, font=('Arial', 12, 'italic'), fg="#b0b3c2", bg="#0e0f18")
        user_label_top.pack(side=tk.RIGHT, padx=20)
        tk.Button(header_bar, text="Logout", bg="#FF4500", fg="white", font=('Arial', 11, 'bold'), command=self.logout).pack(side=tk.RIGHT, padx=10)

        # --- Main Layout (Sidebar + Task Area) ---
        main_layout = tk.Frame(root, bg="#11121d")
        main_layout.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,10))

        # Left Sidebar (CATEGORIES/FILTER like Image)
        sidebar = tk.Frame(main_layout, bg="#1a1c31", width=250)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0,10))

        # Categories Section like Image
        tk.Label(sidebar, text="CATEGORIES", font=('Arial', 12, 'bold'), fg="#b0b3c2", bg="#1a1c31").pack(pady=(30,15), anchor=tk.W, padx=20)
        self.category_listbox = tk.Listbox(sidebar, font=('Arial', 11), bg="#1a1c31", fg="white", relief=tk.FLAT, selectmode=tk.SINGLE)
        self.category_listbox.pack(pady=5, padx=20, fill=tk.X)
        self.category_listbox.bind("<<ListboxSelect>>", self.on_category_selected)
        self.populate_categories()

        tk.Button(sidebar, text="All Categories", bg="#2d314f", fg="white", font=('Arial', 10, 'bold'), command=self.clear_category_filter).pack(pady=(5,0), padx=20, fill=tk.X)
        tk.Button(sidebar, text="+ New Category", bg="#1E90FF", fg="white", font=('Arial', 10, 'bold'), command=self.add_category_popup).pack(pady=10, padx=20, fill=tk.X)
        tk.Button(sidebar, text="Del Category", bg="#FF4500", fg="white", font=('Arial', 10, 'bold'), command=self.delete_selected_category).pack(pady=(0,20), padx=20, fill=tk.X)

        # Filter by Status Section like Image
        tk.Label(sidebar, text="FILTER BY STATUS", font=('Arial', 12, 'bold'), fg="#b0b3c2", bg="#1a1c31").pack(pady=(20,15), anchor=tk.W, padx=20)
        # Visually similar tabs for status filter
        tk.Button(sidebar, text="All", font=('Arial', 11, 'bold'), fg="white", bg="#1a1c31", relief=tk.FLAT, command=lambda: self.set_status_filter("all")).pack(fill=tk.X, padx=20, pady=2)
        tk.Button(sidebar, text="Pending", font=('Arial', 11), fg="#FFD700", bg="#1a1c31", relief=tk.FLAT, command=lambda: self.set_status_filter("pending")).pack(fill=tk.X, padx=20, pady=2)
        tk.Button(sidebar, text="Completed", font=('Arial', 11), fg="#32CD32", bg="#1a1c31", relief=tk.FLAT, command=lambda: self.set_status_filter("completed")).pack(fill=tk.X, padx=20, pady=2)

        # Right Task Area (Top actions + scrollable task cards)
        task_area = tk.Frame(main_layout, bg="#11121d")
        task_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Top Action Bar like Image
        top_bar = tk.Frame(task_area, bg="#11121d")
        top_bar.pack(fill=tk.X, pady=(0,10))
        
        # Visually similar search bar placeholder
        self.search_entry = tk.Entry(top_bar, textvariable=self.search_var, font=('Arial', 11), bg="#1a1c31", fg="white", insertbackground="white")
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,10))
        self.search_entry.bind("<KeyRelease>", lambda e: self.update_tasks_display())
        
        add_task_btn = tk.Button(top_bar, text="+ Add Task", bg="#FF6F61", fg="white", font=('Arial', 11, 'bold'), command=self.open_add_popup)
        add_task_btn.pack(side=tk.LEFT, padx=10)
        
        # Placeholder completion stats like Image
        self.stats_label = tk.Label(top_bar, text="0/0 completed", font=('Arial', 11, 'italic'), fg="#b0b3c2", bg="#11121d")
        self.stats_label.pack(side=tk.LEFT, padx=10)

        # Scrollable Task Cards Container like Image
        canvas = tk.Canvas(task_area, bg="#11121d", highlightthickness=0)
        scrollbar = tk.Scrollbar(task_area, orient=tk.VERTICAL, command=canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.config(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.scroll_frame = tk.Frame(canvas, bg="#11121d")
        canvas.create_window((0,0), window=self.scroll_frame, anchor=tk.NW)
        
        self.scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        # --- Initial Load and Bind events ---
        self.update_tasks_display()
        self.root.bind("<Return>", lambda e: self.open_add_popup()) # Bind Enter to Add Task popup

    def populate_categories(self):
        previous_selected = self.selected_category
        self.category_listbox.delete(0, tk.END)
        cats = get_categories()
        for cat in cats:
            self.category_listbox.insert(tk.END, cat)

        # Restore selection if possible.
        if previous_selected in cats:
            idx = cats.index(previous_selected)
            self.category_listbox.select_set(idx)
        else:
            self.selected_category = None

    def add_category_popup(self):
        new_cat = simpledialog.askstring("New Category", "Enter the new category name:")
        if add_new_category(new_cat):
            self.populate_categories()
            self.selected_category = new_cat.strip()
            self.update_tasks_display()
            messagebox.showinfo("Success", f"Category '{new_cat}' was added.")
        elif new_cat is not None:
             messagebox.showwarning("Warning", "Category name cannot be empty or duplicated.")

    def delete_selected_category(self):
        selection = self.category_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Select a category to delete.")
            return

        category_name = self.category_listbox.get(selection[0])
        confirm = messagebox.askyesno("Confirm", f"Delete category '{category_name}'?")
        if not confirm:
            return

        if delete_category(category_name):
            if self.selected_category == category_name:
                self.selected_category = None
            self.populate_categories()
            self.update_tasks_display()

    def on_category_selected(self, _event=None):
        selection = self.category_listbox.curselection()
        if selection:
            self.selected_category = self.category_listbox.get(selection[0])
        else:
            self.selected_category = None
        self.update_tasks_display()

    def set_status_filter(self, status):
        self.selected_status = status
        self.update_tasks_display()

    def clear_category_filter(self):
        self.selected_category = None
        self.category_listbox.selection_clear(0, tk.END)
        self.update_tasks_display()

    def logout(self):
        global ACTIVE_USER
        ACTIVE_USER = None
        self.root.destroy()
        login_root = tk.Tk()
        LoginScreen(login_root)
        login_root.mainloop()

    def get_data_user_tasks(self):
        """Return the current user's task list from storage."""
        data = load_tasks()
        if ACTIVE_USER not in data["users"]:
            data["users"][ACTIVE_USER] = []
            save_tasks(data)
        return data["users"][ACTIVE_USER]

    def get_filtered_tasks(self):
        tasks_list = self.get_data_user_tasks()
        filtered = []

        query = self.search_var.get().strip().lower()
        for idx, task in enumerate(tasks_list):
            task_status = task.get("status", "pending")
            task_category = task.get("category", "")
            task_title = task.get("title", "")
            task_desc = task.get("description", "")

            if self.selected_category and task_category != self.selected_category:
                continue
            if self.selected_status != "all" and task_status != self.selected_status:
                continue

            if query and query not in task_title.lower() and query not in task_desc.lower() and query not in task_category.lower():
                continue

            filtered.append((idx, task))

        return filtered

    def update_tasks_display(self):
        # Clear existing task widgets from the scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Load tasks specifically for the logged in user
        tasks_list = self.get_data_user_tasks()
        completed_count = sum(1 for task in tasks_list if task.get("status") == "completed")
        self.stats_label.config(text=f"{completed_count}/{len(tasks_list)} completed")
        filtered_tasks = self.get_filtered_tasks()
        
        # Create a card for each task using the helper function
        if not filtered_tasks:
             if not tasks_list:
                 empty_text = "No tasks yet."
             else:
                 empty_text = "No tasks match the current filters."
             tk.Label(self.scroll_frame, text=empty_text, font=('Arial', 14, 'italic'), fg="#b0b3c2", bg="#11121d").pack(pady=50)
        else:
            for original_index, task in filtered_tasks:
                 create_task_card(self.scroll_frame, task, original_index, self)

    def toggle_complete_task(self, index, new_status):
        data = load_tasks()
        if ACTIVE_USER not in data["users"] or index >= len(data["users"][ACTIVE_USER]):
            return
        data["users"][ACTIVE_USER][index]["status"] = new_status
        save_tasks(data)
        self.update_tasks_display()

    def delete_task(self, index):
        confirm = messagebox.askyesno("Confirm Delete", "Do you want to delete this task?")
        if confirm:
            data = load_tasks()
            if ACTIVE_USER not in data["users"] or index >= len(data["users"][ACTIVE_USER]):
                return
            del data["users"][ACTIVE_USER][index]
            save_tasks(data)
            self.update_tasks_display()

    # --- Popups Area ---
    def open_add_popup(self):
        """Add New Task complex popup like Image 1"""
        PopupAdd(self.root, self.update_tasks_display)

    def open_edit_popup(self, index, current_task):
        """Edit Task complex popup visually similar to image 1"""
        PopupEdit(self.root, index, current_task, self.update_tasks_display)

# --- 5. Popups and CRUD Popups Handling like Images 1 & 0 ---
class TaskPopupBase:
    """Base class for visual similarity between Add and Edit popups"""
    def __init__(self, parent, title_prefix, refresh_callback):
        self.refresh_callback = refresh_callback
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title(f"{title_prefix} Task")
        self.window.geometry("500x700")
        self.window.config(bg="#1a1c31") # Dark Popup like image 1
        
        # Visually distinct visual marker top line like images
        tk.Frame(self.window, bg="#FF6F61", height=5).pack(fill=tk.X)
        
        # Popup Title like Image 1
        title_popup = tk.Label(self.window, text=f"{title_prefix} Task", font=('Arial', 24, 'bold'), fg="white", bg="#1a1c31")
        title_popup.pack(pady=(20,30))

        # --- Base Input Fields like Image 1 ---
        input_frame = tk.Frame(self.window, bg="#1a1c31")
        input_frame.pack(padx=30, fill=tk.BOTH, expand=True)

        # Title input (Blue like image)
        tk.Label(input_frame, text="Title *", font=('Arial', 12, 'bold'), fg="#FF6F61", bg="#1a1c31").pack(anchor=tk.W)
        self.title_entry = tk.Entry(input_frame, font=('Arial', 14), bg="#0e0f18", fg="white", highlightthickness=1, highlightbackground="#008080")
        self.title_entry.pack(pady=(5,20), fill=tk.X)

        # Description input (Blue like image)
        tk.Label(input_frame, text="Description", font=('Arial', 12, 'bold'), fg="#FF6F61", bg="#1a1c31").pack(anchor=tk.W)
        self.desc_entry = tk.Text(input_frame, font=('Arial', 12), height=6, bg="#0e0f18", fg="white", highlightthickness=1, highlightbackground="#008080")
        self.desc_entry.pack(pady=(5,20), fill=tk.X)

        # Category input like image 1 dropdown with add button
        tk.Label(input_frame, text="Category", font=('Arial', 12, 'bold'), fg="#FF6F61", bg="#1a1c31").pack(anchor=tk.W)
        cat_select_frame = tk.Frame(input_frame, bg="#1a1c31")
        cat_select_frame.pack(pady=(5,20), fill=tk.X)
        
        # tkk Combobox for dropdown like image
        self.category_combo = ttk.Combobox(cat_select_frame, font=('Arial', 12), state="readonly")
        # Initialize categories list
        current_cats = get_categories()
        self.category_combo['values'] = current_cats
        # Pre-select first category or blank if empty
        if current_cats: self.category_combo.current(0)
        self.category_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        # Add category directly from popup and refresh combobox values.
        tk.Button(cat_select_frame, text="+", font=('Arial', 12, 'bold'), fg="white", bg="#FF6F61", width=3, command=self.add_category_from_popup).pack(side=tk.LEFT, padx=5)

        # Due Date input placeholder with format label
        due_frame = tk.Frame(input_frame, bg="#1a1c31")
        due_frame.pack(pady=(10,0), anchor=tk.W)
        tk.Label(due_frame, text="Due Date", font=('Arial', 12, 'bold'), fg="#FF6F61", bg="#1a1c31").pack(side=tk.LEFT, padx=(0,10))
        tk.Label(due_frame, text="(YYYY-MM-DD)", font=('Arial', 10, 'italic'), fg="#b0b3c2", bg="#1a1c31").pack(side=tk.LEFT)

        tk.Label(input_frame, text="Pick directly or leave empty", font=('Arial', 10), fg="#b0b3c2", bg="#1a1c31").pack(anchor=tk.W, pady=(5, 4))

        due_input_row = tk.Frame(input_frame, bg="#1a1c31")
        due_input_row.pack(pady=(5,30), fill=tk.X)

        self.due_date_var = tk.StringVar()
        self.due_entry = tk.Entry(
            due_input_row,
            textvariable=self.due_date_var,
            font=('Arial', 12),
            bg="#0e0f18",
            fg="white",
            insertbackground="white",
            state="normal"
        )
        self.due_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.pick_date_btn = tk.Button(
            due_input_row,
            text="Pick Date",
            bg="#1E90FF",
            fg="white",
            font=('Arial', 10, 'bold'),
            command=self.open_date_picker
        )
        self.pick_date_btn.pack(side=tk.LEFT, padx=(8, 0))

        # --- Conditional Save/Cancel Buttons container based on popup type ---
        self.button_popup_frame = tk.Frame(self.window, bg="#1a1c31")
        self.button_popup_frame.pack(pady=(0,30))

        # Cancel Button visually similar to image 1
        cancel_btn = tk.Button(self.button_popup_frame, text="Cancel", bg="#FF4500", fg="white", font=('Arial', 12, 'bold'), width=15, command=self.window.destroy)
        cancel_btn.pack(side=tk.RIGHT, padx=20)

    def open_date_picker(self):
        picker = tk.Toplevel(self.window)
        picker.title("Select Due Date")
        picker.geometry("280x300")
        picker.config(bg="#1a1c31")
        picker.transient(self.window)
        picker.grab_set()

        cal = Calendar(picker, selectmode="day", date_pattern="yyyy-mm-dd")
        current_val = self.due_date_var.get().strip()
        if current_val:
            try:
                cal.selection_set(current_val)
            except Exception:
                pass
        cal.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)

        btn_row = tk.Frame(picker, bg="#1a1c31")
        btn_row.pack(pady=10)

        def choose_date():
            self.due_date_var.set(cal.get_date())
            picker.destroy()

        tk.Button(btn_row, text="Select", bg="#32CD32", fg="white", width=10, command=choose_date).pack(side=tk.LEFT, padx=6)
        tk.Button(btn_row, text="Clear", bg="#FF6F61", fg="white", width=10, command=lambda: (self.due_date_var.set(""), picker.destroy())).pack(side=tk.LEFT, padx=6)

    def set_due_date_value(self, due_date_str):
        self.due_date_var.set(due_date_str or "")

    def add_category_from_popup(self):
        new_cat = simpledialog.askstring("New Category", "Enter the new category name:", parent=self.window)
        if add_new_category(new_cat):
            updated_cats = get_categories()
            self.category_combo['values'] = updated_cats
            self.category_combo.set(new_cat.strip())
        elif new_cat is not None:
            messagebox.showwarning("Warning", "Category name cannot be empty or duplicated.", parent=self.window)

    def validate_task_input(self):
        title = self.title_entry.get().strip()
        due_date_str = self.due_date_var.get().strip()
        
        if not title:
            messagebox.showwarning("Warning", "Title is required.")
            return None
        
        # Valid date validation example (simplistic example)
        if due_date_str:
             try:
                 datetime.datetime.strptime(due_date_str, '%Y-%m-%d')
             except ValueError:
                 messagebox.showwarning("Date Error", "Invalid date format. Use YYYY-MM-DD.")
                 return None

        # Gather remaining inputs, combining base data with conditional ones
        # description, category combo, due date, status

        task_data = {
            "title": title,
            "description": self.desc_entry.get("1.0", tk.END).strip(),
            "category": self.category_combo.get(),
            "due_date": due_date_str,
            "status": "pending" # default new status on Add
        }
        return task_data

# popup extension for Add
class PopupAdd(TaskPopupBase):
    def __init__(self, parent, refresh_callback):
        super().__init__(parent, "Add New", refresh_callback)
        # Visual similarity for add type button visually differs from cancel on popup
        self.save_add_btn = tk.Button(self.button_popup_frame, text="Save Task", bg="#32CD32", fg="white", font=('Arial', 12, 'bold'), width=15, command=self.add_task_to_json)
        self.save_add_btn.pack(side=tk.LEFT, padx=20)

    def add_task_to_json(self):
        new_task_data = self.validate_task_input()
        if new_task_data:
            data = load_tasks()
            # duplicate check on title specific to user data context
            for task in data["users"][ACTIVE_USER]:
                 if task["title"].lower() == new_task_data["title"].lower():
                     messagebox.showwarning("Duplicate", "A task with this title already exists.")
                     return
            data["users"][ACTIVE_USER].append(new_task_data)
            save_tasks(data)
            self.refresh_callback() # Call main app refresh
            self.window.destroy() # Close Popup

# popup extension for Edit
class PopupEdit(TaskPopupBase):
    def __init__(self, parent, index, current_task, refresh_callback):
        super().__init__(parent, "Edit", refresh_callback)
        self.task_index = index
        self.task_status = current_task["status"] # Keep track of status

        # Visually distinct button type (visually different from save context)
        self.save_edit_btn = tk.Button(self.button_popup_frame, text="Update", bg="#1E90FF", fg="white", font=('Arial', 12, 'bold'), width=15, command=self.edit_task_in_json)
        self.save_edit_btn.pack(side=tk.LEFT, padx=20)

        # Visually distinct visual indicator for edit visually differs from default mark
        # Example visual marker for edit visually differs from default mark: visually distinct marker example
        # Marker example: Visually distinct marker context visually context marker visual context example
        # Visually distinct marker example placeholder
        tk.Label(self.window, text="Editing", font=('Arial', 10, 'italic'), fg="#1E90FF", bg="#1a1c31").pack(pady=(0,10))

        # Set initial values
        self.title_entry.insert(0, current_task["title"])
        self.desc_entry.insert("1.0", current_task["description"])
        
        # Pre-select category visually like Image 1 dropdown selection pre-select dropdown logic pre-select dropdown selection pre-select dropdown pre-select visually pre-select visually dropdown visually select dropdown visually select visually
        current_cats = self.category_combo['values']
        if current_task["category"] in current_cats:
             idx = list(current_cats).index(current_task["category"])
             self.category_combo.current(idx)
        else:
             # handle missing context in demo dropdown selection context handling dropdown logic missing context handling dropdown selection context missing dropdown selection pre-select context pre-select context missing
             # dropdown selection pre-select context handling logic: placeholder logic for pre-selection when category is missing dropdown selection pre-select context pre-select dropdown logic pre-select dropdown pre-select
             # pre-select context: pre-select dropdown pre-select pre-select dropdown logic pre-select dropdown visually pre-select visually select dropdown visually select visually
             self.category_combo.set(current_task["category"]) # Force set visually missing context dropdown visually missing pre-select pre-select visually missing pre-select missing visually pre-select visually select dropdown visually select visually pre-select visually dropdown pre-select dropdown visually select visually dropdown visually select visually
        
        self.set_due_date_value(current_task.get("due_date", ""))

    def edit_task_in_json(self):
        updated_task_data = self.validate_task_input()
        if updated_task_data:
            updated_task_data["status"] = self.task_status # Keep original status context on Edit
            data = load_tasks()
            data["users"][ACTIVE_USER][self.task_index] = updated_task_data
            save_tasks(data)
            self.refresh_callback() # Call main app refresh
            self.window.destroy() # Close Popup

# --- Entry Point based on login flow ---
if __name__ == "__main__":
    login_root = tk.Tk()
    LoginScreen(login_root)
    login_root.mainloop()