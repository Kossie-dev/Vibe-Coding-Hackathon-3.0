# ai_models.py - Advanced AI Health Assistant
import openai
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import joblib
import re
from datetime import datetime, timedelta
import requests
import json

class HealthAIAdvanced:
    def __init__(self):
        self.openai_client = openai
        self.symptom_classifier = None
        self.urgency_classifier = None
        self.load_models()
        
        # Medical knowledge base
        self.medical_conditions = {
            'fever': {
                'symptoms': ['high temperature', 'chills', 'sweating', 'headache'],
                'causes': ['infection', 'inflammation', 'heat exhaustion'],
                'urgency': 'moderate',
                'recommendations': [
                    'Rest and stay hydrated',
                    'Monitor temperature regularly',
                    'Seek medical attention if fever exceeds 103°F (39.4°C)',
                    'Contact doctor if fever persists more than 3 days'
                ]
            },
            'chest_pain': {
                'symptoms': ['chest discomfort', 'pressure', 'tightness', 'burning'],
                'causes': ['heart conditions', 'muscle strain', 'anxiety', 'acid reflux'],
                'urgency': 'high',
                'recommendations': [
                    'Seek immediate medical attention',
                    'Call emergency services if severe',
                    'Do not drive yourself to hospital',
                    'Take prescribed medications if available'
                ]
            },
            'headache': {
                'symptoms': ['head pain', 'pressure', 'throbbing', 'tension'],
                'causes': ['tension', 'migraine', 'dehydration', 'eye strain'],
                'urgency': 'low',
                'recommendations': [
                    'Rest in a quiet, dark room',
                    'Apply cold or warm compress',
                    'Stay hydrated',
                    'Consider over-the-counter pain relievers'
                ]
            }
        }
    
    def load_models(self):
        """Load pre-trained models for symptom and urgency classification"""
        try:
            self.symptom_classifier = joblib.load('models/symptom_classifier.pkl')
            self.urgency_classifier = joblib.load('models/urgency_classifier.pkl')
        except FileNotFoundError:
            print("Pre-trained models not found. Training new models...")
            self.train_models()
    
    def train_models(self):
        """Train symptom classification and urgency assessment models"""
        # Sample training data (in production, use a comprehensive medical dataset)
        training_data = [
            ("I have severe chest pain and shortness of breath", "chest_pain", "high"),
            ("My head hurts and I feel nauseous", "headache", "moderate"),
            ("I have a fever of 102°F and body aches", "fever", "moderate"),
            ("Sharp abdominal pain that won't go away", "abdominal_pain", "high"),
            ("Mild headache after working on computer", "headache", "low"),
            ("Persistent cough with green phlegm", "respiratory", "moderate"),
            ("Severe allergic reaction with swelling", "allergic_reaction", "high"),
            ("Minor cut on finger that's bleeding", "injury", "low"),
            ("Difficulty breathing and wheezing", "respiratory", "high"),
            ("Back pain after lifting heavy object", "musculoskeletal", "moderate")
        ]
        
        # Prepare data for training
        texts = [item[0] for item in training_data]
        symptoms = [item[1] for item in training_data]
        urgencies = [item[2] for item in training_data]
        
        # Create TF-IDF vectors
        vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        X = vectorizer.fit_transform(texts)
        
        # Train symptom classifier
        self.symptom_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.symptom_classifier.fit(X, symptoms)
        
        # Train urgency classifier
        self.urgency_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.urgency_classifier.fit(X, urgencies)
        
        # Save models
        import os
        os.makedirs('models', exist_ok=True)
        joblib.dump(self.symptom_classifier, 'models/symptom_classifier.pkl')
        joblib.dump(self.urgency_classifier, 'models/urgency_classifier.pkl')
        joblib.dump(vectorizer, 'models/vectorizer.pkl')
        
        self.vectorizer = vectorizer
    
    def analyze_symptoms_advanced(self, symptoms_text, user_context=None):
        """Advanced symptom analysis using AI and ML models"""
        # Extract key information
        symptom_info = self.extract_symptom_details(symptoms_text)
        
        # Classify symptom type
        predicted_condition = self.classify_symptoms(symptoms_text)
        
        # Assess urgency
        urgency_level = self.assess_urgency(symptoms_text)
        
        # Get AI-powered analysis
        ai_analysis = self.get_gpt_analysis(symptoms_text, user_context, predicted_condition, urgency_level)
        
        # Generate personalized recommendations
        recommendations = self.generate_recommendations(predicted_condition, urgency_level, user_context)
        
        return {
            'condition_prediction': predicted_condition,
            'urgency_level': urgency_level,
            'symptom_details': symptom_info,
            'ai_analysis': ai_analysis,
            'recommendations': recommendations,
            'follow_up_questions': self.generate_follow_up_questions(predicted_condition)
        }
    
    def extract_symptom_details(self, symptoms_text):
        """Extract structured information from symptom description"""
        details = {
            'severity': None,
            'duration': None,
            'location': None,
            'onset': None,
            'triggers': []
        }
        
        # Extract severity
        severity_patterns = {
            'severe': r'\b(severe|intense|unbearable|excruciating|sharp)\b',
            'moderate': r'\b(moderate|significant|noticeable|persistent)\b',
            'mild': r'\b(mild|slight|minor|dull|aching)\b'
        }
        
        for severity, pattern in severity_patterns.items():
            if re.search(pattern, symptoms_text.lower()):
                details['severity'] = severity
                break
        
        # Extract duration
        duration_pattern = r'(\d+)\s*(minute|hour|day|week|month)s?'
        duration_match = re.search(duration_pattern, symptoms_text.lower())
        if duration_match:
            details['duration'] = f"{duration_match.group(1)} {duration_match.group(2)}s"
        
        # Extract body location
        body_parts = ['head', 'chest', 'back', 'stomach', 'abdomen', 'arm', 'leg', 'throat', 'eye']
        for part in body_parts:
            if part in symptoms_text.lower():
                details['location'] = part
                break
        
        return details
    
    def classify_symptoms(self, symptoms_text):
        """Classify symptoms using trained ML model"""
        if hasattr(self, 'vectorizer') and self.symptom_classifier:
            try:
                X = self.vectorizer.transform([symptoms_text])
                prediction = self.symptom_classifier.predict(X)[0]
                confidence = max(self.symptom_classifier.predict_proba(X)[0])
                
                return {
                    'condition': prediction,
                    'confidence': float(confidence)
                }
            except:
                pass
        
        # Fallback to rule-based classification
        return self.rule_based_classification(symptoms_text)
    
    def rule_based_classification(self, symptoms_text):
        """Rule-based symptom classification as fallback"""
        text_lower = symptoms_text.lower()
        
        classification_rules = {
            'chest_pain': ['chest pain', 'chest pressure', 'heart'],
            'headache': ['headache', 'head pain', 'migraine'],
            'fever': ['fever', 'temperature', 'hot', 'chills'],
            'respiratory': ['cough', 'breathing', 'shortness of breath', 'wheezing'],
            'gastrointestinal': ['stomach', 'nausea', 'vomiting', 'diarrhea'],
            'musculoskeletal': ['back pain', 'joint pain', 'muscle pain']
        }
        
        for condition, keywords in classification_rules.items():
            if any(keyword in text_lower for keyword in keywords):
                return {'condition': condition, 'confidence': 0.7}
        
        return {'condition': 'general', 'confidence': 0.5}
    
    def assess_urgency(self, symptoms_text):
        """Assess urgency level of symptoms"""
        high_urgency_keywords = [
            'chest pain', 'difficulty breathing', 'severe bleeding', 'unconscious',
            'severe headache', 'high fever', 'severe abdominal pain',
            'allergic reaction', 'shortness of breath'
        ]
        
        moderate_urgency_keywords = [
            'persistent', 'worsening', 'moderate pain', 'fever',
            'vomiting', 'severe discomfort'
        ]
        
        text_lower = symptoms_text.lower()
        
        if any(keyword in text_lower for keyword in high_urgency_keywords):
            return 'high'
        elif any(keyword in text_lower for keyword in moderate_urgency_keywords):
            return 'moderate'
        else:
            return 'low'
    
    def get_gpt_analysis(self, symptoms, user_context, predicted_condition, urgency_level):
        """Get detailed analysis from GPT model"""
        context_info = ""
        if user_context:
            context_info = f"""
            Patient Context:
            - Age: {user_context.get('age', 'Unknown')}
            - Gender: {user_context.get('gender', 'Unknown')}
            - Medical History: {user_context.get('conditions', 'None reported')}
            - Allergies: {user_context.get('allergies', 'None reported')}
            """
        
        prompt = f"""
        As a medical AI assistant, analyze these symptoms:
        
        Symptoms: {symptoms}
        Predicted Condition: {predicted_condition['condition']}
        Urgency Level: {urgency_level}
        
        {context_info}
        
        Provide a comprehensive but concise analysis including:
        1. Possible explanations for these symptoms
        2. Factors to consider based on patient context
        3. Warning signs to watch for
        4. General care recommendations
        5. When to seek professional medical help
        
        Important: This is for informational purposes only and should not replace professional medical advice.
        """
        
        try:
            response = self.openai_client.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a knowledgeable but cautious medical AI assistant. Provide helpful information while emphasizing the importance of professional medical care."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=600,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            return "I'm having trouble analyzing your symptoms right now. Please consult with a healthcare professional for proper evaluation."
    
    def generate_recommendations(self, predicted_condition, urgency_level, user_context):
        """Generate personalized recommendations"""
        recommendations = []
        
        # Base recommendations by urgency
        if urgency_level == 'high':
            recommendations.extend([
                "🚨 Seek immediate medical attention",
                "📞 Consider calling emergency services or going to the ER",
                "🚗 Do not drive yourself - have someone else drive or call an ambulance"
            ])
        elif urgency_level == 'moderate':
            recommendations.extend([
                "👨‍⚕️ Schedule an appointment with your doctor within 24-48 hours",
                "📋 Monitor your symptoms and note any changes",
                "📞 Call your healthcare provider if symptoms worsen"
            ])
        else:
            recommendations.extend([
                "🏠 Try home remedies and self-care measures",
                "📊 Monitor your symptoms over the next few days",
                "👨‍⚕️ Consider seeing a doctor if symptoms persist or worsen"
            ])
        
        # Condition-specific recommendations
        condition = predicted_condition['condition']
        if condition in self.medical_conditions:
            recommendations.extend(self.medical_conditions[condition]['recommendations'])
        
        # Personalized recommendations based on user context
        if user_context:
            if user_context.get('age') and int(user_context.get('age', 0)) > 65:
                recommendations.append("👴 Given your age, consider consulting your doctor sooner rather than later")
            
            if user_context.get('conditions'):
                recommendations.append("🏥 Inform your healthcare provider about your existing medical conditions")
        
        return recommendations
    
    def generate_follow_up_questions(self, predicted_condition):
        """Generate follow-up questions to gather more information"""
        condition = predicted_condition['condition']
        
        general_questions = [
            "How long have you been experiencing these symptoms?",
            "On a scale of 1-10, how would you rate the severity?",
            "Have you tried any treatments or medications?",
            "Are there any activities that make it better or worse?"
        ]
        
        specific_questions = {
            'chest_pain': [
                "Does the pain radiate to your arm, jaw, or back?",
                "Do you experience shortness of breath?",
                "Is the pain related to physical activity?"
            ],
            'headache': [
                "Is this different from your usual headaches?",
                "Do you have sensitivity to light or sound?",
                "Have you had any recent head injuries?"
            ],
            'fever': [
                "What is your current temperature?",
                "Do you have any other symptoms like cough or sore throat?",
                "Have you been around anyone who was sick recently?"
            ]
        }
        
        questions = general_questions.copy()
        if condition in specific_questions:
            questions.extend(specific_questions[condition])
        
        return questions[:5]  # Return top 5 questions
    
    def get_health_insights(self, user_id, health_metrics):
        """Generate comprehensive health insights using AI"""
        # Analyze trends in health metrics
        trends = self.analyze_health_trends(health_metrics)
        
        # Generate personalized recommendations
        recommendations = self.generate_health_recommendations(trends)
        
        # Create health score
        health_score = self.calculate_health_score(health_metrics)
        
        prompt = f"""
        Generate personalized health insights for a user based on their health data:
        
        Health Trends: {json.dumps(trends, indent=2)}
        Health Score: {health_score}/100
        
        Provide:
        1. Summary of current health status
        2. Areas of improvement
        3. Positive trends to celebrate
        4. Actionable recommendations
        5. Goals for next week
        
        Keep it encouraging and actionable.
        """
        
        try:
            response = self.openai_client.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a supportive health coach providing personalized insights and motivation."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            return {
                'insights': response.choices[0].message.content.strip(),
                'health_score': health_score,
                'trends': trends,
                'recommendations': recommendations
            }
        
        except Exception as e:
            return {
                'insights': "Keep up the great work tracking your health! Regular monitoring is key to maintaining good health.",
                'health_score': health_score,
                'trends': trends,
                'recommendations': recommendations
            }
    
    def analyze_health_trends(self, health_metrics):
        """Analyze trends in health metrics"""
        trends = {}
        
        # Group metrics by type
        metric_groups = {}
        for metric in health_metrics:
            if metric.metric_type not in metric_groups:
                metric_groups[metric.metric_type] = []
            metric_groups[metric.metric_type].append(metric)
        
        # Analyze trends for each metric
        for metric_type, values in metric_groups.items():
            if len(values) >= 2:
                trends[metric_type] = self.calculate_trend(values)
        
        return trends
    
    def calculate_trend(self, values):
        """Calculate trend direction and magnitude"""
        if len(values) < 2:
            return {'direction': 'stable', 'change': 0}
        
        try:
            # Sort by date
            values.sort(key=lambda x: x.recorded_at)
            
            recent_values = []
            for value in values[-7:]:  # Last 7 readings
                # Extract numeric value
                numeric_value = self.extract_numeric_value(value.value)
                if numeric_value is not None:
                    recent_values.append(numeric_value)
            
            if len(recent_values) < 2:
                return {'direction': 'stable', 'change': 0}
            
            # Calculate trend
            start_avg = sum(recent_values[:3]) / min(3, len(recent_values))
            end_avg = sum(recent_values[-3:]) / min(3, len(recent_values[-3:]))
            
            change_percent = ((end_avg - start_avg) / start_avg) * 100
            
            if abs(change_percent) < 5:
                direction = 'stable'
            elif change_percent > 0:
                direction = 'increasing'
            else:
                direction = 'decreasing'
            
            return {
                'direction': direction,
                'change': change_percent,
                'current_value': recent_values[-1],
                'average': sum(recent_values) / len(recent_values)
            }
        
        except:
            return {'direction': 'stable', 'change': 0}
    
    def extract_numeric_value(self, value_string):
        """Extract numeric value from string"""
        # Remove common units and extract number
        cleaned = re.sub(r'[^\d.]', '', value_string.replace(',', ''))
        try:
            return float(cleaned)
        except:
            return None
    
    def calculate_health_score(self, health_metrics):
        """Calculate overall health score based on metrics"""
        score = 70  # Base score
        
        # Get latest values for key metrics
        latest_metrics = {}
        for metric in health_metrics:
            if metric.metric_type not in latest_metrics:
                latest_metrics[metric.metric_type] = metric
        
        # Score adjustments based on metrics
        for metric_type, metric in latest_metrics.items():
            numeric_value = self.extract_numeric_value(metric.value)
            
            if numeric_value:
                if metric_type == 'heart_rate':
                    if 60 <= numeric_value <= 80:
                        score += 10
                    elif 50 <= numeric_value <= 90:
                        score += 5
                elif metric_type == 'steps':
                    if numeric_value >= 10000:
                        score += 15
                    elif numeric_value >= 7500:
                        score += 10
                    elif numeric_value >= 5000:
                        score += 5
        
        return min(100, max(0, score))
    
    def generate_health_recommendations(self, trends):
        """Generate recommendations based on health trends"""
        recommendations = []
        
        for metric_type, trend in trends.items():
            if metric_type == 'weight':
                if trend['direction'] == 'increasing':
                    recommendations.append("Consider reviewing your diet and increasing physical activity")
                elif trend['direction'] == 'decreasing':
                    recommendations.append("Great job on your weight management!")
            
            elif metric_type == 'steps':
                if trend['direction'] == 'decreasing':
                    recommendations.append("Try to increase your daily walking or activity")
                elif trend['direction'] == 'increasing':
                    recommendations.append("Excellent work on staying active!")
            
            elif metric_type == 'heart_rate':
                if trend['direction'] == 'increasing':
                    recommendations.append("Consider stress management techniques and regular cardio exercise")
        
        # Add general recommendations
        recommendations.extend([
            "Stay consistent with tracking your health metrics",
            "Maintain a regular sleep schedule",
            "Eat a balanced diet with plenty of fruits and vegetables"
        ])
        
        return recommendations[:5]  # Return top 5 recommendations

