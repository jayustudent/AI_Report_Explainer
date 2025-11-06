from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import json
import requests
import os

app = Flask(__name__)

# Enable CORS for development (allowing frontend JS to talk to Flask)
CORS(app) 

# --- Gemini API Configuration ---
# NOTE: In a real environment, you would use os.environ.get('GEMINI_API_KEY')
# For local testing, replace 'YOUR_API_KEY' with your actual Gemini API key.
API_KEY = "AIzaSyAI11S4adJ0aBxTopgXK1uNAmBlcNGJaCY" 
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key={API_KEY}"

def call_gemini_api(prompt, system_instruction, response_schema=None):
    """Centralized function to call the Gemini API."""
    if API_KEY == "AIzaSyAI11S4adJ0aBxTopgXK1uNAmBlcNGJaCY":
        return {"error": "API Key not configured in app.py"}, 500

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "systemInstruction": {"parts": [{"text": system_instruction}]},
    }
    
    if response_schema:
        payload["generationConfig"] = {
            "responseMimeType": "application/json",
            "responseSchema": response_schema
        }

    try:
        response = requests.post(
            GEMINI_URL,
            headers={'Content-Type': 'application/json'},
            data=json.dumps(payload)
        )
        response.raise_for_status()
        
        result = response.json()
        
        # Extract content (handling JSON or text response)
        content_part = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0]
        
        if response_schema:
            return json.loads(content_part.get('text', '{}')), 200
        else:
            return content_part.get('text', 'Could not generate response.'), 200

    except requests.exceptions.HTTPError as errh:
        return {"error": f"HTTP Error: {errh}"}, 500
    except requests.exceptions.ConnectionError as errc:
        return {"error": f"Error Connecting: {errc}"}, 500
    except Exception as e:
        print(f"General API Error: {e}")
        return {"error": f"General API error: {e}"}, 500


# --- Flask Routes ---

@app.route('/')
def index():
    """Renders the main frontend template."""
    # Renders the new template file for the AI Health Report Explainer
    return render_template('reports/ai_health_report_explainer.html')


@app.route('/api/upload_and_explain', methods=['POST'])
def upload_and_explain():
    """Handles file upload (assumed .txt) and sends content for multilingual explanation."""
    
    # Check if a file was sent in the request
    if 'report_file' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
    
    file = request.files['report_file']
    language = request.form.get('language', 'English')
    
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    if file:
        try:
            # Read the file content (assumes text/plain content)
            report_text = file.read().decode('utf-8')
        except Exception as e:
            return jsonify({"error": f"Could not read file content: {e}"}), 500
        
        if not report_text.strip():
            return jsonify({"error": "Uploaded file is empty or contains no text."}), 400

        # Pass the extracted text to Gemini
        system_prompt = f"You are a medical explainer. Explain the full report content briefly and clearly, suitable for a general audience. Deliver the explanation in the language: {language}."
        prompt = f"Explain the following medical report: {report_text}"

        text, status = call_gemini_api(prompt, system_prompt)
        
        if status != 200:
            return jsonify(text), status
        
        return jsonify({"explanation": text}), 200
    
    return jsonify({"error": "File processing failed unexpectedly."}), 500

@app.route('/api/diet_plan', methods=['POST'])
def get_diet_plan():
    """Generates a brief diet plan using Gemini API."""
    data = request.json
    condition = data.get('condition')
    
    system_prompt = "You are a friendly, certified nutritionist. Provide a brief, actionable 5-point diet and lifestyle plan for the patient's condition. Use bullet points."
    prompt = f"Condition: {condition}. What are the 5 most important diet changes I should consider?"

    text, status = call_gemini_api(prompt, system_prompt)
    if status != 200:
        return jsonify(text), status
        
    return jsonify({"plan": text}), 200

@app.route('/api/recovery_prediction', methods=['POST'])
def get_recovery_prediction():
    """Predicts recovery rate based on user input using Gemini API and structured JSON."""
    data = request.json
    health_answers = data.get('answers') # e.g., ["I exercise 3 times a week", "I smoke", "My blood pressure is 130/85"]
    
    schema = {
        "type": "OBJECT",
        "properties": {
            "prediction": {"type": "STRING", "description": "A concise, single-sentence prediction summary."},
            "rate_percentage": {"type": "NUMBER", "description": "Predicted recovery rate (0-100)."},
            "timeline": {"type": "STRING", "description": "Estimated recovery timeline (e.g., '3 to 6 weeks')."}
        }
    }

    system_prompt = "You are an AI health model. Analyze the provided lifestyle and current health data to predict a recovery outlook. Your response must strictly follow the required JSON schema."
    prompt = f"Based on these patient inputs, provide a recovery outlook: {', '.join(health_answers)}"

    json_data, status = call_gemini_api(prompt, system_instruction, response_schema=schema)
    if status != 200:
        return jsonify(json_data), status
        
    return jsonify({"recovery_data": json_data}), 200


if __name__ == '__main__':
    # Database initialization removed as per user request.
    # Run the Flask app on a common port for local development
    app.run(debug=True, port=5000)