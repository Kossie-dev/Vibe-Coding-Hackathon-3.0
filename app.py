# app.py - Main Flask Application
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import openai
import os
import re
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://username:password@localhost/healthbuddy'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
CORS(app)

# OpenAI Configuration
openai.api_key = os.getenv('OPENAI_API_KEY')

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Health profile
    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    height = db.Column(db.Float)  # in cm
    weight = db.Column(db.Float)  # in kg
    medical_conditions = db.Column(db.Text)
    allergies = db.Column(db.Text)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    message_type = db.Column(db.String(50))  # symptom, medication, general, etc.

class HealthMetric(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    metric_type = db.Column(db.String(50), nullable=False)  # heart_rate, blood_pressure, weight, etc.
    value = db.Column(db.String(100), nullable=False)
    unit = db.Column(db.String(20))
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)

class Medication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    dosage = db.Column(db.String(100))
    frequency = db.Column(db.String(100))  # daily, twice daily, etc.
    reminder_times = db.Column(db.Text)  # JSON string of times
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SymptomReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    symptoms = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(20))  # mild, moderate, severe
    duration = db.Column(db.String(100))
    ai_assessment = db.Column(db.Text)
    recommendations = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Authentication decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
        
        try:
            token = token.replace('Bearer ', '')
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = User.query.get(data['user_id'])
        except:
            return jsonify({'message': 'Token is invalid'}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated

# AI Health Assistant Class
class HealthAI:
    def __init__(self):
        self.system_prompt = """
        You are a knowledgeable and empathetic AI health assistant named Health Buddy. 
        Your role is to provide helpful health information, wellness tips, and guidance 
        while being careful not to provide medical diagnoses or replace professional medical care.

        Guidelines:
        - Be supportive and empathetic
        - Provide evidence-based health information
        - Always recommend consulting healthcare professionals for serious concerns
        - Help with symptom assessment but don't diagnose
        - Offer wellness tips and preventive care advice
        - Be clear about limitations - you're not a replacement for medical care
        - Use emojis and friendly language when appropriate
        """
    
    def get_response(self, user_message, user_context=None):
        try:
            messages = [
                {"role": "system", "content": self.system_prompt}
            ]
            
            if user_context:
                context_info = f"""
                User Context:
                - Age: {user_context.get('age', 'Unknown')}
                - Gender: {user_context.get('gender', 'Unknown')}
                - Medical Conditions: {user_context.get('conditions', 'None reported')}
                - Allergies: {user_context.get('allergies', 'None reported')}
                """
                messages.append({"role": "system", "content": context_info})
            
            messages.append({"role": "user", "content": user_message})
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=500,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            return "I'm sorry, I'm having trouble processing your request right now. Please try again later."
    
    def analyze_symptoms(self, symptoms, user_context=None):
        prompt = f"""
        Analyze these symptoms and provide a helpful response:
        Symptoms: {symptoms}
        
        Provide:
        1. General information about possible causes (not diagnoses)
        2. Severity assessment (mild/moderate/concerning)
        3. Self-care recommendations
        4. When to seek medical attention
        5. Questions to help the user think about their symptoms
        
        Remember: Do not diagnose, only provide educational information.
        """
        
        return self.get_response(prompt, user_context)

# Initialize AI assistant
health_ai = HealthAI()

# API Routes

@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        user = User(
            username=data['username'],
            email=data['email'],
            password_hash=generate_password_hash(data['password']),
            age=data.get('age'),
            gender=data.get('gender'),
            height=data.get('height'),
            weight=data.get('weight')
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Create JWT token
        token = jwt.encode({
            'user_id': user.id,
            'exp': datetime.utcnow() + timedelta(days=30)
        }, app.config['SECRET_KEY'])
        
        return jsonify({
            'message': 'User created successfully',
            'token': token,
            'user_id': user.id
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        user = User.query.filter_by(email=data['email']).first()
        
        if user and user.check_password(data['password']):
            token = jwt.encode({
                'user_id': user.id,
                'exp': datetime.utcnow() + timedelta(days=30)
            }, app.config['SECRET_KEY'])
            
            return jsonify({
                'token': token,
                'user_id': user.id,
                'username': user.username
            })
        else:
            return jsonify({'error': 'Invalid credentials'}), 401
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_message = data['message']
        user_id = data.get('user_id')
        
        # Get user context if available
        user_context = None
        if user_id:
            user = User.query.get(user_id)
            if user:
                user_context = {
                    'age': user.age,
                    'gender': user.gender,
                    'conditions': user.medical_conditions,
                    'allergies': user.allergies
                }
        
        # Determine message type and get AI response
        message_type = classify_message_type(user_message)
        
        if message_type == 'symptom':
            ai_response = health_ai.analyze_symptoms(user_message, user_context)
        else:
            ai_response = health_ai.get_response(user_message, user_context)
        
        # Save chat message to database
        if user_id:
            chat_msg = ChatMessage(
                user_id=user_id,
                message=user_message,
                response=ai_response,
                message_type=message_type
            )
            db.session.add(chat_msg)
            db.session.commit()
        
        # Extract health metrics if mentioned
        health_metrics = extract_health_metrics(user_message)
        
        return jsonify({
            'response': ai_response,
            'message_type': message_type,
            'health_metrics': health_metrics
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/symptoms', methods=['POST'])
def report_symptoms():
    try:
        data = request.get_json()
        user_id = data['user_id']
        symptoms = data['symptoms']
        severity = data.get('severity', 'moderate')
        duration = data.get('duration')
        
        # Get user context
        user = User.query.get(user_id)
        user_context = None
        if user:
            user_context = {
                'age': user.age,
                'gender': user.gender,
                'conditions': user.medical_conditions,
                'allergies': user.allergies
            }
        
        # Get AI assessment
        ai_assessment = health_ai.analyze_symptoms(symptoms, user_context)
        
        # Generate recommendations
        recommendations = generate_symptom_recommendations(symptoms, severity, user_context)
        
        # Save symptom report
        symptom_report = SymptomReport(
            user_id=user_id,
            symptoms=symptoms,
            severity=severity,
            duration=duration,
            ai_assessment=ai_assessment,
            recommendations=recommendations
        )
        db.session.add(symptom_report)
        db.session.commit()
        
        return jsonify({
            'assessment': ai_assessment,
            'recommendations': recommendations,
            'severity': assess_severity(symptoms),
            'report_id': symptom_report.id
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/medications', methods=['GET', 'POST'])
def medications():
    if request.method == 'GET':
        user_id = request.args.get('user_id')
        medications = Medication.query.filter_by(user_id=user_id, active=True).all()
        
        return jsonify([{
            'id': med.id,
            'name': med.name,
            'dosage': med.dosage,
            'frequency': med.frequency,
            'reminder_times': med.reminder_times
        } for med in medications])
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            medication = Medication(
                user_id=data['user_id'],
                name=data['name'],
                dosage=data['dosage'],
                frequency=data['frequency'],
                reminder_times=data.get('reminder_times', '[]')
            )
            
            db.session.add(medication)
            db.session.commit()
            
            return jsonify({
                'message': 'Medication added successfully',
                'medication_id': medication.id
            }), 201
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/health-metrics', methods=['GET', 'POST'])
def health_metrics():
    if request.method == 'GET':
        user_id = request.args.get('user_id')
        days = int(request.args.get('days', 7))
        
        start_date = datetime.utcnow() - timedelta(days=days)
        metrics = HealthMetric.query.filter(
            HealthMetric.user_id == user_id,
            HealthMetric.recorded_at >= start_date
        ).order_by(HealthMetric.recorded_at.desc()).all()
        
        return jsonify([{
            'id': metric.id,
            'type': metric.metric_type,
            'value': metric.value,
            'unit': metric.unit,
            'recorded_at': metric.recorded_at.isoformat()
        } for metric in metrics])
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            metric = HealthMetric(
                user_id=data['user_id'],
                metric_type=data['type'],
                value=data['value'],
                unit=data.get('unit', '')
            )
            
            db.session.add(metric)
            db.session.commit()
            
            return jsonify({
                'message': 'Health metric recorded successfully',
                'metric_id': metric.id
            }), 201
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/user/profile', methods=['GET', 'PUT'])
@token_required
def user_profile(current_user):
    if request.method == 'GET':
        # Get recent health metrics
        recent_metrics = HealthMetric.query.filter_by(user_id=current_user.id)\
            .order_by(HealthMetric.recorded_at.desc()).limit(10).all()
        
        # Get latest values for each metric type
        latest_metrics = {}
        for metric in recent_metrics:
            if metric.metric_type not in latest_metrics:
                latest_metrics[metric.metric_type] = {
                    'value': metric.value,
                    'unit': metric.unit,
                    'recorded_at': metric.recorded_at.isoformat()
                }
        
        return jsonify({
            'user_id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'age': current_user.age,
            'gender': current_user.gender,
            'height': current_user.height,
            'weight': current_user.weight,
            'health_metrics': latest_metrics
        })
    
    elif request.method == 'PUT':
        try:
            data = request.get_json()
            
            # Update user profile
            if 'age' in data:
                current_user.age = data['age']
            if 'gender' in data:
                current_user.gender = data['gender']
            if 'height' in data:
                current_user.height = data['height']
            if 'weight' in data:
                current_user.weight = data['weight']
            if 'medical_conditions' in data:
                current_user.medical_conditions = data['medical_conditions']
            if 'allergies' in data:
                current_user.allergies = data['allergies']
            
            db.session.commit()
            
            return jsonify({'message': 'Profile updated successfully'})
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/emergency', methods=['GET'])
def emergency_contacts():
    # This would typically be customized per user or location
    return jsonify({
        'emergency_services': '911',
        'poison_control': '1-800-222-1222',
        'mental_health_crisis': '988',
        'nearest_hospitals': [
            {
                'name': 'General Hospital',
                'phone': '(555) 123-4567',
                'address': '123 Health St, City, State 12345',
                'distance': '2.1 miles'
            }
        ]
    })

@app.route('/api/doctors/search', methods=['GET'])
def search_doctors():
    specialty = request.args.get('specialty', 'general')
    location = request.args.get('location', 'current')
    
    # This would integrate with a real doctor database or API
    sample_doctors = [
        {
            'name': 'Dr. Sarah Johnson',
            'specialty': 'Family Medicine',
            'rating': 4.8,
            'phone': '(555) 234-5678',
            'address': '456 Medical Dr, City, State',
            'accepting_patients': True
        },
        {
            'name': 'Dr. Michael Chen',
            'specialty': 'Internal Medicine',
            'rating': 4.7,
            'phone': '(555) 345-6789',
            'address': '789 Healthcare Ave, City, State',
            'accepting_patients': True
        }
    ]
    
    return jsonify(sample_doctors)

# Utility Functions

def classify_message_type(message):
    """Classify the type of user message"""
    message_lower = message.lower()
    
    symptom_keywords = ['pain', 'hurt', 'ache', 'fever', 'cough', 'sick', 'symptoms', 'feel']
    medication_keywords = ['medication', 'medicine', 'pill', 'dose', 'prescription', 'remind']
    wellness_keywords = ['exercise', 'diet', 'nutrition', 'sleep', 'stress', 'wellness']
    
    if any(keyword in message_lower for keyword in symptom_keywords):
        return 'symptom'
    elif any(keyword in message_lower for keyword in medication_keywords):
        return 'medication'
    elif any(keyword in message_lower for keyword in wellness_keywords):
        return 'wellness'
    else:
        return 'general'

def extract_health_metrics(message):
    """Extract mentioned health metrics from message"""
    metrics = {}
    
    # Extract heart rate
    hr_match = re.search(r'(\d+)\s*bpm', message.lower())
    if hr_match:
        metrics['heart_rate'] = hr_match.group(1)
    
    # Extract blood pressure
    bp_match = re.search(r'(\d+)/(\d+)', message)
    if bp_match:
        metrics['blood_pressure'] = f"{bp_match.group(1)}/{bp_match.group(2)}"
    
    # Extract weight
    weight_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:lbs|pounds|kg)', message.lower())
    if weight_match:
        metrics['weight'] = weight_match.group(1)
    
    return metrics

def assess_severity(symptoms):
    """Assess symptom severity based on keywords"""
    severe_keywords = ['severe', 'intense', 'unbearable', 'emergency', 'chest pain', 'difficulty breathing']
    moderate_keywords = ['moderate', 'persistent', 'ongoing']
    
    symptoms_lower = symptoms.lower()
    
    if any(keyword in symptoms_lower for keyword in severe_keywords):
        return 'severe'
    elif any(keyword in symptoms_lower for keyword in moderate_keywords):
        return 'moderate'
    else:
        return 'mild'

def generate_symptom_recommendations(symptoms, severity, user_context):
    """Generate specific recommendations based on symptoms"""
    recommendations = []
    
    if severity == 'severe':
        recommendations.append("🚨 Consider seeking immediate medical attention")
        recommendations.append("📞 Contact your healthcare provider or emergency services")
    
    recommendations.extend([
        "💧 Stay hydrated with plenty of fluids",
        "😴 Get adequate rest",
        "🌡️ Monitor your temperature if you have fever",
        "📝 Keep track of your symptoms",
        "👨‍⚕️ Schedule an appointment with your doctor if symptoms persist"
    ])
    
    return recommendations

# Database initialization
@app.before_first_request
def create_tables():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, port=5000)