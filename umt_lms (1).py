"""
UMT LMS Dashboard — Upgraded (Windows-safe)
"""

import requests
from datetime import datetime
import sys
import os
import json
import time
from collections import defaultdict

BASE        = "https://lms.umt.edu.pk"
USERNAME    = "F2024376452"
TOKEN_CACHE = os.path.join(os.path.expanduser("~"), ".umt_lms_cache.json")
TOKEN_TTL_H = 10


# ── ANSI colours ──────────────────────────────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    CYAN   = "\033[96m"
    WHITE  = "\033[97m"

def clr(color, text):
    return f"{color}{text}{C.RESET}"

def header(title, w=62):
    bar = clr(C.CYAN + C.BOLD, "=" * w)
    print(bar)
    print(clr(C.CYAN + C.BOLD, f"  {title}"))
    print(bar)

def sub(title, w=62):
    print(clr(C.BOLD, f"\n  {title}"))
    print(clr(C.DIM, "  " + "-" * (w - 2)))


# ── Password input (works everywhere on Windows) ──────────
def get_password(prompt="  Password: "):
    """getpass fails in some Windows terminals — this always works."""
    if os.name == "nt":
        # Windows: use msvcrt for char-by-char masked input
        import msvcrt
        print(prompt, end="", flush=True)
        chars = []
        while True:
            ch = msvcrt.getch()
            if ch in (b"\r", b"\n"):   # Enter
                print()
                break
            elif ch == b"\x03":        # Ctrl-C
                print()
                raise KeyboardInterrupt
            elif ch == b"\x08":        # Backspace
                if chars:
                    chars.pop()
                    print("\b \b", end="", flush=True)
            elif ch == b"\x00" or ch == b"\xe0":
                msvcrt.getch()         # swallow special keys (arrows etc.)
            else:
                try:
                    chars.append(ch.decode("utf-8"))
                    print("*", end="", flush=True)
                except Exception:
                    pass
        return "".join(chars)
    else:
        # Unix: getpass works fine
        import getpass
        return getpass.getpass(prompt)


# ── API helper ────────────────────────────────────────────
def api(token, func, **params):
    try:
        r = requests.get(
            f"{BASE}/webservice/rest/server.php",
            params={"wstoken": token, "wsfunction": func,
                    "moodlewsrestformat": "json", **params},
            timeout=15,
        )
        return r.json()
    except Exception as e:
        print(clr(C.RED, f"  ! API error [{func}]: {e}"))
        return {}


# ── Token cache ───────────────────────────────────────────
def _load_cache():
    try:
        if not os.path.exists(TOKEN_CACHE):
            return None
        with open(TOKEN_CACHE) as f:
            d = json.load(f)
        if (time.time() - d["saved_at"]) / 3600 > TOKEN_TTL_H:
            return None
        return d["token"]
    except Exception:
        return None

def _save_cache(token):
    try:
        with open(TOKEN_CACHE, "w") as f:
            json.dump({"token": token, "saved_at": time.time()}, f)
    except Exception:
        pass

def get_token():
    cached = _load_cache()
    if cached:
        probe = api(cached, "core_webservice_get_site_info")
        if "userid" in probe:
            print(clr(C.DIM, "  Resumed cached session (no login needed)\n"))
            return cached

    print(f"\n  Logging in as: {USERNAME}")
    password = get_password("  Password (hidden): ")

    print(clr(C.DIM, "\n  Authenticating..."))
    try:
        resp = requests.get(
            f"{BASE}/login/token.php",
            params={"username": USERNAME, "password": password,
                    "service": "moodle_mobile_app"},
            timeout=15,
        ).json()
    except Exception as e:
        print(clr(C.RED, f"\n  No connection: {e}"))
        input("\n  Press Enter to exit...")
        sys.exit(1)

    if "token" not in resp:
        print(clr(C.RED, f"\n  Login failed: {resp.get('error', 'Wrong password?')}"))
        input("\n  Press Enter to exit...")
        sys.exit(1)

    _save_cache(resp["token"])
    print(clr(C.GREEN, "  Logged in!\n"))
    return resp["token"]


# ── Time helpers ──────────────────────────────────────────
def fmt_date(ts):
    if not ts:
        return clr(C.DIM, "No due date")
    return datetime.fromtimestamp(ts).strftime("%d %b %Y, %I:%M %p")

def countdown(due_ts):
    if not due_ts:
        return ""
    secs = (datetime.fromtimestamp(due_ts) - datetime.now()).total_seconds()
    if secs < 0:
        hrs = abs(secs) / 3600
        return clr(C.RED, f"  {int(hrs)}h overdue" if hrs < 24 else f"  {int(hrs//24)}d overdue")
    if secs < 86_400:
        return clr(C.RED + C.BOLD, f"  !! {int(secs/3600)}h left!")
    if secs < 3 * 86_400:
        return clr(C.YELLOW, f"  ! {int(secs//86400)}d left")
    return clr(C.DIM, f"  {int(secs//86400)}d left")

def urgency_key(due_ts, status):
    if status == "submitted": return 9_999_999
    if not due_ts:            return 9_999_998
    return due_ts


