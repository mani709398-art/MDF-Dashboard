# Live MDF Dashboard - Continuous Slack Monitoring with Real-time Updates
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from slack_sdk import WebClient
from dotenv import load_dotenv

# Import email service
from email_service import (
    start_email_scheduler, stop_email_scheduler, get_scheduler_status,
    update_email_config, send_mdf_report, test_email_connection,
    generate_html_report, EMAIL_CONFIG
)

load_dotenv()

app = Flask(__name__)
CORS(app)
slack = WebClient(token=os.getenv('SLACK_BOT_TOKEN'))

# Global cache for live data - updated continuously
LIVE_DATA_CACHE = {
    'MAA4': {'visits': [], 'last_update': None},
    'CJB1': {'visits': [], 'last_update': None},
    'BLR4': {'visits': [], 'last_update': None}
}
CACHE_LOCK = threading.Lock()
MONITORING_ACTIVE = False

# Site configurations
SITES = {
    'MAA4': {
        'name': 'MAA4 MDF',
        'location': 'MAA4-1.2.00-L0 MDF RM',
        'channel_id': 'C03GA4EB77T'
    },
    'CJB1': {
        'name': 'CJB1 MDF',
        'location': 'CJB1 MDF Room',
        'channel_id': 'C03FQJZAAHL'
    },
    'BLR4': {
        'name': 'BLR4 MDF',
        'location': 'BLR4 MDF Room',
        'channel_id': 'C03FYMHAMNJ'
    }
}

# IST Timezone offset (UTC+5:30)
IST_OFFSET = timedelta(hours=5, minutes=30)

def utc_to_ist(utc_dt):
    """Convert UTC datetime to IST"""
    return utc_dt + IST_OFFSET

def timestamp_to_ist(ts):
    """Convert Unix timestamp (UTC) to IST datetime"""
    utc_dt = datetime.utcfromtimestamp(ts)
    return utc_to_ist(utc_dt)

def format_ist_time(dt):
    """Format datetime to IST with AM/PM format"""
    # Format: DD-MMM-YYYY hh:mm AM/PM IST
    return dt.strftime('%d-%b-%Y %I:%M %p IST')

def format_ist_time_short(dt):
    """Format datetime to short IST with AM/PM format (for display)"""
    # Format: hh:mm AM/PM
    return dt.strftime('%I:%M %p')

def extract_engineer_name(text, original_text):
    """Extract engineer name from Slack message text"""
    import re
    
    # Try to extract from Slack mention format: <@U12345|username> or <@U12345>
    mention_match = re.search(r'<@[A-Z0-9]+\|([^>]+)>', original_text)
    if mention_match:
        return mention_match.group(1).lower()
    
    # Try to extract from format like "Engineer: username" or "engineer username"
    eng_match = re.search(r'(?:engineer|eng|user)[:\s]+([a-zA-Z0-9_-]+)', text.lower())
    if eng_match:
        return eng_match.group(1).lower()
    
    # Try to extract from format like "username entered/exited"
    action_match = re.search(r'([a-zA-Z0-9_-]+)\s+(?:entered|exited|enter|exit|left)', text.lower())
    if action_match:
        name = action_match.group(1).lower()
        # Filter out common non-name words
        if name not in ['has', 'have', 'the', 'mdf', 'room', 'engineer', 'i', 'he', 'she', 'they']:
            return name
    
    # Try to extract username patterns commonly used in login IDs (like gmanisel, saswith, etc.)
    # Look for words that look like login IDs (all lowercase, no spaces)
    words = re.findall(r'\b([a-z][a-z0-9]{3,15})\b', text.lower())
    # Filter out common words
    common_words = {'enter', 'entered', 'exit', 'exited', 'left', 'mdf', 'room', 'the', 'has', 'have', 
                   'from', 'into', 'out', 'with', 'engineer', 'this', 'that', 'for', 'and', 'are',
                   'was', 'were', 'been', 'being', 'will', 'would', 'could', 'should', 'just', 'now',
                   'today', 'time', 'visit', 'entry', 'access', 'door', 'acknowledged', 'engg'}
    for word in words:
        if word not in common_words and len(word) >= 4:
            return word
    
    return 'unknown'

