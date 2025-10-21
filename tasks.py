from celery import Celery
from database import get_db
import csv
import os
import json
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# Initialize Celery
celery = Celery('parking_app')
celery.conf.update(
    broker_url=os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    result_backend=os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)

@celery.task(bind=True)
def trigger_csv_export(self, user_id):
    """Export user's parking history to CSV"""
    try:
        self.update_state(state='PROGRESS', meta={'message': 'Generating CSV file...'})
        
        db = get_db()
        
        # Get user's parking history
        reservations = db.execute('''
            SELECT r.id, r.parking_timestamp, r.leaving_timestamp, r.parking_cost,
                   ps.id as spot_id, pl.name as lot_name, pl.address, 
                   u.name as user_name, u.username
            FROM reservations r 
            JOIN parking_spots ps ON r.spot_id = ps.id 
            JOIN parking_lots pl ON ps.lot_id = pl.id 
            JOIN users u ON r.user_id = u.id
            WHERE r.user_id = ? 
            ORDER BY r.parking_timestamp DESC
        ''', (user_id,)).fetchall()
        
        # Create CSV file
        filename = f'parking_history_{user_id}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

        # Determine export directory from environment or default
        export_dir = os.getenv('EXPORT_DIR', os.path.join(os.getcwd(), 'exports'))
        os.makedirs(export_dir, exist_ok=True)
        filepath = os.path.join(export_dir, filename)
        
        with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header
            writer.writerow([
                'Reservation ID', 'User Name', 'Username', 'Lot Name', 'Lot Address',
                'Spot ID', 'Parking Time', 'Leaving Time', 'Duration (Hours)', 
                'Cost', 'Status'
            ])
            
            # Write data
            for reservation in reservations:
                duration = ''
                status = 'Completed'
                
                if reservation['leaving_timestamp']:
                    # Calculate duration
                    parking_time = datetime.fromisoformat(reservation['parking_timestamp'])
                    leaving_time = datetime.fromisoformat(reservation['leaving_timestamp'])
                    duration = round((leaving_time - parking_time).total_seconds() / 3600, 2)
                else:
                    status = 'Active'
                
                writer.writerow([
                    reservation['id'],
                    reservation['user_name'],
                    reservation['username'],
                    reservation['lot_name'],
                    reservation['address'],
                    reservation['spot_id'],
                    reservation['parking_timestamp'],
                    reservation['leaving_timestamp'] or 'Still Active',
                    duration,
                    reservation['parking_cost'],
                    status
                ])
        
        self.update_state(state='PROGRESS', meta={'message': 'Sending notification...'})
        
        # Send email notification (if configured)
        try:
            send_csv_export_notification(user_id, filepath)
        except Exception as e:
            print(f"Failed to send email notification: {e}")
        
        return {
            'status': 'completed',
            'filename': filename,
            'download_url': f'/api/user/download/{filename}',
            'total_records': len(reservations)
        }
        
    except Exception as exc:
        print(f"CSV export failed: {exc}")
        return {'status': 'failed', 'error': str(exc)}


def export_csv_sync(user_id):
    """Synchronous CSV export helper used when Celery/broker is unavailable.

    Returns the same structure as the Celery task result.
    """
    try:
        db = get_db()
        reservations = db.execute('''
            SELECT r.id, r.parking_timestamp, r.leaving_timestamp, r.parking_cost,
                   ps.id as spot_id, pl.name as lot_name, pl.address, 
                   u.name as user_name, u.username
            FROM reservations r 
            JOIN parking_spots ps ON r.spot_id = ps.id 
            JOIN parking_lots pl ON ps.lot_id = pl.id 
            JOIN users u ON r.user_id = u.id
            WHERE r.user_id = ? 
            ORDER BY r.parking_timestamp DESC
        ''', (user_id,)).fetchall()

        filename = f'parking_history_{user_id}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        export_dir = os.getenv('EXPORT_DIR', os.path.join(os.getcwd(), 'exports'))
        os.makedirs(export_dir, exist_ok=True)
        filepath = os.path.join(export_dir, filename)

        with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                'Reservation ID', 'User Name', 'Username', 'Lot Name', 'Lot Address',
                'Spot ID', 'Parking Time', 'Leaving Time', 'Duration (Hours)', 
                'Cost', 'Status'
            ])

            for reservation in reservations:
                duration = ''
                status = 'Completed'
                if reservation['leaving_timestamp']:
                    parking_time = datetime.fromisoformat(reservation['parking_timestamp'])
                    leaving_time = datetime.fromisoformat(reservation['leaving_timestamp'])
                    duration = round((leaving_time - parking_time).total_seconds() / 3600, 2)
                else:
                    status = 'Active'

                writer.writerow([
                    reservation['id'],
                    reservation['user_name'],
                    reservation['username'],
                    reservation['lot_name'],
                    reservation['address'],
                    reservation['spot_id'],
                    reservation['parking_timestamp'],
                    reservation['leaving_timestamp'] or 'Still Active',
                    duration,
                    reservation['parking_cost'],
                    status
                ])

        try:
            send_csv_export_notification(user_id, filepath)
        except Exception:
            pass

        return {
            'status': 'completed',
            'filename': filename,
            'download_url': f'/api/user/download/{filename}',
            'total_records': len(reservations)
        }

    except Exception as exc:
        return {'status': 'failed', 'error': str(exc)}

