 let chatHistory = [];
        
        // API Configuration
        const API_BASE_URL = 'http://localhost:5000/api';
        
        function handleKeyPress(event) {
            if (event.key === 'Enter') {
                sendMessage();
            }
        }

        async function sendMessage() {
            const input = document.getElementById('chatInput');
            const message = input.value.trim();
            
            if (!message) return;
            
            // Add user message to chat
            addMessage(message, 'user');
            input.value = '';
            
            // Show typing indicator
            showTypingIndicator();
            
            try {
                // Send to backend API
                const response = await fetch(`${API_BASE_URL}/chat`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        message: message,
                        user_id: 'user123', // In real app, get from authentication
                        history: chatHistory
                    })
                });
                
                if (!response.ok) {
                    throw new Error('Network response was not ok');
                }
                
                const data = await response.json();
                
                // Simulate AI thinking delay
                setTimeout(() => {
                    hideTypingIndicator();
                    addMessage(data.response, 'bot');
                    
                    // Update health metrics if provided
                    if (data.health_metrics) {
                        updateHealthMetrics(data.health_metrics);
                    }
                }, 1500);
                
            } catch (error) {
                hideTypingIndicator();
                addMessage("I'm sorry, I'm having trouble connecting right now. Please try again later.", 'bot');
                console.error('Error:', error);
            }
        }

        function addMessage(content, sender) {
            const messagesContainer = document.getElementById('chatMessages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${sender}`;
            
            const avatar = document.createElement('div');
            avatar.className = `avatar ${sender}-avatar`;
            avatar.textContent = sender === 'user' ? '👤' : '🤖';
            
            const messageContent = document.createElement('div');
            messageContent.className = 'message-content';
            messageContent.innerHTML = formatMessage(content);
            
            messageDiv.appendChild(avatar);
            messageDiv.appendChild(messageContent);
            messagesContainer.appendChild(messageDiv);
            
            // Scroll to bottom
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
            
            // Update chat history
            chatHistory.push({ sender, content });
        }

        function formatMessage(content) {
            // Basic markdown-like formatting
            return content
                .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                .replace(/\*(.*?)\*/g, '<em>$1</em>')
                .replace(/\n/g, '<br>');
        }

        function showTypingIndicator() {
            document.getElementById('typingIndicator').style.display = 'flex';
            const messagesContainer = document.getElementById('chatMessages');
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }

        function hideTypingIndicator() {
            document.getElementById('typingIndicator').style.display = 'none';
        }

        function updateHealthMetrics(metrics) {
            // Update the metrics display based on AI analysis
            if (metrics.heart_rate) {
                document.querySelector('.metric-card:nth-child(1) .metric-value').textContent = metrics.heart_rate;
            }
            if (metrics.steps) {
                document.querySelector('.metric-card:nth-child(2) .metric-value').textContent = metrics.steps;
            }
            if (metrics.sleep) {
                document.querySelector('.metric-card:nth-child(3) .metric-value').textContent = metrics.sleep;
            }
        }

        // Quick Action Functions
        function quickSymptomCheck() {
            addMessage("I'd like to check my symptoms", 'user');
            setTimeout(() => {
                addMessage("I'll help you with symptom checking. Please describe your symptoms in detail, including when they started, their severity, and any related factors.", 'bot');
            }, 1000);
        }

        function medicationReminder() {
            addMessage("Set up medication reminder", 'user');
            setTimeout(() => {
                addMessage("I can help set up medication reminders. What medication do you need to be reminded about, and at what times?", 'bot');
            }, 1000);
        }

        function wellnessTips() {
            const tips = [
                "💧 Stay hydrated - aim for 8 glasses of water daily",
                "🚶‍♂️ Take a 10-minute walk after meals to aid digestion",
                "😴 Maintain a regular sleep schedule - go to bed at the same time each night",
                "🧘‍♀️ Practice deep breathing for 5 minutes to reduce stress",
                "🥗 Include colorful vegetables in your meals for better nutrition"
            ];
            
            const randomTip = tips[Math.floor(Math.random() * tips.length)];
            setTimeout(() => {
                addMessage(`Here's a wellness tip for you: ${randomTip}`, 'bot');
            }, 1000);
        }

        function emergencyContacts() {
            addMessage("Show emergency contacts", 'user');
            setTimeout(() => {
                addMessage("🚨 **Emergency Contacts:**\n\n**Emergency Services:** 911\n**Poison Control:** 1-800-222-1222\n**Your Doctor:** [Add your doctor's number]\n**Pharmacy:** [Add your pharmacy's number]\n\nFor immediate medical emergencies, call 911 or go to the nearest emergency room.", 'bot');
            }, 1000);
        }

        function findDoctor() {
            addMessage("Help me find a doctor", 'user');
            setTimeout(() => {
                addMessage("I can help you find healthcare providers in your area. What type of doctor are you looking for? (e.g., primary care, cardiologist, dermatologist, etc.)", 'bot');
            }, 1000);
        }

        function showHelp() {
            addMessage("How can I use Health Buddy?", 'user');
            setTimeout(() => {
                addMessage("**I can help you with:**\n\n🩺 **Symptom checking** - Describe your symptoms\n💊 **Medication reminders** - Set up alerts\n🏥 **Find doctors** - Locate healthcare providers\n📊 **Health tracking** - Monitor vitals and activities\n🌱 **Wellness tips** - Daily health advice\n🚨 **Emergency info** - Quick access to important contacts\n\n**Remember:** I'm here to provide information and support, but always consult with healthcare professionals for medical decisions.", 'bot');
            }, 1000);
        }

        // Initialize the app
        document.addEventListener('DOMContentLoaded', function() {
            // Focus on input
            document.getElementById('chatInput').focus();
            
            // Load user data (in real app, fetch from backend)
            loadUserData();
        });

        async function loadUserData() {
            try {
                // In a real app, fetch user's health data
                const response = await fetch(`${API_BASE_URL}/user/profile`, {
                    headers: {
                        'Authorization': 'Bearer ' + localStorage.getItem('token')
                    }
                });
                
                if (response.ok) {
                    const userData = await response.json();
                    updateHealthMetrics(userData.health_metrics);
                }
            } catch (error) {
                console.log('User data not available:', error);
            }
        }