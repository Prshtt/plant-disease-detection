import os
import sys
import json
import base64
from flask import Flask, render_template, request, jsonify
from PIL import Image
import torchvision.transforms.functional as TF
import CNN
import numpy as np
import torch
import pandas as pd

MODEL_PATH = "plant_disease_model_1_latest.pt"
MODEL_GDRIVE_ID = "1tYxhWNv8phTRFZXAxjpYSOmVn1wK9bkp"
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

def download_model():
    model_url = os.environ.get("MODEL_URL", f"https://drive.google.com/uc?id={MODEL_GDRIVE_ID}")
    print("Downloading model from Google Drive...")
    try:
        import gdown
        gdown.download(model_url, MODEL_PATH, quiet=False, fuzzy=True)
        print("Model downloaded successfully.")
    except Exception as e:
        print(f"Model download failed: {e}", file=sys.stderr)

if not os.path.exists(MODEL_PATH):
    download_model()

disease_info = pd.read_csv('disease_info.csv', encoding='cp1252')
supplement_info = pd.read_csv('supplement_info.csv', encoding='cp1252')

model = CNN.CNN(39)
model.load_state_dict(torch.load(MODEL_PATH, map_location=torch.device('cpu')))
model.eval()

def prediction(image_path):
    image = Image.open(image_path).convert('RGB')
    image = image.resize((224, 224))
    input_data = TF.to_tensor(image)
    input_data = input_data.view((-1, 3, 224, 224))
    output = model(input_data)
    output = output.detach().numpy()
    index = np.argmax(output)
    return index


def get_gemini_analysis(image_path, cnn_disease_name=None):
    """Get comprehensive plant disease analysis from Gemini Vision AI."""
    if not GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        gemini = genai.GenerativeModel('gemini-1.5-flash')

        with open(image_path, 'rb') as f:
            image_bytes = f.read()

        # Detect image mime type
        ext = os.path.splitext(image_path)[1].lower()
        mime = 'image/png' if ext == '.png' else 'image/jpeg'

        hint = f"\nThe CNN classifier detected: '{cnn_disease_name}'." if cnn_disease_name else ""

        prompt = f"""You are AgriAI, a world-class plant pathologist and agricultural expert helping farmers globally.
Carefully analyze this plant leaf image.{hint}

Respond ONLY with valid JSON — no markdown, no extra text, just the JSON object:
{{
  "plant_name": "Common plant name (e.g. Tomato, Wheat, Rice)",
  "disease_name": "Full scientific + common name, or 'Healthy' if no disease",
  "is_healthy": false,
  "severity": "Mild",
  "confidence": "High",
  "symptoms": ["Visible symptom 1", "Visible symptom 2", "Visible symptom 3"],
  "causes": "Exact pathogen/cause: fungus, bacteria, virus, nutrient deficiency, etc.",
  "affected_parts": ["leaf", "stem", "fruit"],
  "spread_risk": "High",
  "yield_loss_estimate": "30-50% if untreated within 2 weeks",
  "organic_treatment": [
    "Neem oil 5ml per litre of water — spray every 7 days",
    "Remove and burn infected leaves immediately",
    "Spray copper-based Bordeaux mixture (1%)"
  ],
  "chemical_treatment": [
    "Mancozeb 75% WP — 2g per litre, spray every 10 days",
    "Carbendazim 50% WP — 1g per litre"
  ],
  "prevention": [
    "Avoid overhead irrigation — use drip irrigation",
    "Maintain 30cm spacing between plants for airflow",
    "Rotate crops every season"
  ],
  "best_time_to_treat": "Early morning (6–8 AM) or late evening to avoid evaporation",
  "recovery_time": "2–3 weeks with consistent treatment",
  "farmer_advice": "Plain language 2-sentence advice a farmer can immediately act on.",
  "urgency": "Act Immediately",
  "weather_conditions": "Favoured by humid/wet conditions above 25°C",
  "soil_tip": "Ensure well-drained soil; avoid waterlogging",
  "nearby_crop_risk": "High — isolate affected plants to prevent spread"
}}

RULES:
- severity: one of Healthy / Mild / Moderate / Severe / Critical
- confidence: one of High / Medium / Low
- spread_risk: one of Low / Medium / High / Very High
- urgency: one of No Action Needed / Monitor Weekly / Within 1 Week / Act Immediately
- If image is not a plant leaf, set disease_name to 'Not a plant image' and is_healthy to true
- Always give practical dosages farmers can follow
- If multiple diseases visible, describe the dominant one
- Keep farmer_advice simple — no jargon"""

        response = gemini.generate_content([
            {"mime_type": mime, "data": base64.b64encode(image_bytes).decode()},
            prompt
        ])

        text = response.text.strip()
        # Strip markdown code fences if present
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0].strip()
        elif '```' in text:
            text = text.split('```')[1].split('```')[0].strip()

        start = text.find('{')
        end = text.rfind('}') + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
    except Exception as e:
        print(f"Gemini analysis error: {e}", file=sys.stderr)
    return None


