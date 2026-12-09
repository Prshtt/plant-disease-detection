import os, sys, json, base64, csv
from flask import Flask, render_template, request, jsonify
import requests as http

app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates'),
            static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'))

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip().lstrip('﻿')
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
# Try flash-2 first, fall back to 1.5
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite"]

UPLOAD_DIR = '/tmp/uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)

_base = os.path.dirname(__file__)

def _load_csv(filename):
    with open(os.path.join(_base, '..', filename), encoding='cp1252') as f:
        return list(csv.DictReader(f))

supplement_info = _load_csv('supplement_info.csv')
disease_info    = _load_csv('disease_info.csv')


def _gemini_post(payload):
    """Try each Gemini model until one works. Returns (text, error)."""
    if not GEMINI_API_KEY:
        return None, "GEMINI_API_KEY not set in environment variables."
    last_err = ""
    for model in GEMINI_MODELS:
        url = f"{GEMINI_BASE}/{model}:generateContent?key={GEMINI_API_KEY}"
        try:
            resp = http.post(url, json=payload, timeout=45)
            if resp.status_code == 200:
                data = resp.json()
                txt = data['candidates'][0]['content']['parts'][0]['text']
                return txt.strip(), None
            else:
                last_err = f"HTTP {resp.status_code}: {resp.text[:200]}"
        except Exception as ex:
            last_err = str(ex)
    return None, last_err


def _parse_json(txt):
    """Extract JSON object from Gemini response text."""
    if not txt:
        return None
    if '```json' in txt:
        txt = txt.split('```json')[1].split('```')[0].strip()
    elif '```' in txt:
        txt = txt.split('```')[1].split('```')[0].strip()
    s, e = txt.find('{'), txt.rfind('}') + 1
    if s != -1 and e > s:
        try:
            return json.loads(txt[s:e])
        except Exception:
            pass
    return None


VISION_PROMPT = """You are AgriAI, a world-class plant pathologist helping farmers globally.
Analyze this plant leaf image carefully.

Reply ONLY with valid JSON — no markdown, no extra text:
{
  "plant_name": "Tomato",
  "disease_name": "Early Blight (Alternaria solani)",
  "is_healthy": false,
  "severity": "Moderate",
  "confidence": "High",
  "symptoms": ["Dark brown circular spots with yellow halo", "Lower leaves affected first", "Spots enlarge and coalesce"],
  "causes": "Fungus Alternaria solani — spreads in warm humid weather above 24C",
  "affected_parts": ["leaf", "stem", "fruit"],
  "spread_risk": "High",
  "yield_loss_estimate": "30-50% if untreated within 2 weeks",
  "organic_treatment": ["Neem oil 5ml per litre — spray every 7 days", "Remove and burn infected leaves immediately", "Copper-based Bordeaux mixture 1% spray"],
  "chemical_treatment": ["Mancozeb 75% WP — 2g per litre, spray every 10 days", "Carbendazim 50% WP — 1g per litre of water"],
  "prevention": ["Use drip irrigation — avoid wetting leaves", "Maintain 30cm plant spacing for airflow", "Rotate crops every season", "Remove crop debris after harvest"],
  "best_time_to_treat": "Early morning 6-8 AM or late evening",
  "recovery_time": "2-3 weeks with consistent treatment",
  "farmer_advice": "Start treatment today — spray neem oil and remove all spotted leaves. Repeat every 7 days until plants recover.",
  "urgency": "Act Immediately",
  "weather_conditions": "Humid weather above 24C, frequent rain or overhead irrigation",
  "soil_tip": "Ensure well-drained soil; avoid waterlogging around roots",
  "nearby_crop_risk": "High — isolate affected plants to stop spread to neighbours"
}

RULES:
severity: Healthy / Mild / Moderate / Severe / Critical
confidence: High / Medium / Low
spread_risk: Low / Medium / High / Very High
urgency: No Action Needed / Monitor Weekly / Within 1 Week / Act Immediately
If image is not a plant leaf at all: set disease_name to "Not a plant image", is_healthy to true, confidence to Low"""


_MIME_MAP = {
    '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.png': 'image/png',  '.webp': 'image/webp',
    '.gif': 'image/gif',  '.heic': 'image/heic',
    '.heif': 'image/heif',
}
_MAX_IMAGE_BYTES = 4 * 1024 * 1024  # 4 MB Gemini inline limit

