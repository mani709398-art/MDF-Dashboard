"""
MDF Dashboard Email Service
Sends automatic email reports with MDF visit statistics
"""

import os
import smtplib
import schedule
import threading
import time
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from dotenv import load_dotenv

load_dotenv()

# Email Configuration
EMAIL_CONFIG = {
    'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
    'smtp_port': int(os.getenv('SMTP_PORT', 587)),
    'sender_email': os.getenv('SENDER_EMAIL', ''),
    'sender_password': os.getenv('SENDER_PASSWORD', ''),
    'recipients': os.getenv('EMAIL_RECIPIENTS', '').split(','),
    'daily_report_time': os.getenv('DAILY_REPORT_TIME', '09:00'),
    'weekly_report_day': os.getenv('WEEKLY_REPORT_DAY', 'monday'),
    'weekly_report_time': os.getenv('WEEKLY_REPORT_TIME', '09:00'),
    'enabled': os.getenv('EMAIL_ENABLED', 'false').lower() == 'true'
}

# Email scheduler status
SCHEDULER_STATUS = {
    'running': False,
    'last_daily_sent': None,
    'last_weekly_sent': None,
    'next_daily': None,
    'next_weekly': None
}


def generate_html_report(visits, site, report_type='daily', days=1):
    """Generate HTML email report for MDF visits"""
    
    # Calculate statistics
    total_visits = len(visits)
    total_duration = sum(v.get('duration', 0) for v in visits)
    avg_duration = total_duration / total_visits if total_visits > 0 else 0
    
    # Engineer breakdown
    eng_stats = {}
    for v in visits:
        eng = v.get('engineer', 'Unknown')
        if eng not in eng_stats:
            eng_stats[eng] = {'visits': 0, 'total_duration': 0}
        eng_stats[eng]['visits'] += 1
        eng_stats[eng]['total_duration'] += v.get('duration', 0)
    
    # Daily breakdown
    daily_breakdown = {}
    for v in visits:
        date = v.get('date', 'Unknown')
        daily_breakdown[date] = daily_breakdown.get(date, 0) + 1
    
    report_title = f"{'Daily' if report_type == 'daily' else 'Weekly'} MDF Report - {site}"
    period_text = f"Last {days} Day{'s' if days > 1 else ''}"
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: 'Amazon Ember', Arial, sans-serif;
                background-color: #f5f5f5;
                margin: 0;
                padding: 20px;
            }}
            .container {{
                max-width: 700px;
                margin: 0 auto;
                background: white;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                overflow: hidden;
            }}
            .header {{
                background: linear-gradient(135deg, #232F3E 0%, #37475A 100%);
                color: white;
                padding: 30px;
                text-align: center;
            }}
            .header h1 {{
                margin: 0;
                font-size: 24px;
            }}
            .header .subtitle {{
                color: #FF9900;
                margin-top: 10px;
                font-size: 14px;
            }}
            .content {{
                padding: 30px;
            }}
            .metrics-grid {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 15px;
                margin-bottom: 30px;
            }}
            .metric-card {{
                background: #f8f9fa;
                padding: 20px;
                border-radius: 8px;
                text-align: center;
            }}
            .metric-value {{
                font-size: 28px;
                font-weight: bold;
                color: #232F3E;
            }}
            .metric-label {{
                color: #666;
                font-size: 12px;
                text-transform: uppercase;
                margin-top: 5px;
            }}
            .section {{
                margin-bottom: 30px;
            }}
            .section h2 {{
                color: #232F3E;
                font-size: 18px;
                border-bottom: 3px solid #FF9900;
                padding-bottom: 10px;
                margin-bottom: 15px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
            }}
            th {{
                background: #232F3E;
                color: white;
                padding: 12px;
                text-align: left;
                font-size: 13px;
            }}
            td {{
                padding: 12px;
                border-bottom: 1px solid #eee;
                font-size: 13px;
            }}
            tr:hover {{
                background: #f8f9fa;
            }}
            .footer {{
                background: #f8f9fa;
                padding: 20px;
                text-align: center;
                color: #666;
                font-size: 12px;
            }}
            .highlight {{
                color: #FF9900;
                font-weight: bold;
            }}
            .badge {{
                display: inline-block;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: 600;
            }}
            .badge-success {{
                background: #D1F2EB;
                color: #00A650;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🏢 {report_title}</h1>
                <div class="subtitle">{period_text} • Generated: {datetime.now().strftime('%Y-%m-%d %H:%M IST')}</div>
            </div>
            
            <div class="content">
                <div class="metrics-grid">
                    <div class="metric-card">
                        <div class="metric-value">{total_visits}</div>
                        <div class="metric-label">Total Visits</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{len(eng_stats)}</div>
                        <div class="metric-label">Engineers</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{round(avg_duration, 1)}</div>
                        <div class="metric-label">Avg Duration (min)</div>
                    </div>
                </div>
                
                <div class="section">
                    <h2>👥 Engineer Summary</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Engineer</th>
                                <th>Visits</th>
                                <th>Total Time</th>
                                <th>Avg Time</th>
                            </tr>
                        </thead>
                        <tbody>
    """
    
    for eng, stats in sorted(eng_stats.items()):
        avg_time = stats['total_duration'] / stats['visits'] if stats['visits'] > 0 else 0
        html += f"""
                            <tr>
                                <td><strong>{eng}</strong></td>
                                <td>{stats['visits']}</td>
                                <td>{stats['total_duration']} min</td>
                                <td>{round(avg_time, 1)} min</td>
                            </tr>
        """
    
    if not eng_stats:
        html += """
                            <tr>
                                <td colspan="4" style="text-align: center; color: #666;">No visits recorded</td>
                            </tr>
        """
    
    html += """
                        </tbody>
                    </table>
                </div>
                
                <div class="section">
                    <h2>📅 Daily Breakdown</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Visits</th>
                            </tr>
                        </thead>
                        <tbody>
    """
    
    for date in sorted(daily_breakdown.keys(), reverse=True):
        html += f"""
                            <tr>
                                <td>{date}</td>
                                <td><span class="highlight">{daily_breakdown[date]}</span></td>
                            </tr>
        """
    
    if not daily_breakdown:
        html += """
                            <tr>
                                <td colspan="2" style="text-align: center; color: #666;">No visits recorded</td>
                            </tr>
        """
    
    html += """
                        </tbody>
                    </table>
                </div>
                
                <div class="section">
                    <h2>📋 Recent Visit Details</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Engineer</th>
                                <th>Entry</th>
                                <th>Exit</th>
                                <th>Duration</th>
                            </tr>
                        </thead>
                        <tbody>
    """
    
    for visit in visits[:20]:  # Show last 20 visits
        html += f"""
                            <tr>
                                <td>{visit.get('engineer', 'Unknown')}</td>
                                <td>{visit.get('entry', '-')}</td>
                                <td>{visit.get('exit', '-')}</td>
                                <td>{visit.get('duration', 0)} min</td>
                            </tr>
        """
    
    if not visits:
        html += """
                            <tr>
                                <td colspan="4" style="text-align: center; color: #666;">No visits recorded</td>
                            </tr>
        """
    
    html += f"""
                        </tbody>
                    </table>
                </div>
            </div>
            
            <div class="footer">
                <p>This is an automated report from MDF Tracking Dashboard</p>
                <p>Site: {site} • Report Type: {report_type.title()}</p>
                <p>For questions, contact the MDF team</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html


def generate_text_report(visits, site, report_type='daily', days=1):
    """Generate plain text email report for MDF visits"""
    
    total_visits = len(visits)
    total_duration = sum(v.get('duration', 0) for v in visits)
    avg_duration = total_duration / total_visits if total_visits > 0 else 0
    
    eng_stats = {}
    for v in visits:
        eng = v.get('engineer', 'Unknown')
        if eng not in eng_stats:
            eng_stats[eng] = {'visits': 0, 'total_duration': 0}
        eng_stats[eng]['visits'] += 1
        eng_stats[eng]['total_duration'] += v.get('duration', 0)
    
    report_title = f"{'Daily' if report_type == 'daily' else 'Weekly'} MDF Report - {site}"
    
    text = f"""
{'='*60}
{report_title}
{'='*60}

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M IST')}
Period: Last {days} Day{'s' if days > 1 else ''}

SUMMARY
-------
Total Visits: {total_visits}
Total Engineers: {len(eng_stats)}
Average Duration: {round(avg_duration, 1)} minutes

ENGINEER BREAKDOWN
------------------
"""
    
    for eng, stats in sorted(eng_stats.items()):
        avg_time = stats['total_duration'] / stats['visits'] if stats['visits'] > 0 else 0
        text += f"{eng}: {stats['visits']} visits, {stats['total_duration']} min total, {round(avg_time, 1)} min avg\n"
    
    if not eng_stats:
        text += "No visits recorded\n"
    
    text += f"""
RECENT VISITS (Last 10)
-----------------------
"""
    
    for visit in visits[:10]:
        text += f"- {visit.get('engineer', 'Unknown')}: {visit.get('entry', '-')} to {visit.get('exit', '-')} ({visit.get('duration', 0)} min)\n"
    
    if not visits:
        text += "No visits recorded\n"
    
    text += f"""
{'='*60}
This is an automated report from MDF Tracking Dashboard
{'='*60}
"""
    
    return text


def send_email(subject, html_content, text_content, recipients=None):
    """Send email with both HTML and plain text versions"""
    
    if not EMAIL_CONFIG['sender_email'] or not EMAIL_CONFIG['sender_password']:
        print("❌ Email not configured: Missing sender email or password")
        return False, "Email not configured"
    
    if recipients is None:
        recipients = EMAIL_CONFIG['recipients']
    
    # Filter out empty recipients
    recipients = [r.strip() for r in recipients if r.strip()]
    
    if not recipients:
        print("❌ No recipients specified")
        return False, "No recipients specified"
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = EMAIL_CONFIG['sender_email']
        msg['To'] = ', '.join(recipients)
        
        # Attach plain text and HTML versions
        part1 = MIMEText(text_content, 'plain')
        part2 = MIMEText(html_content, 'html')
        msg.attach(part1)
        msg.attach(part2)
        
        # Connect and send
        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
            server.sendmail(EMAIL_CONFIG['sender_email'], recipients, msg.as_string())
        
        print(f"✅ Email sent successfully to {', '.join(recipients)}")
        return True, "Email sent successfully"
    
    except smtplib.SMTPAuthenticationError:
        print("❌ SMTP Authentication failed. Check email credentials.")
        return False, "Authentication failed"
    except smtplib.SMTPException as e:
        print(f"❌ SMTP Error: {e}")
        return False, str(e)
    except Exception as e:
        print(f"❌ Error sending email: {e}")
        return False, str(e)


def send_mdf_report(visits, site, report_type='daily', days=1, recipients=None):
    """Send MDF report email"""
    
    subject = f"[MDF Report] {site} - {'Daily' if report_type == 'daily' else 'Weekly'} Summary - {datetime.now().strftime('%Y-%m-%d')}"
    
    html_content = generate_html_report(visits, site, report_type, days)
    text_content = generate_text_report(visits, site, report_type, days)
    
    return send_email(subject, html_content, text_content, recipients)


def send_daily_report(get_visits_func):
    """Send daily report for all sites"""
    global SCHEDULER_STATUS
    
    print(f"📧 [{datetime.now().strftime('%Y-%m-%d %H:%M')}] Sending daily reports...")
    
    for site in ['MAA4', 'CJB1']:
        try:
            visits = get_visits_func(site)
            # Filter for today only
            today = datetime.now().strftime('%Y-%m-%d')
            today_visits = [v for v in visits if v.get('date') == today]
            
            success, msg = send_mdf_report(today_visits, site, 'daily', 1)
            
            if success:
                SCHEDULER_STATUS['last_daily_sent'] = datetime.now()
                print(f"✅ Daily report sent for {site}")
            else:
                print(f"❌ Failed to send daily report for {site}: {msg}")
        except Exception as e:
            print(f"❌ Error sending daily report for {site}: {e}")


def send_weekly_report(get_visits_func):
    """Send weekly report for all sites"""
    global SCHEDULER_STATUS
    
    print(f"📧 [{datetime.now().strftime('%Y-%m-%d %H:%M')}] Sending weekly reports...")
    
    for site in ['MAA4', 'CJB1']:
        try:
            visits = get_visits_func(site)
            # Filter for last 7 days
            cutoff = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            week_visits = [v for v in visits if v.get('date', '') >= cutoff]
            
            success, msg = send_mdf_report(week_visits, site, 'weekly', 7)
            
            if success:
                SCHEDULER_STATUS['last_weekly_sent'] = datetime.now()
                print(f"✅ Weekly report sent for {site}")
            else:
                print(f"❌ Failed to send weekly report for {site}: {msg}")
        except Exception as e:
            print(f"❌ Error sending weekly report for {site}: {e}")


def start_email_scheduler(get_visits_func):
    """Start the email scheduler in a background thread"""
    global SCHEDULER_STATUS
    
    if not EMAIL_CONFIG['enabled']:
        print("📧 Email notifications are disabled")
        return
    
    def scheduler_thread():
        global SCHEDULER_STATUS
        SCHEDULER_STATUS['running'] = True
        
        # Schedule daily report
        daily_time = EMAIL_CONFIG['daily_report_time']
        schedule.every().day.at(daily_time).do(send_daily_report, get_visits_func)
        print(f"📅 Daily report scheduled at {daily_time}")
        
        # Schedule weekly report
        weekly_day = EMAIL_CONFIG['weekly_report_day'].lower()
        weekly_time = EMAIL_CONFIG['weekly_report_time']
        
        if weekly_day == 'monday':
            schedule.every().monday.at(weekly_time).do(send_weekly_report, get_visits_func)
        elif weekly_day == 'tuesday':
            schedule.every().tuesday.at(weekly_time).do(send_weekly_report, get_visits_func)
        elif weekly_day == 'wednesday':
            schedule.every().wednesday.at(weekly_time).do(send_weekly_report, get_visits_func)
        elif weekly_day == 'thursday':
            schedule.every().thursday.at(weekly_time).do(send_weekly_report, get_visits_func)
        elif weekly_day == 'friday':
            schedule.every().friday.at(weekly_time).do(send_weekly_report, get_visits_func)
        elif weekly_day == 'saturday':
            schedule.every().saturday.at(weekly_time).do(send_weekly_report, get_visits_func)
        elif weekly_day == 'sunday':
            schedule.every().sunday.at(weekly_time).do(send_weekly_report, get_visits_func)
        
        print(f"📅 Weekly report scheduled for {weekly_day} at {weekly_time}")
        
        # Calculate next run times
        SCHEDULER_STATUS['next_daily'] = schedule.next_run()
        
        while SCHEDULER_STATUS['running']:
            schedule.run_pending()
            SCHEDULER_STATUS['next_daily'] = schedule.next_run()
            time.sleep(60)  # Check every minute
    
    thread = threading.Thread(target=scheduler_thread, daemon=True)
    thread.start()
    print("✅ Email scheduler started")


def stop_email_scheduler():
    """Stop the email scheduler"""
    global SCHEDULER_STATUS
    SCHEDULER_STATUS['running'] = False
    schedule.clear()
    print("⏹️ Email scheduler stopped")


def get_scheduler_status():
    """Get current scheduler status"""
    return {
        'running': SCHEDULER_STATUS['running'],
        'email_enabled': EMAIL_CONFIG['enabled'],
        'last_daily_sent': SCHEDULER_STATUS['last_daily_sent'].strftime('%Y-%m-%d %H:%M') if SCHEDULER_STATUS['last_daily_sent'] else None,
        'last_weekly_sent': SCHEDULER_STATUS['last_weekly_sent'].strftime('%Y-%m-%d %H:%M') if SCHEDULER_STATUS['last_weekly_sent'] else None,
        'next_scheduled': SCHEDULER_STATUS['next_daily'].strftime('%Y-%m-%d %H:%M') if SCHEDULER_STATUS['next_daily'] else None,
        'daily_time': EMAIL_CONFIG['daily_report_time'],
        'weekly_day': EMAIL_CONFIG['weekly_report_day'],
        'weekly_time': EMAIL_CONFIG['weekly_report_time'],
        'recipients': EMAIL_CONFIG['recipients']
    }


def update_email_config(config_updates):
    """Update email configuration"""
    global EMAIL_CONFIG
    
    if 'recipients' in config_updates:
        if isinstance(config_updates['recipients'], list):
            EMAIL_CONFIG['recipients'] = config_updates['recipients']
        else:
            EMAIL_CONFIG['recipients'] = config_updates['recipients'].split(',')
    
    if 'daily_report_time' in config_updates:
        EMAIL_CONFIG['daily_report_time'] = config_updates['daily_report_time']
    
    if 'weekly_report_day' in config_updates:
        EMAIL_CONFIG['weekly_report_day'] = config_updates['weekly_report_day']
    
    if 'weekly_report_time' in config_updates:
        EMAIL_CONFIG['weekly_report_time'] = config_updates['weekly_report_time']
    
    if 'enabled' in config_updates:
        EMAIL_CONFIG['enabled'] = config_updates['enabled']
    
    return EMAIL_CONFIG


# Test function
def test_email_connection():
    """Test SMTP connection"""
    try:
        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
        return True, "Connection successful"
    except Exception as e:
        return False, str(e)


if __name__ == '__main__':
    # Test the email service
    print("Testing email service...")
    
    # Test data
    test_visits = [
        {'engineer': 'gmanisel', 'entry': '2026-03-01 09:00', 'exit': '2026-03-01 10:30', 'duration': 90, 'date': '2026-03-01'},
        {'engineer': 'saswith', 'entry': '2026-03-01 14:00', 'exit': '2026-03-01 15:00', 'duration': 60, 'date': '2026-03-01'},
        {'engineer': 'ddink', 'entry': '2026-02-28 11:00', 'exit': '2026-02-28 12:30', 'duration': 90, 'date': '2026-02-28'},
    ]
    
    # Generate test report
    html = generate_html_report(test_visits, 'MAA4', 'daily', 1)
    
    # Save test report
    with open('test_email_report.html', 'w') as f:
        f.write(html)
    
    print("✅ Test report saved to test_email_report.html")