# ── Grades ────────────────────────────────────────────────
def fetch_grades(token, user_id):
    data = api(token, "gradereport_overview_get_course_grades", userid=user_id)
    return {g["courseid"]: g.get("grade", "-") for g in data.get("grades", [])}


# ── Main ──────────────────────────────────────────────────
def main():
    # Enable ANSI on Windows 10+
    if os.name == "nt":
        os.system("color")

    print()
    header("UMT LMS Dashboard  -  Quick Info Extractor")
    print()

    token = get_token()

    info    = api(token, "core_webservice_get_site_info")
    user_id = info.get("userid")
    if not user_id:
        print(clr(C.RED, "  Could not get user info. Clearing cache."))
        os.path.exists(TOKEN_CACHE) and os.remove(TOKEN_CACHE)
        input("\n  Press Enter to exit...")
        sys.exit(1)

    print(clr(C.BOLD, f"  {info.get('fullname', 'N/A')}") +
          clr(C.DIM,  f"   ({USERNAME})"))
    print(clr(C.DIM,  f"  {info.get('sitename', 'UMT LMS')}"))

    courses = api(token, "core_enrol_get_users_courses", userid=user_id)
    if isinstance(courses, dict) and "exception" in courses:
        print(clr(C.RED, f"\n  {courses.get('message')}"))
        input("\n  Press Enter to exit...")
        sys.exit(1)

    grades = fetch_grades(token, user_id)

    sub(f"Enrolled Courses ({len(courses)})")
    for i, course in enumerate(courses, 1):
        grade     = grades.get(course["id"], "-")
        grade_str = f"   {clr(C.CYAN, 'Grade: ' + str(grade))}" if grade != "-" else ""
        print(f"    {clr(C.DIM, str(i).rjust(2) + '.')}  {course['fullname']}{grade_str}")

    now_ts     = datetime.now().timestamp()
    week_later = now_ts + 7 * 86_400
    by_course  = defaultdict(list)
    upcoming   = []
    total_submitted = total_pending = total_overdue = 0

    for course in courses:
        cid   = course["id"]
        cname = course["fullname"]
        data  = api(token, "mod_assign_get_assignments", **{"courseids[0]": cid})
        blocks = data.get("courses", [])
        if not blocks:
            continue

        for a in blocks[0].get("assignments", []):
            due = a.get("duedate", 0)
            try:
                sd      = api(token, "mod_assign_get_submission_status", assignid=a["id"])
                attempt = sd.get("lastattempt", {})
                sub_obj = attempt.get("submission", {})
                status  = sub_obj.get("status", "notsubmitted") if sub_obj else "notsubmitted"
            except Exception:
                status = "unknown"

            overdue = bool(due and due < now_ts and status != "submitted")

            if status == "submitted":
                total_submitted += 1
            elif overdue:
                total_overdue += 1
                total_pending += 1
            else:
                total_pending += 1
                if due and due < week_later:
                    upcoming.append({"course": cname, "name": a["name"], "due": due})

            by_course[cname].append({"name": a["name"], "due": due,
                                     "status": status, "overdue": overdue})

    if upcoming:
        upcoming.sort(key=lambda x: x["due"])
        sub(f"Due This Week  ({len(upcoming)})")
        for u in upcoming:
            hrs = (u["due"] - now_ts) / 3600
            badge = clr(C.RED + C.BOLD, f"!! {int(hrs)}h left ") if hrs < 24 \
                    else clr(C.YELLOW,   f"!  {int(hrs//24)}d left")
            print(f"    {badge}   {u['name']}")
            print(clr(C.DIM, f"               {u['course']}"))
            print(clr(C.DIM, f"               Due: {fmt_date(u['due'])}"))

    print()
    header("All Assignments")

    for cname, assignments in by_course.items():
        assignments.sort(key=lambda x: urgency_key(x["due"], x["status"]))
        print(f"\n  {clr(C.CYAN + C.BOLD, cname)}")
        print(clr(C.DIM, "  " + "-" * 58))

        for a in assignments:
            status, due, overdue = a["status"], a["due"], a["overdue"]
            if status == "submitted":
                tag, time_str = clr(C.GREEN,  "Submitted"), ""
            elif overdue:
                tag, time_str = clr(C.RED,    "OVERDUE  "), countdown(due)
            else:
                tag, time_str = clr(C.YELLOW, "Pending  "), countdown(due)

            print(f"    [{tag}] {a['name']}")
            print(f"              Due: {fmt_date(due)}{time_str}")

    print()
    header("Summary")
    print(f"  Courses        : {clr(C.WHITE,  str(len(courses)))}")
    print(f"  Submitted      : {clr(C.GREEN,  str(total_submitted))}")
    print(f"  Pending        : {clr(C.YELLOW, str(total_pending - total_overdue))}")
    print(f"  Overdue        : {clr(C.RED,    str(total_overdue))}")
    print(f"  Unsubmitted    : {clr(C.YELLOW if total_pending else C.GREEN, str(total_pending))}")
    if upcoming:
        print(f"  Due This Week  : {clr(C.YELLOW + C.BOLD, str(len(upcoming)))}")
    print(clr(C.CYAN + C.BOLD, "=" * 62))
    print(clr(C.DIM, "\n  Session cached for 10h — next run skips login.\n"))

    input("  Press Enter to close...")


if __name__ == "__main__":
    main()