def get_slack_visits(site='MAA4'):
    """Fetch and parse visits from Slack RIGHT NOW for specified site"""
    try:
        # Get channel ID for selected site
        channel_id = SITES[site]['channel_id']
        
        # Get last 30 days of data
        oldest = (datetime.now() - timedelta(days=30)).timestamp()
        result = slack.conversations_history(channel=channel_id, oldest=str(oldest), limit=1000)
        messages = result.get('messages', [])
        
        # Parse visits
        visits = []
        current = {}
        
        for msg in reversed(messages):
            original_text = msg.get('text', '')
            text = original_text.lower()
            ts = float(msg.get('ts', 0))
            
            # Extract engineer name dynamically
            eng = extract_engineer_name(text, original_text)
            
            if 'enter' in text and 'mdf' in text:
                # Convert UTC timestamp to IST
                entry_ist = timestamp_to_ist(ts)
                current = {'eng': eng, 'entry': entry_ist, 'entry_ts': ts}
            elif ('exit' in text or 'left' in text) and current.get('eng') == eng:
                dur = int((ts - current['entry_ts']) / 60)
                entry_dt = current['entry']
                exit_dt = timestamp_to_ist(ts)
                visits.append({
                    'engineer': eng,
                    'entry': entry_dt.strftime('%d-%b-%Y %I:%M %p'),
                    'exit': exit_dt.strftime('%d-%b-%Y %I:%M %p'),
                    'entry_time': entry_dt.strftime('%I:%M %p'),
                    'exit_time': exit_dt.strftime('%I:%M %p'),
                    'duration': dur,
                    'date': entry_dt.strftime('%Y-%m-%d'),
                    'date_display': entry_dt.strftime('%d-%b-%Y'),
                    'timestamp': current['entry_ts'],  # Keep original timestamp for sorting
                    'entry_datetime': entry_dt.strftime('%Y-%m-%d %H:%M:%S')  # Sortable datetime string
                })
                current = {}
        
        print(f"✅ Fetched {len(visits)} visits from Slack")
        return visits
    except Exception as e:
        print(f"❌ Error: {e}")
        return []

@app.route('/')
def index():
    response = app.make_response(render_template('dashboard_enhanced.html'))
    # Force browsers to always get the latest version (no caching)
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/api/chart-data')
def chart_data():
    """Fetch fresh data from Slack every time"""
    from flask import request
    site = request.args.get('site', 'MAA4')
    visits = get_slack_visits(site)
    
    if not visits:
        return jsonify({
            'summary': {'total_visits': 0, 'total_engineers': 0, 'total_duration_hours': 0, 'avg_duration_minutes': 0},
            'engineer_frequency': {'categories': [], 'data': []},
            'engineer_duration': {'categories': [], 'data': []},
            'daily_trend': {'categories': [], 'data': []},
            'distribution': []
        })
    
    # Calculate stats
    engs = list(set(v['engineer'] for v in visits))
    total_dur = sum(v['duration'] for v in visits)
    
    eng_stats = {}
    for v in visits:
        if v['engineer'] not in eng_stats:
            eng_stats[v['engineer']] = {'visits': 0, 'total': 0}
        eng_stats[v['engineer']]['visits'] += 1
        eng_stats[v['engineer']]['total'] += v['duration']
    
    daily = {}
    for v in visits:
        daily[v['date']] = daily.get(v['date'], 0) + 1
    
    eng_list = sorted(eng_stats.keys())
    
    return jsonify({
        'summary': {
            'total_visits': len(visits),
            'total_engineers': len(engs),
            'total_duration_hours': round(total_dur / 60, 1),
            'avg_duration_minutes': round(total_dur / len(visits), 1)
        },
        'engineer_frequency': {
            'categories': eng_list,
            'data': [eng_stats[e]['visits'] for e in eng_list]
        },
        'engineer_duration': {
            'categories': eng_list,
            'data': [round(eng_stats[e]['total'] / eng_stats[e]['visits'], 1) for e in eng_list]
        },
        'daily_trend': {
            'categories': sorted(daily.keys()),
            'data': [daily[d] for d in sorted(daily.keys())]
        },
        'distribution': [{'name': e, 'y': eng_stats[e]['visits']} for e in eng_list]
    })