@celery.task
def send_daily_reminders():
    """Send daily reminders to users who haven't visited recently"""
    try:
        db = get_db()
        
        # Get users who haven't made a booking in the last 7 days
        inactive_users = db.execute('''
            SELECT DISTINCT u.id, u.name, u.username 
            FROM users u 
            WHERE u.role = 'user' 
            AND u.id NOT IN (
                SELECT DISTINCT r.user_id 
                FROM reservations r 
                WHERE r.parking_timestamp >= datetime('now', '-7 days')
            )
        ''').fetchall()
        
        webhook_url = os.getenv('GOOGLE_CHAT_WEBHOOK')
        
        for user in inactive_users:
            try:
                if webhook_url:
                    # Send Google Chat notification
                    message = {
                        "text": f"🚗 Parking Reminder for {user['name']} (@{user['username']})\n\n"
                               f"You haven't booked a parking spot recently. "
                               f"Check out available spots and book one if needed!\n\n"
                               f"Visit our app to see current availability."
                    }
                    
                    response = requests.post(webhook_url, json=message, timeout=10)
                    response.raise_for_status()
                    
                    print(f"Reminder sent to user {user['username']}")
                else:
                    # Log reminder (if no webhook configured)
                    print(f"Reminder for user {user['username']}: Please check parking availability")
                    
            except Exception as e:
                print(f"Failed to send reminder to user {user['username']}: {e}")
        
        return f"Daily reminders sent to {len(inactive_users)} users"
        
    except Exception as exc:
        print(f"Daily reminder task failed: {exc}")
        return f"Failed: {exc}"

