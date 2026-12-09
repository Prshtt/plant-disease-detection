import os, sys, json, base64, csv
from flask import Flask, render_template, request
from PIL import Image
import requests as http

app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates'),
            static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'))

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

UPLOAD_DIR = '/tmp/uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)

_base = os.path.dirname(__file__)

def _load_csv(filename):
    rows = []
    with open(os.path.join(_base, '..', filename), encoding='cp1252') as f:
        rows = list(csv.DictReader(f))
    return rows

disease_info    = _load_csv('disease_info.csv')
supplement_info = _load_csv('supplement_info.csv')


def gemini_analyze(image_path, hint=None):
    """Call Gemini Vision REST API — no heavy SDK needed."""
    if not GEMINI_API_KEY:
        return None
    try:
        with open(image_path, 'rb') as f:
            img_bytes = f.read()

        ext  = os.path.splitext(image_path)[1].lower()
        mime = 'image/png' if ext == '.png' else 'image/jpeg'
        hint_txt = f"\nCNN hint: '{hint}'." if hint else ""

        prompt = f"""You are AgriAI, a world-class plant pathologist helping farmers globally.
Analyze this plant leaf image carefully.{hint_txt}

Reply ONLY with valid JSON — no markdown, no extra text:
{{
  "plant_name": "Tomato",
  "disease_name": "Early Blight (Alternaria solani)",
  "is_healthy": false,
  "severity": "Moderate",
  "confidence": "High",
  "symptoms": ["Dark brown circular spots with yellow halo", "Lower leaves affected first"],
  "causes": "Fungus Alternaria solani — spreads in warm humid weather above 24°C",
  "affected_parts": ["leaf", "stem"],
  "spread_risk": "High",
  "yield_loss_estimate": "30–50% if untreated within 2 weeks",
  "organic_treatment": ["Neem oil 5ml per litre — spray every 7 days", "Remove and burn infected leaves immediately"],
  "chemical_treatment": ["Mancozeb 75% WP — 2g per litre, spray every 10 days", "Carbendazim 50% WP — 1g per litre"],
  "prevention": ["Use drip irrigation — avoid wetting leaves", "Rotate crops every season"],
  "best_time_to_treat": "Early morning 6–8 AM or late evening",
  "recovery_time": "2–3 weeks with consistent treatment",
  "farmer_advice": "Start treatment today — spray neem oil and remove all spotted leaves. Repeat every 7 days.",
  "urgency": "Act Immediately",
  "weather_conditions": "Humid weather above 24°C, frequent rain",
  "soil_tip": "Ensure well-drained soil; avoid waterlogging",
  "nearby_crop_risk": "High — isolate affected plants to stop spread"
}}

severity: Healthy / Mild / Moderate / Severe / Critical
confidence: High / Medium / Low
spread_risk: Low / Medium / High / Very High
urgency: No Action Needed / Monitor Weekly / Within 1 Week / Act Immediately
If not a plant leaf: set disease_name to "Not a plant image", is_healthy to true."""

        payload = {
            "contents": [{
                "parts": [
                    {"inline_data": {"mime_type": mime, "data": base64.b64encode(img_bytes).decode()}},
                    {"text": prompt}
                ]
            }],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1024}
        }

        resp = http.post(f"{GEMINI_URL}?key={GEMINI_API_KEY}", json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        txt = data['candidates'][0]['content']['parts'][0]['text'].strip()

        if '```json' in txt:
            txt = txt.split('```json')[1].split('```')[0].strip()
        elif '```' in txt:
            txt = txt.split('```')[1].split('```')[0].strip()

        s, e = txt.find('{'), txt.rfind('}') + 1
        if s != -1 and e > s:
            return json.loads(txt[s:e])
    except Exception as ex:
        print(f"Gemini error: {ex}", file=sys.stderr)
    return None


@app.route('/')
def home():
    return render_template('home.html')

@app.route('/contact')
def contact():
    return render_template('contact-us.html')

@app.route('/index')
def ai_engine():
    return render_template('index.html')

@app.route('/mobile-device')
def mobile():
    return render_template('mobile-device.html')

@app.route('/market')
def market():
    return render_template('market.html',
        supplement_image=[r['supplement image'] for r in supplement_info],
        supplement_name=[r['supplement name'] for r in supplement_info],
        disease=[r['disease_name'] for r in disease_info],
        buy=[r['buy link'] for r in supplement_info])

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        img_file = request.files['image']
        file_path = os.path.join(UPLOAD_DIR, img_file.filename)
        img_file.save(file_path)

        gemini = gemini_analyze(file_path)

        # Find best matching disease in CSV
        pred = 0
        title   = gemini.get('disease_name', 'Unknown') if gemini else 'Unknown'
        desc    = gemini.get('causes', '') if gemini else ''
        prevent = '\n'.join(gemini.get('prevention', [])) if gemini else ''

        if gemini and gemini.get('disease_name'):
            dname = gemini['disease_name'].lower()
            for i, row in enumerate(disease_info):
                if any(w in row['disease_name'].lower() for w in dname.split()[:3]):
                    pred = i
                    if not desc:    desc    = row['description']
                    if not prevent: prevent = row['Possible Steps']
                    break

        s = supplement_info[pred]
        d = disease_info[pred]

        # Base64 image for display (Vercel /tmp is ephemeral)
        with open(file_path, 'rb') as f:
            img_b64 = base64.b64encode(f.read()).decode()
        ext  = os.path.splitext(img_file.filename)[1].lower()
        mime = 'image/png' if ext == '.png' else 'image/jpeg'

        return render_template('submit.html',
            title=title, desc=desc, prevent=prevent,
            image_url=d['image_url'], pred=pred,
            sname=s['supplement name'],
            simage=s['supplement image'],
            buy_link=s['buy link'],
            uploaded_image_uri=f"data:{mime};base64,{img_b64}",
            gemini=gemini)
    return render_template('index.html')

@app.route('/scan-any', methods=['GET', 'POST'])
def scan_any():
    gemini, img_data_uri, error = None, None, None
    if not GEMINI_API_KEY:
        error = "GEMINI_API_KEY not set. Add it in Vercel → Project Settings → Environment Variables."
    if request.method == 'POST' and not error:
        img_file = request.files.get('image')
        if img_file and img_file.filename:
            file_path = os.path.join(UPLOAD_DIR, img_file.filename)
            img_file.save(file_path)
            gemini = gemini_analyze(file_path)
            with open(file_path, 'rb') as f:
                img_b64 = base64.b64encode(f.read()).decode()
            ext  = os.path.splitext(img_file.filename)[1].lower()
            mime = 'image/png' if ext == '.png' else 'image/jpeg'
            img_data_uri = f"data:{mime};base64,{img_b64}"
            if not gemini:
                error = "AI analysis failed. Try a clearer leaf photo in good lighting."
    return render_template('scan-any.html',
        gemini=gemini, img_data_uri=img_data_uri,
        error=error, api_configured=bool(GEMINI_API_KEY))