@app.route('/api/refresh', methods=['POST'])
def refresh():
    from flask import request
    site = request.json.get('site', 'MAA4') if request.json else 'MAA4'
    visits = get_slack_visits(site)
    return jsonify({'status': 'success', 'visits': len(visits), 'site': site})

@app.route('/api/recent-visits')
def recent_visits():
    """Get detailed list of all visits with optional days filter"""
    from flask import request
    
    # Get parameters from query string
    days = int(request.args.get('days', 15))
    site = request.args.get('site', 'MAA4')
    
    visits = get_slack_visits(site)
    
    # Filter by date range
    cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    filtered_visits = [v for v in visits if v['date'] >= cutoff_date]
    
    # Sort by timestamp (most recent first) - using full datetime for accurate sorting
    sorted_visits = sorted(filtered_visits, key=lambda x: x.get('timestamp', 0), reverse=True)
    
    # Add status and acknowledgments
    for v in sorted_visits:
        v['status'] = 'Completed'
        v['acknowledgments'] = 'Engg acknowledged'
    
    print(f"📋 Returning {len(sorted_visits)} visits for {site} - last {days} days")
    return jsonify(sorted_visits)

@app.route('/api/sites')
def get_sites():
    """Return available sites"""
    return jsonify(SITES)

def continuous_slack_monitor():
    """Background thread that continuously monitors Slack for all sites"""
    global MONITORING_ACTIVE
    MONITORING_ACTIVE = True
    
    print("🔄 Starting continuous Slack monitoring...")
    print("📡 Monitoring MAA4, CJB1, and BLR4 channels every 30 seconds")
    
    while MONITORING_ACTIVE:
        try:
            # Update cache for all sites
            for site in ['MAA4', 'CJB1', 'BLR4']:
                visits = get_slack_visits(site)
                
                with CACHE_LOCK:
                    LIVE_DATA_CACHE[site]['visits'] = visits
                    LIVE_DATA_CACHE[site]['last_update'] = datetime.now()
                
                print(f"🔄 [{datetime.now().strftime('%H:%M:%S')}] Updated {site}: {len(visits)} visits")
            
            # Wait 30 seconds before next update
            time.sleep(30)
            
        except Exception as e:
            print(f"❌ Monitoring error: {e}")
            time.sleep(60)  # Wait longer on error

def start_background_monitoring():
    """Start the background monitoring thread"""
    monitor_thread = threading.Thread(target=continuous_slack_monitor, daemon=True)
    monitor_thread.start()
    print("✅ Background monitoring started")

@app.route('/api/live-status')
def live_status():
    """Return monitoring status and last update times"""
    with CACHE_LOCK:
        status = {
            'monitoring_active': MONITORING_ACTIVE,
            'sites': {}
        }
        for site in ['MAA4', 'CJB1', 'BLR4']:
            last_update = LIVE_DATA_CACHE[site]['last_update']
            status['sites'][site] = {
                'last_update': last_update.strftime('%Y-%m-%d %H:%M:%S') if last_update else 'Never',
                'cached_visits': len(LIVE_DATA_CACHE[site]['visits'])
            }
    return jsonify(status)


# ============================================================================
# EMAIL API ENDPOINTS
# ============================================================================

@app.route('/api/email/status')
def email_status():
    """Get email scheduler status"""
    return jsonify(get_scheduler_status())


