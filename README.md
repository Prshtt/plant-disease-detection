# 🌿 LeafScan AI — Plant Disease Detection

> **Free for every farmer. Always.**  
> AI-powered plant disease detection built to protect crops and support agriculture across India and the world.

---

## 👨‍💻 Developer

**Purushottam Gaikwad**  
Full-Stack Developer & AI Engineer  
📸 Instagram: [@Prshttm_gkwd](https://www.instagram.com/Prshttm_gkwd/)  
🔗 GitHub: [github.com/Prshtt](https://github.com/Prshtt)

> *"We didn't build this for the cities — we built this for the fields. For every farmer who carries the weight of the harvest on their shoulders. Technology should serve agriculture, not the other way around."*  
> — Purushottam Gaikwad, Founder · LeafScan AI

---

## 🌾 About LeafScan AI

LeafScan AI uses a **Convolutional Neural Network (CNN)** trained on the PlantVillage dataset to classify leaf images into **39 disease categories** across **14 crop types** with **99% accuracy**.

Built with:
- 🧠 **PyTorch** — Deep learning model (CNN)
- 🌐 **Flask** — Web framework
- 📱 **Bootstrap 5** — Mobile-first responsive UI
- 🌍 **10 Indian Languages** — English, मराठी, हिन्दी, தமிழ், తెలుగు, ಕನ್ನಡ, বাংলা, ગુજરાતી, ਪੰਜਾਬੀ, ଓଡ଼ିଆ

### Supported Crops
🍎 Apple · 🫐 Blueberry · 🍒 Cherry · 🌽 Corn · 🍇 Grape · 🍊 Orange  
🍑 Peach · 🫑 Pepper · 🥔 Potato · 🍓 Raspberry · 🌱 Soybean · 🎃 Squash · 🍓 Strawberry · 🍅 Tomato

---

## 🚀 Run Locally

**Requirements:** Python 3.10+

```bash
# 1. Clone the repo
git clone https://github.com/Prshtt/plant-disease-detection.git
cd plant-disease-detection

# 2. Create & activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
cd "Flask Deployed App"
pip install -r requirements.txt

# 4. Download the AI model (200 MB)
# Get it from: https://drive.google.com/drive/folders/1ewJWAiduGuld_9oGSrTuLumg9y62qS6A
# Save as: Flask Deployed App/plant_disease_model_1_latest.pt

# 5. Run the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

---

## ☁️ Deploy on Render (Free)

This project is ready for one-click deployment on [Render.com](https://render.com):

1. Fork this repo
2. Connect to Render → **New Web Service** → Select this repo
3. Render auto-detects `render.yaml`
4. Add environment variable:
   - `MODEL_URL` = your Google Drive direct link to the model file
5. Click **Deploy** — live in ~10 minutes

---

## 📱 App Screenshots

### 🏠 Home Page
<img src="demo_images/1.png" alt="LeafScan AI Home Page">

### 🤖 AI Engine — Upload & Scan
<img src="demo_images/2.png" alt="AI Engine Page">

### 🛒 Supplements Store
<img src="demo_images/4.png" alt="Supplements Market">

### 👨‍💻 Developer Page
<img src="demo_images/5.png" alt="Developer Contact Page">

---

## ✨ Features

| Feature | Detail |
|---------|--------|
| 🤖 AI Disease Detection | 39 diseases, 99% accuracy |
| 📱 Mobile-First UI | iPhone-class glassmorphism design |
| 🌍 10 Languages | Covers all major Indian languages |
| 📸 Camera Support | Rear camera on mobile for instant scan |
| 💊 Supplement Store | Buy recommended treatments directly |
| 🆓 100% Free | No login, no cost, no limits — ever |

---

## 🤝 Support the Project

This app is **completely free** — the only thing I ask is:

**Follow [@Prshttm_gkwd](https://www.instagram.com/Prshttm_gkwd/) on Instagram 🙏**

You got free AI that costs thousands to build. I just need 1 follow. That's the deal. Fair? 😄

---

## 📄 License

This project is open source. Free to use, free to learn from.  
**Built for farmers. Free for farm use. Always.** 🌾

---

<p align="center">
  Made with ❤️ by <strong>Purushottam Gaikwad</strong> &nbsp;·&nbsp;
  <a href="https://www.instagram.com/Prshttm_gkwd/">@Prshttm_gkwd</a> &nbsp;·&nbsp;
  <a href="https://github.com/Prshtt/plant-disease-detection">github.com/Prshtt</a>
</p>