def gemini_vision(image_path):
    """Analyze a plant leaf image with Gemini Vision."""
    try:
        with open(image_path, 'rb') as f:
            img_bytes = f.read()

        if len(img_bytes) > _MAX_IMAGE_BYTES:
            return None, "Image is too large (max 4 MB). Please upload a smaller photo."

        ext  = os.path.splitext(image_path)[1].lower()
        mime = _MIME_MAP.get(ext, 'image/jpeg')

        payload = {
            "contents": [{"parts": [
                {"inline_data": {"mime_type": mime, "data": base64.b64encode(img_bytes).decode()}},
                {"text": VISION_PROMPT}
            ]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1500}
        }
        txt, err = _gemini_post(payload)
        if err:
            return None, err
        result = _parse_json(txt)
        if result:
            return result, None
        # Fallback: try returning raw text as a simple result
        if txt:
            return {"disease_name": "Analysis Complete", "farmer_advice": txt,
                    "is_healthy": False, "severity": "Unknown", "confidence": "Low",
                    "symptoms": [], "organic_treatment": [], "chemical_treatment": [],
                    "prevention": [], "urgency": "Monitor Weekly"}, None
        return None, "Could not parse AI response. Please try again with a clearer leaf photo."
    except Exception as ex:
        return None, str(ex)


def gemini_text(query):
    """Answer a text question about plant diseases with Gemini."""
    prompt = f"""You are AgriAI, an expert plant pathologist and agricultural advisor helping farmers globally.

Answer this question about plant disease / farming:
"{query}"

Reply with valid JSON only:
{{
  "question": "{query}",
  "answer": "Clear, detailed answer for a farmer",
  "plant_name": "Plant name if specific, else 'General'",
  "disease_name": "Disease name if specific, else ''",
  "quick_tips": ["Tip 1", "Tip 2", "Tip 3"],
  "organic_treatment": ["...", "..."],
  "chemical_treatment": ["...", "..."],
  "prevention": ["...", "..."],
  "urgency": "No Action Needed",
  "farmer_advice": "2 sentences of simple, plain language advice"
}}

If not a plant/farming question: set answer to "I specialise in plant diseases and farming advice. Please ask about crops, diseases, or agricultural problems."
urgency options: No Action Needed / Monitor Weekly / Within 1 Week / Act Immediately"""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1200}
    }
    txt, err = _gemini_post(payload)
    if err:
        return None, err
    result = _parse_json(txt)
    if result:
        return result, None
    # Fallback: return plain text answer
    return {"answer": txt, "quick_tips": [], "farmer_advice": txt}, None


# ─── Routes ──────────────────────────────────────────────────────────────────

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

        gemini, err = gemini_vision(file_path)

        # Build base64 URI for display
        with open(file_path, 'rb') as f:
            img_b64 = base64.b64encode(f.read()).decode()
        ext  = os.path.splitext(img_file.filename)[1].lower()
        mime = 'image/png' if ext == '.png' else 'image/jpeg'
        img_uri = f"data:{mime};base64,{img_b64}"

        if not gemini:
            return render_template('index.html', error=err or "AI analysis failed. Please try again with a clear leaf photo in good lighting.")

        # Try to match disease to supplement
        pred = 0
        if gemini.get('disease_name'):
            dname = gemini['disease_name'].lower()
            for i, row in enumerate(disease_info):
                if any(w in row['disease_name'].lower() for w in dname.split()[:3] if len(w) > 3):
                    pred = i
                    break

        s = supplement_info[pred]
        d = disease_info[pred]

        return render_template('submit.html',
            title=gemini.get('disease_name', 'Unknown'),
            desc=gemini.get('causes', d.get('description', '')),
            prevent='\n'.join(gemini.get('prevention', [])) or d.get('Possible Steps', ''),
            image_url=d.get('image_url', ''),
            pred=pred,
            sname=s['supplement name'],
            simage=s['supplement image'],
            buy_link=s['buy link'],
            uploaded_image_uri=img_uri,
            gemini=gemini)
    return render_template('index.html')

@app.route('/scan-any', methods=['GET', 'POST'])
def scan_any():
    gemini, img_uri, err = None, None, None
    if not GEMINI_API_KEY:
        err = "GEMINI_API_KEY not configured. Add it in Vercel → Project Settings → Environment Variables."
    if request.method == 'POST' and not err:
        img_file = request.files.get('image')
        if img_file and img_file.filename:
            file_path = os.path.join(UPLOAD_DIR, img_file.filename)
            img_file.save(file_path)
            gemini, api_err = gemini_vision(file_path)
            with open(file_path, 'rb') as f:
                img_b64 = base64.b64encode(f.read()).decode()
            ext  = os.path.splitext(img_file.filename)[1].lower()
            mime = 'image/png' if ext == '.png' else 'image/jpeg'
            img_uri = f"data:{mime};base64,{img_b64}"
            if not gemini:
                err = api_err or "Analysis failed. Try a clearer leaf photo."
    return render_template('scan-any.html',
        gemini=gemini, img_data_uri=img_uri,
        error=err, api_configured=bool(GEMINI_API_KEY))

@app.route('/ask', methods=['GET', 'POST'])
def ask():
    """Gemini text search — ask anything about plant diseases."""
    result, err, query = None, None, ''
    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        if query:
            if not GEMINI_API_KEY:
                err = "GEMINI_API_KEY not configured."
            else:
                result, err = gemini_text(query)
    return render_template('ask.html', result=result, error=err, query=query,
                           api_configured=bool(GEMINI_API_KEY))

@app.route('/api/ask', methods=['POST'])
def api_ask():
    """JSON API for inline AI search (used by home + AI engine pages)."""
    try:
        data = request.get_json(force=True, silent=True) or {}
        query = data.get('query', '').strip()
        if not query:
            return jsonify({"error": "No query provided"}), 400
        if not GEMINI_API_KEY:
            return jsonify({"error": "AI service not configured. Please contact the administrator."}), 503
        result, err = gemini_text(query)
        if err:
            return jsonify({"error": f"AI analysis failed: {err}"}), 500
        if not result:
            return jsonify({"error": "No response from AI. Please try again."}), 500
        return jsonify(result)
    except Exception as ex:
        print(f"/api/ask error: {ex}", file=sys.stderr)
        return jsonify({"error": str(ex)}), 500