@app.route('/api/email/config', methods=['GET', 'POST'])
def email_config():
    """Get or update email configuration"""
    if request.method == 'GET':
        # Return current config (excluding sensitive data)
        return jsonify({
            'smtp_server': EMAIL_CONFIG['smtp_server'],
            'smtp_port': EMAIL_CONFIG['smtp_port'],
            'sender_email': EMAIL_CONFIG['sender_email'],
            'recipients': EMAIL_CONFIG['recipients'],
            'daily_report_time': EMAIL_CONFIG['daily_report_time'],
            'weekly_report_day': EMAIL_CONFIG['weekly_report_day'],
            'weekly_report_time': EMAIL_CONFIG['weekly_report_time'],
            'enabled': EMAIL_CONFIG['enabled']
        })
    else:
        # Update config
        config_updates = request.json
        updated = update_email_config(config_updates)
        return jsonify({
            'status': 'success',
            'message': 'Configuration updated',
            'config': {
                'recipients': updated['recipients'],
                'daily_report_time': updated['daily_report_time'],
                'weekly_report_day': updated['weekly_report_day'],
                'weekly_report_time': updated['weekly_report_time'],
                'enabled': updated['enabled']
            }
        })


@app.route('/api/email/send-now', methods=['POST'])
def send_email_now():
    """Send email report immediately"""
    data = request.json or {}
    site = data.get('site', 'MAA4')
    report_type = data.get('report_type', 'daily')
    days = int(data.get('days', 1 if report_type == 'daily' else 7))
    recipients = data.get('recipients')  # Optional: override default recipients
    
    # Get visits
    visits = get_slack_visits(site)
    
    # Filter by days
    cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    filtered_visits = [v for v in visits if v.get('date', '') >= cutoff]
    
    # Send report
    success, message = send_mdf_report(filtered_visits, site, report_type, days, recipients)
    
    return jsonify({
        'status': 'success' if success else 'error',
        'message': message,
        'site': site,
        'report_type': report_type,
        'visits_included': len(filtered_visits)
    })


@app.route('/api/email/test', methods=['POST'])
def test_email():
    """Test email connection"""
    success, message = test_email_connection()
    return jsonify({
        'status': 'success' if success else 'error',
        'message': message
    })


@app.route('/api/email/preview')
def preview_email():
    """Preview email report HTML"""
    site = request.args.get('site', 'MAA4')
    report_type = request.args.get('report_type', 'daily')
    days = int(request.args.get('days', 1 if report_type == 'daily' else 7))
    
    # Get visits
    visits = get_slack_visits(site)
    
    # Filter by days
    cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    filtered_visits = [v for v in visits if v.get('date', '') >= cutoff]
    
    # Generate HTML preview
    html = generate_html_report(filtered_visits, site, report_type, days)
    
    return html, 200, {'Content-Type': 'text/html'}


@app.route('/api/email/scheduler/start', methods=['POST'])
def start_scheduler():
    """Start the email scheduler"""
    start_email_scheduler(get_slack_visits)
    return jsonify({
        'status': 'success',
        'message': 'Email scheduler started'
    })


@app.route('/api/email/scheduler/stop', methods=['POST'])
def stop_scheduler():
    """Stop the email scheduler"""
    stop_email_scheduler()
    return jsonify({
        'status': 'success',
        'message': 'Email scheduler stopped'
    })


if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 8880))
    print("=" * 70)
    print(f"🚀 Live MDF Dashboard - Port {port}")
    print("📡 Continuous Slack Monitoring Enabled")
    print("🔄 Auto-updates every 30 seconds")
    print(f"🌐 Access at: http://localhost:{port}")
    print("=" * 70)
    
    # Start background monitoring before running the app
    start_background_monitoring()
    
    # Start email scheduler if enabled
    if EMAIL_CONFIG['enabled']:
        print("📧 Starting email scheduler...")
        start_email_scheduler(get_slack_visits)
    else:
        print("📧 Email notifications disabled (set EMAIL_ENABLED=true to enable)")
    
    print("=" * 70)
    
    # Run Flask app
    # Use debug=True for development (auto-reloads on code/template changes)
    # Set FLASK_DEBUG=true in .env to enable
    debug_mode = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug_mode, threaded=True, use_reloader=debug_mode)