# Drug interaction checker
class DrugInteractionChecker:
    def __init__(self):
        # In production, use a comprehensive drug database API
        self.drug_database = {
            'warfarin': {
                'interactions': ['aspirin', 'ibuprofen', 'acetaminophen'],
                'warnings': ['Increased bleeding risk']
            },
            'lisinopril': {
                'interactions': ['potassium supplements', 'nsaids'],
                'warnings': ['Monitor blood pressure and kidney function']
            }
        }
    
    def check_interactions(self, medications):
        """Check for drug interactions"""
        interactions = []
        warnings = []
        
        med_names = [med.lower() for med in medications]
        
        for med1 in med_names:
            if med1 in self.drug_database:
                drug_info = self.drug_database[med1]
                
                for med2 in med_names:
                    if med2 != med1 and med2 in drug_info['interactions']:
                        interactions.append({
                            'drug1': med1,
                            'drug2': med2,
                            'severity': 'moderate',
                            'description': f'Potential interaction between {med1} and {med2}'
                        })
                
                warnings.extend(drug_info['warnings'])
        
        return {
            'interactions': interactions,
            'warnings': list(set(warnings))
        }

# Health data analyzer
class HealthDataAnalyzer:
    def __init__(self):
        self.ai_assistant = HealthAIAdvanced()
    
    def analyze_user_health(self, user_data, health_metrics, symptom_reports):
        """Comprehensive health analysis for a user"""
        analysis = {
            'health_score': 0,
            'risk_factors': [],
            'recommendations': [],
            'trends': {},
            'alerts': []
        }
        
        # Calculate health score
        analysis['health_score'] = self.ai_assistant.calculate_health_score(health_metrics)
        
        # Analyze trends
        analysis['trends'] = self.ai_assistant.analyze_health_trends(health_metrics)
        
        # Identify risk factors
        analysis['risk_factors'] = self.identify_risk_factors(user_data, health_metrics)
        
        # Generate recommendations
        analysis['recommendations'] = self.generate_comprehensive_recommendations(
            user_data, health_metrics, symptom_reports
        )
        
        # Check for alerts
        analysis['alerts'] = self.check_health_alerts(user_data, health_metrics, symptom_reports)
        
        return analysis
    
    def identify_risk_factors(self, user_data, health_metrics):
        """Identify potential health risk factors"""
        risk_factors = []
        
        # Age-based risks
        if user_data.age and user_data.age > 65:
            risk_factors.append("Advanced age increases risk for various health conditions")
        
        # BMI calculation if height and weight available
        if user_data.height and user_data.weight:
            bmi = user_data.weight / ((user_data.height / 100) ** 2)
            if bmi > 30:
                risk_factors.append("High BMI may increase risk for diabetes and heart disease")
            elif bmi < 18.5:
                risk_factors.append("Low BMI may indicate nutritional concerns")
        
        # Analyze health metrics for risks
        latest_metrics = {}
        for metric in health_metrics:
            if metric.metric_type not in latest_metrics:
                latest_metrics[metric.metric_type] = metric
        
        # Heart rate risks
        if 'heart_rate' in latest_metrics:
            hr_value = self.ai_assistant.extract_numeric_value(latest_metrics['heart_rate'].value)
            if hr_value and hr_value > 100:
                risk_factors.append("Elevated resting heart rate may indicate cardiovascular stress")
        
        return risk_factors
    
    def generate_comprehensive_recommendations(self, user_data, health_metrics, symptom_reports):
        """Generate comprehensive health recommendations"""
        recommendations = []
        
        # Basic health recommendations
        recommendations.extend([
            "Regular physical activity (150 minutes moderate exercise per week)",
            "Balanced diet rich in fruits, vegetables, and whole grains",
            "Adequate sleep (7-9 hours per night)",
            "Regular health screenings and checkups"
        ])
        
        # Age-specific recommendations
        if user_data.age:
            if user_data.age > 50:
                recommendations.append("Annual comprehensive health screenings")
                recommendations.append("Bone density screening")
            if user_data.age > 40:
                recommendations.append("Regular blood pressure and cholesterol checks")
        
        # Gender-specific recommendations
        if user_data.gender == 'Female':
            recommendations.append("Regular gynecological examinations")
            if user_data.age and user_data.age > 40:
                recommendations.append("Annual mammography screening")
        elif user_data.gender == 'Male':
            if user_data.age and user_data.age > 50:
                recommendations.append("Prostate cancer screening discussion with doctor")
        
        return recommendations[:8]  # Return top 8 recommendations
    
    def check_health_alerts(self, user_data, health_metrics, symptom_reports):
        """Check for health alerts that need attention"""
        alerts = []
        
        # Check recent symptom reports for concerning patterns
        recent_reports = [r for r in symptom_reports 
                         if r.created_at > datetime.utcnow() - timedelta(days=7)]
        
        if len(recent_reports) >= 3:
            alerts.append({
                'type': 'frequent_symptoms',
                'message': 'You have reported symptoms frequently this week. Consider consulting your doctor.',
                'severity': 'moderate'
            })
        
        # Check for medication compliance (this would need medication taking data)
        # alerts for missed medications would go here
        
        # Check vital signs
        latest_metrics = {}
        for metric in health_metrics:
            if metric.metric_type not in latest_metrics:
                latest_metrics[metric.metric_type] = metric
        
        if 'heart_rate' in latest_metrics:
            hr_value = self.ai_assistant.extract_numeric_value(latest_metrics['heart_rate'].value)
            if hr_value and hr_value > 120:
                alerts.append({
                    'type': 'high_heart_rate',
                    'message': 'Your heart rate is elevated. Consider consulting your doctor.',
                    'severity': 'high'
                })
        
        return alerts