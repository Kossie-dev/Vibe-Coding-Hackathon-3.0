-- database_schema.sql
-- Health Buddy Database Schema

CREATE DATABASE IF NOT EXISTS healthbuddy;
USE healthbuddy;

-- Users table
CREATE TABLE user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(80) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Health profile information
    age INT,
    gender VARCHAR(20),
    height FLOAT, -- in cm
    weight FLOAT, -- in kg
    medical_conditions TEXT,
    allergies TEXT,
    
    INDEX idx_email (email),
    INDEX idx_username (username)
);

-- Chat messages table
CREATE TABLE chat_message (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    response TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    message_type VARCHAR(50),
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_timestamp (user_id, timestamp),
    INDEX idx_message_type (message_type)
);

-- Health metrics table
CREATE TABLE health_metric (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    metric_type VARCHAR(50) NOT NULL,
    value VARCHAR(100) NOT NULL,
    unit VARCHAR(20),
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_metric (user_id, metric_type),
    INDEX idx_recorded_at (recorded_at)
);

-- Medications table
CREATE TABLE medication (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    dosage VARCHAR(100),
    frequency VARCHAR(100),
    reminder_times TEXT, -- JSON string of reminder times
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_active (user_id, active)
);

-- Symptom reports table
CREATE TABLE symptom_report (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    symptoms TEXT NOT NULL,
    severity VARCHAR(20),
    duration VARCHAR(100),
    ai_assessment TEXT,
    recommendations TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_created (user_id, created_at),
    INDEX idx_severity (severity)
);

-- Medication reminders table
CREATE TABLE medication_reminder (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    medication_id INT NOT NULL,
    reminder_time TIME NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    last_taken TIMESTAMP NULL,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    FOREIGN KEY (medication_id) REFERENCES medication(id) ON DELETE CASCADE,
    INDEX idx_user_time (user_id, reminder_time),
    INDEX idx_active (is_active)
);

-- Health goals table
CREATE TABLE health_goal (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    goal_type VARCHAR(50) NOT NULL, -- weight_loss, exercise, sleep, etc.
    target_value VARCHAR(100),
    current_value VARCHAR(100),
    target_date DATE,
    status VARCHAR(20) DEFAULT 'active', -- active, completed, paused
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_status (user_id, status)
);

-- Appointments table
CREATE TABLE appointment (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    doctor_name VARCHAR(200),
    specialty VARCHAR(100),
    appointment_date DATETIME NOT NULL,
    location VARCHAR(300),
    notes TEXT,
    reminder_sent BOOLEAN DEFAULT FALSE,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_date (user_id, appointment_date)
);

-- Emergency contacts table
CREATE TABLE emergency_contact (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    relationship VARCHAR(100),
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(120),
    is_primary BOOLEAN DEFAULT FALSE,
    
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    INDEX idx_user_primary (user_id, is_primary)
);

-- Insert sample data for testing
INSERT INTO user (username, email, password_hash, age, gender, height, weight) VALUES
('john_doe', 'john@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj6VpfO/gU7u', 30, 'Male', 175.5, 75.0),
('jane_smith', 'jane@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj6VpfO/gU7u', 28, 'Female', 165.0, 62.0);

-- Insert sample health metrics
INSERT INTO health_metric (user_id, metric_type, value, unit) VALUES
(1, 'heart_rate', '72', 'bpm'),
(1, 'steps', '8200', 'steps'),
(1, 'sleep', '7h 30m', 'hours'),
(1, 'weight', '75.0', 'kg'),
(2, 'heart_rate', '68', 'bpm'),
(2, 'steps', '9500', 'steps'),
(2, 'sleep', '8h 15m', 'hours');

-- Insert sample medications
INSERT INTO medication (user_id, name, dosage, frequency, reminder_times) VALUES
(1, 'Lisinopril', '10mg', 'Once daily', '["08:00"]'),
(1, 'Vitamin D', '1000 IU', 'Once daily', '["08:00"]'),
(2, 'Birth Control', '1 pill', 'Daily', '["21:00"]');

-- Create indexes for better performance
CREATE INDEX idx_chat_message_timestamp ON chat_message(timestamp DESC);
CREATE INDEX idx_health_metric_recorded ON health_metric(recorded_at DESC);
CREATE INDEX idx_symptom_created ON symptom_report(created_at DESC);