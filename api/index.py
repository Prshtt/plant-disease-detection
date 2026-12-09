import os, sys, json, base64
from flask import Flask, render_template, request
from PIL import Image
import pandas as pd

# Template and static folders are at repo root (one level up from api/)
app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates'),
            static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'))

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Load data
_base = os.path.dirname(__file__)
disease_info   = pd.read_csv(os.path.join(_base, '..', 'disease_info.csv'),   encoding='cp1252')
supplement_info= pd.read_csv(os.path.join(_base, '..', 'supplement_info.csv'), encoding='cp1252')

UPLOAD_DIR = '/tmp/uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)


def gemini_analyze(image_path, hint=None):
    """Send leaf image to Gemini and get structured disease analysis."""
    if not GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-1.5-flash')

        with open(image_path, 'rb') as f:
            img_bytes = f.read()

        ext = os.path.splitext(image_path)[1].lower()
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
  "symptoms": ["Dark brown circular spots with yellow halo", "Lower leaves affected first", "Spots enlarge and merge"],
  "causes": "Fungus Alternaria solani — spreads in warm humid weather above 24°C",
  "affected_parts": ["leaf", "stem", "fruit"],
  "spread_risk": "High",
  "yield_loss_estimate": "30–50% if untreated within 2 weeks",
  "organic_treatment": ["Neem oil 5ml per litre — spray every 7 days", "Remove and burn infected leaves immediately", "Copper-based Bordeaux mixture 1% spray"],
  "chemical_treatment": ["Mancozeb 75% WP — 2g per litre, spray every 10 days", "Carbendazim 50% WP — 1g per litre"],
  "prevention": ["Use drip irrigation — avoid wetting leaves", "Maintain 30cm plant spacing for airflow", "Rotate crops every season"],
  "best_time_to_treat": "Early morning 6–8 AM or late evening",
  "recovery_time": "2–3 weeks with consistent treatment",
  "farmer_advice": "Start treatment today — spray neem oil and remove all spotted leaves. Check plants every 3 days and repeat spray.",
  "urgency": "Act Immediately",
  "weather_conditions": "Humid weather above 24°C, frequent rain or overhead irrigation",
  "soil_tip": "Ensure well-drained soil; avoid waterlogging around roots",
  "nearby_crop_risk": "High — isolate affected plants to stop spread to neighbours"
}}

severity: Healthy / Mild / Moderate / Severe / Critical
confidence: High / Medium / Low
spread_risk: Low / Medium / High / Very High
urgency: No Action Needed / Monitor Weekly / Within 1 Week / Act Immediately
If not a plant leaf: set disease_name to "Not a plant image", is_healthy to true."""

        resp = model.generate_content([
            {"mime_type": mime, "data": base64.b64encode(img_bytes).decode()},
            prompt
        ])
        txt = resp.text.strip()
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
        supplement_image=list(supplement_info['supplement image']),
        supplement_name=list(supplement_info['supplement name']),
        disease=list(disease_info['disease_name']),
        buy=list(supplement_info['buy link']))

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        img_file = request.files['image']
        filename = img_file.filename
        file_path = os.path.join(UPLOAD_DIR, filename)
        img_file.save(file_path)

        # Gemini-only analysis (no CNN needed)
        gemini = gemini_analyze(file_path)

        # Map Gemini result to supplement data if disease matches
        pred = 0  # default
        title = gemini.get('disease_name', 'Unknown') if gemini else 'Unknown'
        desc  = gemini.get('causes', '') if gemini else ''
        prevent = '\n'.join(gemini.get('prevention', [])) if gemini else ''

        # Try to find matching disease in our database
        if gemini and gemini.get('disease_name'):
            dname = gemini['disease_name'].lower()
            for i, row in disease_info.iterrows():
                if any(word in row['disease_name'].lower() for word in dname.split()[:3]):
                    pred = i
                    if not desc:
                        desc = row['description']
                    if not prevent:
                        prevent = row['Possible Steps']
                    break

        supplement_name = supplement_info['supplement name'][pred]
        supplement_image_url = supplement_info['supplement image'][pred]
        supplement_buy_link = supplement_info['buy link'][pred]

        # Convert image to base64 for display (Vercel has no persistent /tmp between requests)
        with open(file_path, 'rb') as f:
            img_b64 = base64.b64encode(f.read()).decode()
        ext = os.path.splitext(filename)[1].lower()
        mime = 'image/png' if ext == '.png' else 'image/jpeg'
        img_data_uri = f"data:{mime};base64,{img_b64}"

        return render_template('submit.html',
            title=title, desc=desc, prevent=prevent,
            image_url=disease_info['image_url'][pred],
            pred=pred,
            sname=supplement_name,
            simage=supplement_image_url,
            buy_link=supplement_buy_link,
            uploaded_image_uri=img_data_uri,
            gemini=gemini)
    return render_template('index.html')

@app.route('/scan-any', methods=['GET', 'POST'])
def scan_any():
    gemini = None
    img_data_uri = None
    error = None
    if not GEMINI_API_KEY:
        error = "GEMINI_API_KEY not set. Add it in Vercel environment variables."
    if request.method == 'POST' and not error:
        img_file = request.files.get('image')
        if img_file and img_file.filename:
            file_path = os.path.join(UPLOAD_DIR, img_file.filename)
            img_file.save(file_path)
            gemini = gemini_analyze(file_path)
            with open(file_path, 'rb') as f:
                img_b64 = base64.b64encode(f.read()).decode()
            ext = os.path.splitext(img_file.filename)[1].lower()
            mime = 'image/png' if ext == '.png' else 'image/jpeg'
            img_data_uri = f"data:{mime};base64,{img_b64}"
            if not gemini:
                error = "AI analysis failed. Please try with a clearer leaf photo."
    return render_template('scan-any.html',
        gemini=gemini, img_data_uri=img_data_uri,
        error=error, api_configured=bool(GEMINI_API_KEY))

# Vercel requires the app object to be named 'app'
