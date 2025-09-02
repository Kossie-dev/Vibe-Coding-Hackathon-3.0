import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://username:password@localhost/healthbuddy'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    
    # Email Configuration (for notifications)
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # Redis Configuration (for Celery tasks)
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    
    # API Keys for external services
    MAPS_API_KEY = os.environ.get('MAPS_API_KEY')  # For finding nearby doctors
    TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID')  # For SMS reminders
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN')

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

# .env file template
"""
SECRET_KEY=your-super-secret-key-here
DATABASE_URL=mysql+pymysql://username:password@localhost/healthbuddy
OPENAI_API_KEY=your-openai-api-key
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
REDIS_URL=redis://localhost:6379/0
MAPS_API_KEY=your-google-maps-api-key
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
"""

# celery_app.py - Background Tasks
from celery import Celery
from app import app, db, User, Medication, HealthMetric
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def make_celery(app):
    celery = Celery(
        app.import_name,
        backend=app.config['REDIS_URL'],
        broker=app.config['REDIS_URL']
    )
    
    class ContextTask(celery.Task):
        """Make celery tasks work with Flask app context."""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery

celery = make_celery(app)

@celery.task
def send_medication_reminder(user_id, medication_name):
    """Send medication reminder to user"""
    user = User.query.get(user_id)
    if user and user.email:
        try:
            msg = MIMEMultipart()
            msg['From'] = app.config['MAIL_USERNAME']
            msg['To'] = user.email
            msg['Subject'] = f"💊 Medication Reminder: {medication_name}"
            
            body = f"""
            Hi {user.username},
            
            This is a friendly reminder to take your medication: {medication_name}
            
            Remember to take it as prescribed by your healthcare provider.
            
            Best regards,
            Your Health Buddy Team
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
            server.starttls()
            server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
            server.send_message(msg)
            server.quit()
            
            return f"Reminder sent to {user.email}"
        except Exception as e:
            return f"Failed to send reminder: {str(e)}"

@celery.task
def generate_health_insights(user_id):
    """Generate weekly health insights for user"""
    user = User.query.get(user_id)
    if not user:
        return "User not found"
    
    # Get recent health metrics
    recent_metrics = HealthMetric.query.filter_by(user_id=user_id)\
        .order_by(HealthMetric.recorded_at.desc()).limit(50).all()
    
    # Analyze trends and generate insights
    insights = analyze_health_trends(recent_metrics)
    
    # Send insights via email
    if user.email:
        send_health_insights_email(user, insights)
    
    return f"Health insights generated for user {user_id}"

def analyze_health_trends(metrics):
    """Analyze health metrics to generate insights"""
    insights = []
    
    # Group metrics by type
    metric_groups = {}
    for metric in metrics:
        if metric.metric_type not in metric_groups:
            metric_groups[metric.metric_type] = []
        metric_groups[metric.metric_type].append(metric)
    
    # Analyze each metric type
    for metric_type, values in metric_groups.items():
        if metric_type == 'weight':
            weight_trend = analyze_weight_trend(values)
            if weight_trend:
                insights.append(weight_trend)
        elif metric_type == 'heart_rate':
            hr_trend = analyze_heart_rate_trend(values)
            if hr_trend:
                insights.append(hr_trend)
        elif metric_type == 'steps':
            step_trend = analyze_step_trend(values)
            if step_trend:
                insights.append(step_trend)
    
    return insights

def analyze_weight_trend(weight_metrics):
    """Analyze weight trend"""
    if len(weight_metrics) < 2:
        return None
    
    recent_weight = float(weight_metrics[0].value)
    old_weight = float(weight_metrics[-1].value)
    
    difference = recent_weight - old_weight
    
    if abs(difference) < 0.5:
        return "Your weight has remained stable. Great job maintaining consistency!"
    elif difference > 0:
        return f"Your weight has increased by {difference:.1f}kg. Consider reviewing your diet and exercise routine."
    else:
        return f"Your weight has decreased by {abs(difference):.1f}kg. Keep up the good work!"

def analyze_heart_rate_trend(hr_metrics):
    """Analyze heart rate trend"""
    if len(hr_metrics) < 3:
        return None
    
    rates = [int(metric.value) for metric in hr_metrics[:7]]  # Last week
    avg_hr = sum(rates) / len(rates)
    
    if avg_hr < 60:
        return "Your resting heart rate is quite low. If you're not an athlete, consider consulting your doctor."
    elif avg_hr > 100:
        return "Your resting heart rate is elevated. Consider stress management and consult your healthcare provider."
    else:
        return f"Your average resting heart rate is {avg_hr:.0f} BPM, which is in the normal range."

def analyze_step_trend(step_metrics):
    """Analyze daily steps trend"""
    if len(step_metrics) < 7:
        return None
    
    steps = [int(metric.value.replace(',', '')) for metric in step_metrics[:7]]
    avg_steps = sum(steps) / len(steps)
    
    if avg_steps >= 10000:
        return f"Excellent! You're averaging {avg_steps:.0f} steps per day. Keep up the great activity level!"
    elif avg_steps >= 7500:
        return f"Good job! You're averaging {avg_steps:.0f} steps daily. Try to reach 10,000 steps for optimal health."
    else:
        return f"You're averaging {avg_steps:.0f} steps daily. Consider increasing your daily activity for better health."

def send_health_insights_email(user, insights):
    """Send health insights via email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = app.config['MAIL_USERNAME']
        msg['To'] = user.email
        msg['Subject'] = "📊 Your Weekly Health Insights"
        
        body = f"""
        Hi {user.username},
        
        Here are your personalized health insights for this week:
        
        """
        
        for insight in insights:
            body += f"• {insight}\n"
        
        body += """
        
        Keep tracking your health metrics and stay consistent with healthy habits!
        
        Best regards,
        Your Health Buddy Team
        """
        
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
        server.starttls()
        server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
        server.send_message(msg)
        server.quit()
        
    except Exception as e:
        print(f"Failed to send insights email: {str(e)}")

# scheduler.py - Automated Tasks
import schedule
import time
from datetime import datetime
from app import app, db, User, Medication, medication_reminder
import json

def schedule_medication_reminders():
    """Schedule medication reminders based on user settings"""
    with app.app_context():
        medications = Medication.query.filter_by(active=True).all()
        
        for medication in medications:
            if medication.reminder_times:
                reminder_times = json.loads(medication.reminder_times)
                
                for time_str in reminder_times:
                    schedule.every().day.at(time_str).do(
                        send_medication_reminder.delay,
                        medication.user_id,
                        medication.name
                    )

def schedule_weekly_insights():
    """Schedule weekly health insights"""
    with app.app_context():
        users = User.query.all()
        
        for user in users:
            # Schedule for Sunday at 9:00 AM
            schedule.every().sunday.at("09:00").do(
                generate_health_insights.delay,
                user.id
            )

def run_scheduler():
    """Run the task scheduler"""
    schedule_medication_reminders()
    schedule_weekly_insights()
    
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    run_scheduler() 