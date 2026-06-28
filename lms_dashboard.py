"""
Multi-University LMS Dashboard - Beautiful GUI
Supports: FAST, UCP, UoL, and other LMS systems in Lahore
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import requests
from datetime import datetime
import os
import json
import time
from collections import defaultdict
import threading

# ════════════════════════════════════════════════════════════════════
# UNIVERSITY CONFIGURATIONS
# ════════════════════════════════════════════════════════════════════

UNIVERSITIES = {
    "UMT - University of Management & Technology": {
        "base_url": "https://lms.umt.edu.pk",
        "color": "#1F77B4",
        "accent": "#FF7F0E"
    },
    "FAST - National University of Computer & Emerging Sciences": {
        "base_url": "https://lms.nu.edu.pk",
        "color": "#2CA02C",
        "accent": "#D62728"
    },
    "UCP - University of Central Punjab": {
        "base_url": "https://lms.ucp.edu.pk",
        "color": "#9467BD",
        "accent": "#8C564B"
    },
    "UoL - University of Lahore": {
        "base_url": "https://lms.uol.edu.pk",
        "color": "#E377C2",
        "accent": "#7F7F7F"
    },
    "PU - Punjab University": {
        "base_url": "https://lms.pu.edu.pk",
        "color": "#BCBD22",
        "accent": "#17BECF"
    },
}

TOKEN_TTL_H = 10


# ════════════════════════════════════════════════════════════════════
# MODERN DARK THEME COLORS
# ════════════════════════════════════════════════════════════════════

COLORS = {
    "bg_main": "#0d1117",
    "bg_secondary": "#161b22",
    "bg_tertiary": "#21262d",
    "text_primary": "#c9d1d9",
    "text_secondary": "#8b949e",
    "accent_blue": "#58a6ff",
    "accent_green": "#3fb950",
    "accent_red": "#f85149",
    "accent_yellow": "#d29922",
    "border": "#30363d",
}


# ════════════════════════════════════════════════════════════════════
# CACHE MANAGEMENT
# ════════════════════════════════════════════════════════════════════

def get_cache_path(uni_name, username):
    """Get unique cache path for each university/username combination"""
    cache_dir = os.path.join(os.path.expanduser("~"), ".lms_dashboard_cache")
    os.makedirs(cache_dir, exist_ok=True)
    safe_uni = "".join(c for c in uni_name if c.isalnum())
    return os.path.join(cache_dir, f"{safe_uni}_{username}.json")


def load_cache(uni_name, username):
    """Load cached token if valid"""
    cache_path = get_cache_path(uni_name, username)
    try:
        if not os.path.exists(cache_path):
            return None
        with open(cache_path) as f:
            data = json.load(f)
        if (time.time() - data.get("saved_at", 0)) / 3600 <= TOKEN_TTL_H:
            return data.get("token")
    except Exception:
        pass
    return None


def save_cache(uni_name, username, token):
    """Save token to cache"""
    cache_path = get_cache_path(uni_name, username)
    try:
        with open(cache_path, "w") as f:
            json.dump({"token": token, "saved_at": time.time()}, f)
    except Exception:
        pass


# ════════════════════════════════════════════════════════════════════
# API FUNCTIONS
# ════════════════════════════════════════════════════════════════════

def api_call(base_url, token, func, **params):
    """Make API call to LMS"""
    try:
        response = requests.get(
            f"{base_url}/webservice/rest/server.php",
            params={
                "wstoken": token,
                "wsfunction": func,
                "moodlewsrestformat": "json",
                **params
            },
            timeout=15,
        )
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def authenticate(base_url, username, password):
    """Authenticate and get token"""
    try:
        response = requests.get(
            f"{base_url}/login/token.php",
            params={
                "username": username,
                "password": password,
                "service": "moodle_mobile_app"
            },
            timeout=15,
        )
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def verify_token(base_url, token):
    """Verify if token is valid"""
    result = api_call(base_url, token, "core_webservice_get_site_info")
    return "userid" in result, result


def fetch_user_info(base_url, token):
    """Get user information"""
    return api_call(base_url, token, "core_webservice_get_site_info")


def fetch_courses(base_url, token, user_id):
    """Get enrolled courses"""
    return api_call(base_url, token, "core_enrol_get_users_courses", userid=user_id)


def fetch_grades(base_url, token, user_id):
    """Get course grades"""
    data = api_call(base_url, token, "gradereport_overview_get_course_grades", userid=user_id)
    return {g["courseid"]: g.get("grade", "-") for g in data.get("grades", [])}


def fetch_assignments(base_url, token, course_id):
    """Get assignments for a course"""
    data = api_call(base_url, token, "mod_assign_get_assignments", **{"courseids[0]": course_id})
    return data.get("courses", [{}])[0].get("assignments", [])


def fetch_assignment_status(base_url, token, assign_id):
    """Get assignment submission status"""
    return api_call(base_url, token, "mod_assign_get_submission_status", assignid=assign_id)


# ════════════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ════════════════════════════════════════════════════════════════════

def format_date(timestamp):
    """Format Unix timestamp to readable date"""
    if not timestamp:
        return "No due date"
    try:
        return datetime.fromtimestamp(timestamp).strftime("%d %b %Y, %I:%M %p")
    except:
        return "Invalid date"


def get_time_remaining(due_timestamp):
    """Get formatted time remaining"""
    if not due_timestamp:
        return ""
    now = datetime.now().timestamp()
    diff = due_timestamp - now
    
    if diff < 0:
        hours = abs(diff) / 3600
        return f"{int(hours)}h overdue" if hours < 24 else f"{int(hours//24)}d overdue"
    elif diff < 86400:
        return f"{int(diff/3600)}h left"
    else:
        return f"{int(diff//86400)}d left"


def get_urgency_color(due_timestamp, status):
    """Get color based on urgency"""
    if status == "submitted":
        return COLORS["accent_green"]
    if not due_timestamp:
        return COLORS["text_secondary"]
    
    diff = due_timestamp - datetime.now().timestamp()
    if diff < 0:
        return COLORS["accent_red"]
    elif diff < 86400:
        return COLORS["accent_red"]
    elif diff < 3 * 86400:
        return COLORS["accent_yellow"]
    else:
        return COLORS["accent_blue"]


# ════════════════════════════════════════════════════════════════════
# MAIN GUI APPLICATION
# ════════════════════════════════════════════════════════════════════

class LMSDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Multi-University LMS Dashboard")
        self.root.geometry("1200x800")
        self.root.configure(bg=COLORS["bg_main"])
        
        # Set dark theme colors
        self.setup_styles()
        
        # Current session data
        self.current_uni = None
        self.current_base_url = None
        self.current_token = None
        self.current_user_id = None
        self.current_username = None
        self.current_uni_color = None
        
        self.courses = []
        self.assignments_data = {}
        
        # Build UI
        self.show_login_screen()
        
    def setup_styles(self):
        """Setup custom ttk styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors for ttk elements
        style.configure("TFrame", background=COLORS["bg_main"])
        style.configure("TLabel", background=COLORS["bg_main"], foreground=COLORS["text_primary"])
        style.configure("TButton", background=COLORS["bg_tertiary"], foreground=COLORS["text_primary"])
        style.configure("TCombobox", fieldbackground=COLORS["bg_tertiary"], foreground=COLORS["text_primary"])
        style.configure("TEntry", fieldbackground=COLORS["bg_tertiary"], foreground=COLORS["text_primary"])
        
        style.map("TButton",
                 foreground=[("active", COLORS["accent_blue"])],
                 background=[("active", COLORS["bg_secondary"])])

    def show_login_screen(self):
        """Display login screen"""
        self.clear_window()
        
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Centered login panel
        login_panel = ttk.Frame(main_frame)
        login_panel.pack(expand=True)
        
        # Title
        title = tk.Label(login_panel, text="LMS Dashboard", 
                        font=("Segoe UI", 36, "bold"),
                        fg=COLORS["accent_blue"], bg=COLORS["bg_main"])
        title.pack(pady=20)
        
        subtitle = tk.Label(login_panel, text="Multi-University Access",
                           font=("Segoe UI", 14),
                           fg=COLORS["text_secondary"], bg=COLORS["bg_main"])
        subtitle.pack(pady=(0, 40))
        
        # University selection
        uni_label = tk.Label(login_panel, text="Select University:",
                            font=("Segoe UI", 11, "bold"),
                            fg=COLORS["text_primary"], bg=COLORS["bg_main"])
        uni_label.pack(pady=(10, 5))
        
        self.uni_var = tk.StringVar()
        uni_combo = ttk.Combobox(login_panel, textvariable=self.uni_var,
                                values=list(UNIVERSITIES.keys()),
                                state="readonly", width=50,
                                font=("Segoe UI", 10))
        uni_combo.pack(pady=5)
        if list(UNIVERSITIES.keys()):
            uni_combo.current(0)
        
        # Username
        user_label = tk.Label(login_panel, text="Username:",
                             font=("Segoe UI", 11, "bold"),
                             fg=COLORS["text_primary"], bg=COLORS["bg_main"])
        user_label.pack(pady=(20, 5))
        
        self.username_entry = ttk.Entry(login_panel, width=50, font=("Segoe UI", 10))
        self.username_entry.pack(pady=5)
        self.username_entry.focus()
        
        # Password
        pass_label = tk.Label(login_panel, text="Password:",
                             font=("Segoe UI", 11, "bold"),
                             fg=COLORS["text_primary"], bg=COLORS["bg_main"])
        pass_label.pack(pady=(20, 5))
        
        self.password_entry = ttk.Entry(login_panel, width=50, show="*", font=("Segoe UI", 10))
        self.password_entry.pack(pady=5)
        self.password_entry.bind("<Return>", lambda e: self.login())
        
        # Login button
        login_btn = tk.Button(login_panel, text="Login",
                             font=("Segoe UI", 12, "bold"),
                             bg=COLORS["accent_blue"], fg=COLORS["bg_main"],
                             border=0, padx=40, pady=10,
                             cursor="hand2",
                             command=self.login)
        login_btn.pack(pady=30)
        
        # Status label
        self.status_label = tk.Label(login_panel, text="",
                                    font=("Segoe UI", 9),
                                    fg=COLORS["accent_yellow"], bg=COLORS["bg_main"])
        self.status_label.pack()

    def login(self):
        """Handle login"""
        uni = self.uni_var.get()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not uni or not username or not password:
            messagebox.showerror("Error", "Please fill all fields")
            return
        
        self.status_label.config(text="Authenticating...", fg=COLORS["accent_yellow"])
        self.root.update()
        
        # Run in thread to prevent GUI freeze
        threading.Thread(target=self._do_login, args=(uni, username, password), daemon=True).start()

    def _do_login(self, uni, username, password):
        """Perform login (runs in thread)"""
        try:
            base_url = UNIVERSITIES[uni]["base_url"]
            
            # Try cached token first
            cached_token = load_cache(uni, username)
            if cached_token:
                is_valid, info = verify_token(base_url, cached_token)
                if is_valid:
                    self._login_success(uni, username, cached_token, info)
                    return
            
            # Authenticate
            auth_result = authenticate(base_url, username, password)
            
            if "token" not in auth_result:
                error_msg = auth_result.get("error", "Invalid credentials")
                self.root.after(0, lambda: self._login_error(error_msg))
                return
            
            token = auth_result["token"]
            
            # Verify token
            info = api_call(base_url, token, "core_webservice_get_site_info")
            if "userid" not in info:
                self.root.after(0, lambda: self._login_error("Failed to get user info"))
                return
            
            # Save and proceed
            save_cache(uni, username, token)
            self._login_success(uni, username, token, info)
            
        except Exception as e:
            self.root.after(0, lambda: self._login_error(str(e)))

    def _login_success(self, uni, username, token, info):
        """Called on successful login"""
        self.current_uni = uni
        self.current_base_url = UNIVERSITIES[uni]["base_url"]
        self.current_token = token
        self.current_user_id = info.get("userid")
        self.current_username = username
        self.current_uni_color = UNIVERSITIES[uni]["color"]
        
        # Load dashboard
        self.root.after(0, self.show_dashboard)

    def _login_error(self, error_msg):
        """Called on login error"""
        self.status_label.config(text=f"Error: {error_msg}", fg=COLORS["accent_red"])
        messagebox.showerror("Login Failed", error_msg)

    def show_dashboard(self):
        """Display main dashboard"""
        self.clear_window()
        
        # Header
        self.create_header()
        
        # Main content with tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tabs
        self.overview_tab = ttk.Frame(self.notebook)
        self.courses_tab = ttk.Frame(self.notebook)
        self.assignments_tab = ttk.Frame(self.notebook)
        
        self.notebook.add(self.overview_tab, text="Overview")
        self.notebook.add(self.courses_tab, text="Courses")
        self.notebook.add(self.assignments_tab, text="Assignments")
        
        # Load data in thread
        self.status_label.config(text="Loading data...", fg=COLORS["accent_yellow"])
        threading.Thread(target=self._load_dashboard_data, daemon=True).start()

    def create_header(self):
        """Create header with user info"""
        header = tk.Frame(self.root, bg=self.current_uni_color, height=80)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        # Left side - user info
        left_frame = tk.Frame(header, bg=self.current_uni_color)
        left_frame.pack(side=tk.LEFT, padx=20, pady=15)
        
        title_text = f"Welcome, {self.current_username}!"
        title = tk.Label(left_frame, text=title_text,
                        font=("Segoe UI", 18, "bold"),
                        fg="white", bg=self.current_uni_color)
        title.pack(anchor=tk.W)
        
        uni_text = f"{self.current_uni}"
        uni_label = tk.Label(left_frame, text=uni_text,
                            font=("Segoe UI", 11),
                            fg="#cccccc", bg=self.current_uni_color)
        uni_label.pack(anchor=tk.W)
        
        # Right side - logout button
        right_frame = tk.Frame(header, bg=self.current_uni_color)
        right_frame.pack(side=tk.RIGHT, padx=20, pady=15)
        
        logout_btn = tk.Button(right_frame, text="Logout",
                              font=("Segoe UI", 10, "bold"),
                              bg="#333333", fg="white",
                              border=0, padx=20, pady=8,
                              cursor="hand2",
                              command=self.logout)
        logout_btn.pack()
        
        # Status label
        self.status_label = tk.Label(self.root, text="",
                                    font=("Segoe UI", 9),
                                    fg=COLORS["accent_yellow"], bg=COLORS["bg_main"])
        self.status_label.pack(pady=5)

    def _load_dashboard_data(self):
        """Load all dashboard data"""
        try:
            # Fetch courses
            self.courses = fetch_courses(self.current_base_url, self.current_token, self.current_user_id)
            if isinstance(self.courses, dict) and "exception" in self.courses:
                raise Exception(self.courses.get("message", "Failed to fetch courses"))
            
            # Fetch grades
            grades = fetch_grades(self.current_base_url, self.current_token, self.current_user_id)
            
            # Store grades with courses
            for course in self.courses:
                course["grade"] = grades.get(course["id"], "-")
            
            # Fetch assignments for each course
            self.assignments_data = {}
            now_ts = datetime.now().timestamp()
            week_later = now_ts + 7 * 86400
            
            for course in self.courses:
                assignments = fetch_assignments(self.current_base_url, self.current_token, course["id"])
                self.assignments_data[course["id"]] = []
                
                for assign in assignments:
                    try:
                        status_info = fetch_assignment_status(self.current_base_url, self.current_token, assign["id"])
                        attempt = status_info.get("lastattempt", {})
                        sub_obj = attempt.get("submission", {})
                        status = sub_obj.get("status", "notsubmitted") if sub_obj else "notsubmitted"
                    except:
                        status = "unknown"
                    
                    due = assign.get("duedate", 0)
                    overdue = bool(due and due < now_ts and status != "submitted")
                    
                    self.assignments_data[course["id"]].append({
                        "name": assign["name"],
                        "due": due,
                        "status": status,
                        "overdue": overdue,
                        "course": course["fullname"]
                    })
            
            # Update UI
            self.root.after(0, self.populate_tabs)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to load data: {str(e)}"))
            self.root.after(0, self.show_login_screen)

    def populate_tabs(self):
        """Populate dashboard tabs"""
        # Clear existing content
        for widget in self.overview_tab.winfo_children():
            widget.destroy()
        for widget in self.courses_tab.winfo_children():
            widget.destroy()
        for widget in self.assignments_tab.winfo_children():
            widget.destroy()
        
        # Overview tab
        self.create_overview_tab()
        
        # Courses tab
        self.create_courses_tab()
        
        # Assignments tab
        self.create_assignments_tab()
        
        self.status_label.config(text="Ready", fg=COLORS["accent_green"])

    def create_overview_tab(self):
        """Create overview tab"""
        canvas = tk.Canvas(self.overview_tab, bg=COLORS["bg_main"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.overview_tab, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Statistics
        stats_frame = tk.Frame(scrollable_frame, bg=COLORS["bg_secondary"])
        stats_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Count statistics
        total_submitted = sum(1 for c in self.assignments_data.values() for a in c if a["status"] == "submitted")
        total_pending = sum(1 for c in self.assignments_data.values() for a in c if a["status"] != "submitted" and not a["overdue"])
        total_overdue = sum(1 for c in self.assignments_data.values() for a in c if a["overdue"])
        
        stats = [
            ("Courses", len(self.courses), COLORS["accent_blue"]),
            ("Submitted", total_submitted, COLORS["accent_green"]),
            ("Pending", total_pending, COLORS["accent_yellow"]),
            ("Overdue", total_overdue, COLORS["accent_red"]),
        ]
        
        for label, count, color in stats:
            stat_box = tk.Frame(stats_frame, bg=COLORS["bg_tertiary"], relief=tk.FLAT)
            stat_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            stat_label = tk.Label(stat_box, text=label,
                                 font=("Segoe UI", 11),
                                 fg=COLORS["text_secondary"], bg=COLORS["bg_tertiary"])
            stat_label.pack(pady=(10, 2))
            
            stat_value = tk.Label(stat_box, text=str(count),
                                 font=("Segoe UI", 28, "bold"),
                                 fg=color, bg=COLORS["bg_tertiary"])
            stat_value.pack(pady=(2, 10))
        
        # Due assignments
        due_frame = tk.LabelFrame(scrollable_frame, text="Due This Week",
                                 font=("Segoe UI", 12, "bold"),
                                 bg=COLORS["bg_secondary"], fg=COLORS["text_primary"],
                                 relief=tk.FLAT, padx=10, pady=10)
        due_frame.pack(fill=tk.X, padx=10, pady=10)
        
        now_ts = datetime.now().timestamp()
        week_later = now_ts + 7 * 86400
        
        due_items = []
        for course_id, assignments in self.assignments_data.items():
            for assign in assignments:
                if assign["due"] and assign["due"] < week_later and assign["status"] != "submitted":
                    due_items.append(assign)
        
        due_items.sort(key=lambda x: x["due"])
        
        if due_items:
            for item in due_items[:5]:  # Show top 5
                item_frame = tk.Frame(due_frame, bg=COLORS["bg_tertiary"])
                item_frame.pack(fill=tk.X, pady=5)
                
                time_left = get_time_remaining(item["due"])
                time_color = get_urgency_color(item["due"], item["status"])
                
                time_label = tk.Label(item_frame, text=f"⏱ {time_left}",
                                     font=("Segoe UI", 10, "bold"),
                                     fg=time_color, bg=COLORS["bg_tertiary"])
                time_label.pack(side=tk.LEFT, padx=10, pady=5)
                
                name_label = tk.Label(item_frame, text=item["name"],
                                     font=("Segoe UI", 10),
                                     fg=COLORS["text_primary"], bg=COLORS["bg_tertiary"])
                name_label.pack(side=tk.LEFT, padx=5)
                
                course_label = tk.Label(item_frame, text=item["course"],
                                       font=("Segoe UI", 9),
                                       fg=COLORS["text_secondary"], bg=COLORS["bg_tertiary"])
                course_label.pack(side=tk.LEFT, padx=5)
        else:
            no_due = tk.Label(due_frame, text="No assignments due this week!",
                            font=("Segoe UI", 10),
                            fg=COLORS["accent_green"], bg=COLORS["bg_secondary"])
            no_due.pack(pady=20)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def create_courses_tab(self):
        """Create courses tab"""
        canvas = tk.Canvas(self.courses_tab, bg=COLORS["bg_main"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.courses_tab, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        for course in self.courses:
            course_card = tk.Frame(scrollable_frame, bg=COLORS["bg_tertiary"], relief=tk.FLAT)
            course_card.pack(fill=tk.X, padx=10, pady=8)
            
            # Course header
            header_frame = tk.Frame(course_card, bg=COLORS["bg_secondary"])
            header_frame.pack(fill=tk.X)
            
            course_name = tk.Label(header_frame, text=course["fullname"],
                                  font=("Segoe UI", 12, "bold"),
                                  fg=COLORS["accent_blue"], bg=COLORS["bg_secondary"])
            course_name.pack(side=tk.LEFT, padx=10, pady=10)
            
            grade = course.get("grade", "-")
            grade_label = tk.Label(header_frame, text=f"Grade: {grade}",
                                  font=("Segoe UI", 11, "bold"),
                                  fg=COLORS["accent_green"], bg=COLORS["bg_secondary"])
            grade_label.pack(side=tk.RIGHT, padx=10, pady=10)
            
            # Course details
            details_frame = tk.Frame(course_card, bg=COLORS["bg_tertiary"])
            details_frame.pack(fill=tk.X, padx=10, pady=10)
            
            short_name = tk.Label(details_frame, text=f"ID: {course['id']}",
                                 font=("Segoe UI", 9),
                                 fg=COLORS["text_secondary"], bg=COLORS["bg_tertiary"])
            short_name.pack(anchor=tk.W, pady=2)
            
            # Assignments count for this course
            assign_count = len(self.assignments_data.get(course["id"], []))
            assignments_label = tk.Label(details_frame, text=f"Assignments: {assign_count}",
                                        font=("Segoe UI", 9),
                                        fg=COLORS["text_secondary"], bg=COLORS["bg_tertiary"])
            assignments_label.pack(anchor=tk.W, pady=2)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def create_assignments_tab(self):
        """Create assignments tab"""
        canvas = tk.Canvas(self.assignments_tab, bg=COLORS["bg_main"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.assignments_tab, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Group by course
        for course in self.courses:
            assignments = self.assignments_data.get(course["id"], [])
            if not assignments:
                continue
            
            course_section = tk.LabelFrame(scrollable_frame, text=course["fullname"],
                                          font=("Segoe UI", 11, "bold"),
                                          bg=COLORS["bg_secondary"], fg=COLORS["accent_blue"],
                                          relief=tk.FLAT, padx=10, pady=10)
            course_section.pack(fill=tk.X, padx=10, pady=10)
            
            # Sort assignments by urgency
            assignments_sorted = sorted(assignments, 
                                       key=lambda x: (x["status"] != "submitted", 
                                                     x.get("due", 999999999)))
            
            for assign in assignments_sorted:
                assign_frame = tk.Frame(course_section, bg=COLORS["bg_tertiary"])
                assign_frame.pack(fill=tk.X, pady=5)
                
                # Status indicator
                if assign["status"] == "submitted":
                    status_icon = "✓"
                    status_color = COLORS["accent_green"]
                    status_text = "Submitted"
                elif assign["overdue"]:
                    status_icon = "!"
                    status_color = COLORS["accent_red"]
                    status_text = "OVERDUE"
                else:
                    status_icon = "○"
                    status_color = COLORS["accent_yellow"]
                    status_text = "Pending"
                
                status_label = tk.Label(assign_frame, text=status_icon,
                                       font=("Segoe UI", 14, "bold"),
                                       fg=status_color, bg=COLORS["bg_tertiary"],
                                       width=3)
                status_label.pack(side=tk.LEFT, padx=5)
                
                # Assignment details
                details_frame = tk.Frame(assign_frame, bg=COLORS["bg_tertiary"])
                details_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
                
                name_label = tk.Label(details_frame, text=assign["name"],
                                     font=("Segoe UI", 10),
                                     fg=COLORS["text_primary"], bg=COLORS["bg_tertiary"])
                name_label.pack(anchor=tk.W)
                
                due_date = format_date(assign["due"])
                time_left = get_time_remaining(assign["due"])
                due_label = tk.Label(details_frame, text=f"Due: {due_date} • {time_left}",
                                    font=("Segoe UI", 9),
                                    fg=COLORS["text_secondary"], bg=COLORS["bg_tertiary"])
                due_label.pack(anchor=tk.W)
                
                # Status badge
                status_badge = tk.Label(assign_frame, text=status_text,
                                       font=("Segoe UI", 9, "bold"),
                                       fg="white", bg=status_color,
                                       padx=8, pady=4, relief=tk.FLAT)
                status_badge.pack(side=tk.RIGHT, padx=5)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def logout(self):
        """Logout and return to login screen"""
        self.current_token = None
        self.show_login_screen()

    def clear_window(self):
        """Clear all widgets from window"""
        for widget in self.root.winfo_children():
            widget.destroy()


# ════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    root = tk.Tk()
    app = LMSDashboard(root)
    root.mainloop()
