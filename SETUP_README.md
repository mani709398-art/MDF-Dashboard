# MDF Dashboard - Setup & Installation Guide

## Quick Start (Copy & Run)

### Step 1: Copy Required Files
Copy these files/folders to your target directory:
```
MDF Tracking/
├── live_dashboard.py          # Main application
├── email_service.py           # Email notification service
├── requirements.txt           # Python dependencies
├── .env.example               # Environment template
└── templates/
    └── dashboard_enhanced.html # Dashboard UI
```

### Step 2: Create Virtual Environment (Recommended)
```cmd
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```cmd
# If 'pip' works:
pip install -r requirements.txt

# If pip is not recognized, use this instead:
python -m pip install -r requirements.txt
```

### Step 4: Configure Environment
```cmd
# Windows
copy .env.example .env

# Linux/Mac  
cp .env.example .env
```

Edit `.env` file with your settings:
```env
# Required - Slack Configuration
SLACK_BOT_TOKEN=xoxb-your-bot-token-here

# Optional - Change port (default: 8880)
FLASK_PORT=100

# Optional - Email Configuration (for automatic reports)
EMAIL_ENABLED=false
SENDER_EMAIL=your-email@gmail.com
SENDER_PASSWORD=your-app-password
EMAIL_RECIPIENTS=recipient@example.com
DAILY_REPORT_TIME=09:00
```

### Step 5: Run the Dashboard
```cmd
python live_dashboard.py
```

### Step 6: Access Dashboard
Open browser: http://localhost:100 (or your configured port)

---

## Complete Installation Commands (Windows)

```cmd
# 1. Navigate to your project folder
cd C:\path\to\your\folder

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
venv\Scripts\activate

# 4. Install all dependencies (use python -m pip if pip not found)
python -m pip install -r requirements.txt

# 5. Copy and configure .env file
copy .env.example .env
notepad .env

# 6. Run the dashboard
python live_dashboard.py
```

---

## Complete Installation Commands (Linux/Mac)

```bash
# 1. Navigate to your project folder
cd /path/to/your/folder

# 2. Create virtual environment
python3 -m venv venv

# 3. Activate virtual environment
source venv/bin/activate

# 4. Install all dependencies
python3 -m pip install -r requirements.txt

# 5. Copy and configure .env file
cp .env.example .env
nano .env

# 6. Run the dashboard
python live_dashboard.py
```

---

## Requirements.txt Contents

The following packages will be installed:
```
slack-sdk==3.27.1       # Slack API integration
python-dotenv==1.0.0    # Environment variables
flask==3.0.0            # Web framework
flask-cors==4.0.0       # Cross-origin requests
requests==2.31.0        # HTTP requests
python-dateutil==2.8.2  # Date/time utilities
schedule==1.2.0         # Task scheduling (email reports)
boto3==1.34.34          # AWS SDK (optional)
botocore==1.34.34       # AWS core (optional)
```

---

## Minimum .env Configuration

```env
# Slack Token (Required)
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token

# Port (Optional, default: 8880)
FLASK_PORT=100
```

---

## Troubleshooting

### "Module not found" Error
```cmd
python -m pip install -r requirements.txt
```

### "Port already in use" Error
Change port in .env file:
```env
FLASK_PORT=8080
```

### "Slack API Error"
Check your SLACK_BOT_TOKEN in .env file

### Dashboard not updating
- Refresh browser (F5)
- Check if server is running
- Verify Slack token permissions

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard UI |
| `/api/chart-data` | GET | Summary statistics |
| `/api/recent-visits` | GET | Visit details |
| `/api/email/preview` | GET | Email report preview |
| `/api/email/send-now` | POST | Send email report |
| `/api/email/status` | GET | Email scheduler status |

---

## Contact
For issues, check the logs in the terminal where the server is running.