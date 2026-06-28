# Multi-University LMS Dashboard 🎓

A beautiful, modern desktop application for accessing multiple university LMS systems in Lahore with a unified interface.

## Features ✨

- **Multi-University Support**: Access FAST, UCP, UoL, PU, UMT and more LMS systems
- **Beautiful Dark UI**: Modern tkinter-based GUI with professional styling
- **Dynamic Login**: Works with any username/password combination
- **Smart Caching**: 10-hour session caching - login once per day
- **Dashboard Tabs**:
  - **Overview**: Statistics and assignments due this week
  - **Courses**: All enrolled courses with grades
  - **Assignments**: Detailed assignment status and deadlines
- **Urgency Indicators**: Color-coded status (✓ submitted, ○ pending, ! overdue)
- **Real-time Countdowns**: Know exactly how long until deadlines

## Supported Universities 🏫

- **UMT** - University of Management & Technology (lms.umt.edu.pk)
- **FAST** - National University of Computer & Emerging Sciences (lms.nu.edu.pk)
- **UCP** - University of Central Punjab (lms.ucp.edu.pk)
- **UoL** - University of Lahore (lms.uol.edu.pk)
- **PU** - Punjab University (lms.pu.edu.pk)

## Installation 🚀

### Requirements
- Python 3.7+
- `requests` library

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/umt_lms.git
cd umt_lms
```

2. Install dependencies:
```bash
pip install requests
```

3. Run the application:
```bash
python lms_dashboard.py
```

## Usage 📖

1. Launch the application
2. Select your university from the dropdown
3. Enter your username (any format your university uses)
4. Enter your password
5. Click **Login**
6. Browse your courses, grades, and assignments

## How It Works ⚙️

- Connects to your university's Moodle LMS via REST API
- Authenticates securely and caches tokens
- Fetches enrolled courses, grades, and assignments
- Displays comprehensive dashboard with real-time data
- Indicators show submission status and deadlines

## Files

- **`lms_dashboard.py`** - Main GUI application
- **`umt_lms (1).py`** - Original terminal-based version

## Cache

Session tokens are cached in `~/.lms_dashboard_cache/` for 10 hours. This means:
- First login: Full authentication required
- Subsequent logins (within 10h): Instant access, no password needed
- After 10 hours: Re-authentication required

Each university + username combination has its own cache.

## Security 🔒

- Passwords are **never saved** to disk
- Only authentication tokens are cached (expires in 10 hours)
- No credentials stored in plain text
- Sensitive data passed only through secure HTTPS connections

## Adding More Universities 🏢

To add another university, edit `UNIVERSITIES` in `lms_dashboard.py`:

```python
UNIVERSITIES = {
    "Your University Name": {
        "base_url": "https://lms.youruniversity.edu.pk",
        "color": "#1F77B4",
        "accent": "#FF7F0E"
    },
    # ... existing universities
}
```

## Screenshots 📸

### Login Screen
- Clean university selection
- Empty username field for flexibility
- Secure password input

### Dashboard Overview
- Statistics: Courses, Submitted, Pending, Overdue
- Due This Week section
- Quick glance at urgent assignments

### Courses Tab
- List of all enrolled courses
- Grades display
- Assignment count per course

### Assignments Tab
- Detailed assignment list grouped by course
- Status badges (Submitted, Pending, Overdue)
- Due dates with countdown timers
- Color-coded urgency

## Troubleshooting 🔧

### Login Failed
- Verify username and password are correct
- Ensure university is properly selected
- Check your internet connection

### No Courses/Assignments Showing
- Wait a moment for data to load
- Check if you're actually enrolled in courses
- Try logging out and logging back in

### GUI Not Appearing
- Ensure tkinter is installed: `pip install tk`
- On Linux: `sudo apt-get install python3-tk`

## Contributing 🤝

Feel free to fork, submit issues, and create pull requests to improve this project!

## License 📄

MIT License - feel free to use and modify

## Disclaimer ⚠️

This is an unofficial tool. Use at your own risk. Always respect your university's terms of service.

## Support 💬

For issues, feature requests, or questions, please open an issue on GitHub.

---

**Made with ❤️ for students in Lahore**