@celery.task
def generate_monthly_report():
    """Generate and send monthly activity reports to all users"""
    try:
        db = get_db()
        current_date = datetime.now()
        last_month_start = (current_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        last_month_end = current_date.replace(day=1) - timedelta(days=1)
        
        # Get all users
        users = db.execute('SELECT * FROM users WHERE role = "user"').fetchall()
        
        reports_sent = 0
        
        for user in users:
            try:
                # Generate report for this user
                report_data = generate_user_monthly_report(user['id'], last_month_start, last_month_end)
                
                # Send email with report
                if send_monthly_report_email(user, report_data, last_month_start):
                    reports_sent += 1
                    
            except Exception as e:
                print(f"Failed to generate/send report for user {user['username']}: {e}")
        
        return f"Monthly reports sent to {reports_sent} users"
        
    except Exception as exc:
        print(f"Monthly report task failed: {exc}")
        return f"Failed: {exc}"

def generate_user_monthly_report(user_id, start_date, end_date):
    """Generate monthly report data for a user"""
    db = get_db()
    
    # Get user's bookings for the month
    bookings = db.execute('''
        SELECT r.*, pl.name as lot_name, pl.price,
               CASE 
                   WHEN r.leaving_timestamp IS NOT NULL 
                   THEN (julianday(r.leaving_timestamp) - julianday(r.parking_timestamp)) * 24
                   ELSE NULL 
               END as duration_hours
        FROM reservations r 
        JOIN parking_spots ps ON r.spot_id = ps.id 
        JOIN parking_lots pl ON ps.lot_id = pl.id 
        WHERE r.user_id = ? 
        AND DATE(r.parking_timestamp) BETWEEN ? AND ?
        ORDER BY r.parking_timestamp
    ''', (user_id, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchall()
    
    if not bookings:
        return None  # No activity for this user
    
    # Calculate statistics
    total_bookings = len(bookings)
    total_cost = sum(float(b['parking_cost'] or 0) for b in bookings)
    completed_bookings = [b for b in bookings if b['leaving_timestamp']]
    avg_duration = sum(float(b['duration_hours'] or 0) for b in completed_bookings) / len(completed_bookings) if completed_bookings else 0
    
    # Most used parking lot
    lot_usage = {}
    for booking in bookings:
        lot_name = booking['lot_name']
        lot_usage[lot_name] = lot_usage.get(lot_name, 0) + 1
    
    most_used_lot = max(lot_usage.items(), key=lambda x: x[1]) if lot_usage else None
    
    return {
        'total_bookings': total_bookings,
        'total_cost': round(total_cost, 2),
        'average_duration': round(avg_duration, 2),
        'most_used_lot': most_used_lot[0] if most_used_lot else 'N/A',
        'most_used_lot_count': most_used_lot[1] if most_used_lot else 0,
        'bookings': [dict(b) for b in bookings],
        'lot_usage': lot_usage
    }

def send_monthly_report_email(user, report_data, report_month):
    """Send monthly report via email"""
    if not report_data:
        return False  # No data to send
    
    try:
        # Email configuration
        smtp_server = os.getenv('MAIL_SERVER')
        smtp_port = int(os.getenv('MAIL_PORT', 587))
        email_user = os.getenv('MAIL_USERNAME')
        email_password = os.getenv('MAIL_PASSWORD')
        
        if not all([smtp_server, email_user, email_password]):
            print("Email configuration missing, skipping email report")
            return False
        
        # Create HTML report
        html_report = generate_html_report(user, report_data, report_month)
        
        # Setup email
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"Monthly Parking Report - {report_month.strftime('%B %Y')}"
        msg['From'] = email_user
        recipient = user.get('email') or f"{user['username']}@example.com"
        msg['To'] = recipient
        
        # Add HTML content
        html_part = MIMEText(html_report, 'html')
        msg.attach(html_part)
        
        # Send email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(email_user, email_password)
            server.send_message(msg)
        
        print(f"Monthly report sent to {user['username']}")
        return True
        
    except Exception as e:
        print(f"Failed to send monthly report email to {user['username']}: {e}")
        return False

def send_csv_export_notification(user_id, filepath):
    """Send notification about CSV export completion"""
    # This could be email, webhook, or in-app notification
    # For now, just log it
    # Try to look up user's email and send a simple notification if configured
    try:
        db = get_db()
        user = db.execute('SELECT username, email FROM users WHERE id = ?', (user_id,)).fetchone()
        recipient = (user['email'] if user and user['email'] else f"{user['username']}@example.com") if user else None
        print(f"CSV export completed for user {user_id}: {filepath} (notify: {recipient})")
    except Exception:
        print(f"CSV export completed for user {user_id}: {filepath}")

def generate_html_report(user, report_data, report_month):
    """Generate HTML report for monthly activity"""
    month_name = report_month.strftime('%B %Y')
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Monthly Parking Report - {month_name}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            .header {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
            .stats {{ background: #ecf0f1; padding: 20px; border-radius: 5px; margin: 20px 0; }}
            .stat-item {{ margin: 10px 0; }}
            .bookings-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            .bookings-table th, .bookings-table td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            .bookings-table th {{ background-color: #3498db; color: white; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🚗 Monthly Parking Report</h1>
            <h2>{month_name}</h2>
            <p>Dear {user['name']},</p>
        </div>
        
        <div class="stats">
            <h3>📊 Summary Statistics</h3>
            <div class="stat-item"><strong>Total Bookings:</strong> {report_data['total_bookings']}</div>
            <div class="stat-item"><strong>Total Cost:</strong> ₹{report_data['total_cost']}</div>
            <div class="stat-item"><strong>Average Duration:</strong> {report_data['average_duration']} hours</div>
            <div class="stat-item"><strong>Most Used Lot:</strong> {report_data['most_used_lot']} ({report_data['most_used_lot_count']} times)</div>
        </div>
        
        <h3>📋 Booking Details</h3>
        <table class="bookings-table">
            <tr>
                <th>Date</th>
                <th>Parking Lot</th>
                <th>Duration</th>
                <th>Cost</th>
                <th>Status</th>
            </tr>
    """
    
    for booking in report_data['bookings']:
        parking_date = datetime.fromisoformat(booking['parking_timestamp']).strftime('%Y-%m-%d %H:%M')
        duration = f"{booking['duration_hours']:.1f}h" if booking['duration_hours'] else "Active"
        status = "Completed" if booking['leaving_timestamp'] else "Active"
        
        html += f"""
            <tr>
                <td>{parking_date}</td>
                <td>{booking['lot_name']}</td>
                <td>{duration}</td>
                <td>₹{booking['parking_cost']}</td>
                <td>{status}</td>
            </tr>
        """
    
    html += """
        </table>
        
        <p style="margin-top: 30px; color: #7f8c8d;">
            Thank you for using our parking service! 
            <br>
            Visit our app to book your next parking spot.
        </p>
    </body>
    </html>
    """
    
    return html

if __name__ == '__main__':
    celery.start()