def get_gemini_universal(image_path):
    """Universal plant scan — no CNN needed, works for ANY plant worldwide."""
    return get_gemini_analysis(image_path, cnn_disease_name=None)


app = Flask(__name__)
os.makedirs('static/uploads', exist_ok=True)

@app.route('/')
def home_page():
    return render_template('home.html')

@app.route('/contact')
def contact():
    return render_template('contact-us.html')

@app.route('/index')
def ai_engine_page():
    return render_template('index.html')

@app.route('/mobile-device')
def mobile_device_detected_page():
    return render_template('mobile-device.html')

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        image = request.files['image']
        filename = image.filename
        file_path = os.path.join('static/uploads', filename)
        image.save(file_path)

        pred = prediction(file_path)
        title = disease_info['disease_name'][pred]
        description = disease_info['description'][pred]
        prevent = disease_info['Possible Steps'][pred]
        image_url = disease_info['image_url'][pred]
        supplement_name = supplement_info['supplement name'][pred]
        supplement_image_url = supplement_info['supplement image'][pred]
        supplement_buy_link = supplement_info['buy link'][pred]

        # Gemini deep analysis
        gemini_data = get_gemini_analysis(file_path, cnn_disease_name=title)

        return render_template('submit.html',
                               title=title, desc=description,
                               prevent=prevent, image_url=image_url, pred=pred,
                               sname=supplement_name, simage=supplement_image_url,
                               buy_link=supplement_buy_link,
                               uploaded_image=filename,
                               gemini=gemini_data)

@app.route('/scan-any', methods=['GET', 'POST'])
def scan_any():
    """Universal plant scanner — any plant, any disease, powered by Gemini."""
    gemini_data = None
    uploaded_image = None
    error = None

    if not GEMINI_API_KEY:
        error = "GEMINI_API_KEY not configured. Please set it in your environment."

    if request.method == 'POST' and not error:
        image = request.files.get('image')
        if image and image.filename:
            filename = image.filename
            file_path = os.path.join('static/uploads', filename)
            image.save(file_path)
            uploaded_image = filename
            gemini_data = get_gemini_universal(file_path)
            if not gemini_data:
                error = "AI analysis failed. Please try again with a clearer leaf photo."

    return render_template('scan-any.html',
                           gemini=gemini_data,
                           uploaded_image=uploaded_image,
                           error=error,
                           api_configured=bool(GEMINI_API_KEY))

@app.route('/market', methods=['GET', 'POST'])
def market():
    return render_template('market.html',
                           supplement_image=list(supplement_info['supplement image']),
                           supplement_name=list(supplement_info['supplement name']),
                           disease=list(disease_info['disease_name']),
                           buy=list(supplement_info['buy link']))

if __name__ == '__main__':
    app.run(debug=True)
