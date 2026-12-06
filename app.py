from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import sqlite3
import json
import sys
import os

# ── Module imports ────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from modules.weather import fetch_weather, fetch_forecast
from modules.decision_engine import generate_advice
from modules.crop_advisor import recommend_crops
from modules.alerts import check_alerts

app = Flask(__name__)
CORS(app)

# ── Translations ──────────────────────────────────────────────────
translations = {
    "en": {
        "title": "Farmer Weather Advisor",
        "location": "Location", "weather": "Weather",
        "advice": "Advice", "crop_suggestion": "Crop Suggestion",
        "irrigate_no": "Do NOT irrigate today",
        "irrigate_yes": "Good to irrigate if soil is dry",
        "spray_no": "Avoid fertilizer spraying (High Temp/Rain/Wind)",
        "spray_yes": "Ideal conditions for fertilizer spraying",
        "rain_alert": "High chance of rainfall — prepare accordingly",
        "disease_risk": "Risk of crop disease due to high humidity",
        "sowing_good": "Good day for sowing seeds",
        "sowing_bad": "Not ideal for sowing — wait for better conditions",
        "wind_warning": "Strong winds — delay all field activities",
        "search": "Get Advice",
        "soil_type": "Soil Type",
        "red": "Red Soil", "black": "Black Soil", "alluvial": "Alluvial Soil",
        "temp": "Temp", "humidity": "Humidity", "wind": "Wind", "rain_chance": "Rain Chance",
        "crop_table_crop": "Crop",
        "crop_table_temp": "Ideal Temp",
        "crop_table_rain": "Min Rain",
        "crop_table_soils": "Suitable Soils",
        "crop_table_status": "Suitability",
        "status_yes": "Highly Suitable",
        "status_no": "Not Ideal",
        "crops": {
            "rice": "Rice", "wheat": "Wheat", "cotton": "Cotton",
            "maize": "Maize", "sugarcane": "Sugarcane", "ragi": "Ragi (Finger Millet)"
        }
    },
    "kn": {
        "title": "ರೈತ ಹವಾಮಾನ ಸಲಹೆಗಾರ",
        "location": "ಸ್ಥಳ", "weather": "ಹವಾಮಾನ",
        "advice": "ಸಲಹೆ", "crop_suggestion": "ಬೆಳೆ ಸಲಹೆ",
        "irrigate_no": "ಇಂದು ನೀರಾವರಿ ಮಾಡಬೇಡಿ",
        "irrigate_yes": "ಮಣ್ಣು ಒಣಗಿದ್ದರೆ ನೀರಾವರಿ ಮಾಡಲು ಉತ್ತಮ",
        "spray_no": "ರಸಗೊಬ್ಬರ ಸಿಂಪಡಿಸುವುದನ್ನು ತಪ್ಪಿಸಿ",
        "spray_yes": "ರಸಗೊಬ್ಬರ ಸಿಂಪಡಿಸಲು ಸೂಕ್ತ ಪರಿಸ್ಥಿತಿಗಳು",
        "rain_alert": "ಮಳೆಯಾಗುವ ಹೆಚ್ಚಿನ ಅವಕಾಶವಿದೆ",
        "disease_risk": "ಹೆಚ್ಚಿನ ಆರ್ದ್ರತೆಯಿಂದ ಬೆಳೆ ರೋಗದ ಅಪಾಯ",
        "sowing_good": "ಬಿತ್ತನೆಗೆ ಉತ್ತಮ ದಿನ",
        "sowing_bad": "ಬಿತ್ತನೆಗೆ ಸೂಕ್ತವಲ್ಲ",
        "wind_warning": "ತೀವ್ರ ಗಾಳಿ — ಎಲ್ಲ ಕ್ಷೇತ್ರ ಚಟುವಟಿಕೆಗಳನ್ನು ಮುಂದೂಡಿ",
        "search": "ಸಲಹೆ ಪಡೆಯಿರಿ",
        "soil_type": "ಮಣ್ಣಿನ ಪ್ರಕಾರ",
        "red": "ಕೆಂಪು ಮಣ್ಣು", "black": "ಕಪ್ಪು ಮಣ್ಣು", "alluvial": "ಮೆಕ್ಕಲು ಮಣ್ಣು",
        "temp": "ತಾಪಮಾನ", "humidity": "ಆರ್ದ್ರತೆ", "wind": "ಗಾಳಿ", "rain_chance": "ಮಳೆಯ ಅವಕಾಶ",
        "crop_table_crop": "ಬೆಳೆ",
        "crop_table_temp": "ಸೂಕ್ತ ತಾಪಮಾನ",
        "crop_table_rain": "ಕನಿಷ್ಠ ಮಳೆ",
        "crop_table_soils": "ಸೂಕ್ತ ಮಣ್ಣು",
        "crop_table_status": "ಸೂಕ್ತತೆ",
        "status_yes": "ಅತ್ಯಂತ ಸೂಕ್ತ",
        "status_no": "ಸೂಕ್ತವಲ್ಲ",
        "crops": {
            "rice": "ಭತ್ತ", "wheat": "ಗೋಧಿ", "cotton": "ಹತ್ತಿ",
            "maize": "ಮೆಕ್ಕೆಜೋಳ", "sugarcane": "ಕಬ್ಬು", "ragi": "ರಾಗಿ"
        }
    }
}

# ── DB Setup ──────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect('farmer.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS weather_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        location TEXT, temperature REAL, humidity REAL,
        rain_chance REAL, advice TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

def save_log(location, weather, advice):
    try:
        conn = sqlite3.connect('farmer.db')
        c = conn.cursor()
        c.execute('''INSERT INTO weather_logs (location, temperature, humidity, rain_chance, advice)
                     VALUES (?, ?, ?, ?, ?)''',
                  (location, weather["temp"], weather["humidity"],
                   weather["rain_chance"], json.dumps([a["text"] for a in advice])))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB error: {e}")

# ── Routes ────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/advice', methods=['POST'])
def get_advice():
    data      = request.json
    location  = data.get('location', 'Mysuru')
    soil_type = data.get('soil_type', 'red')
    lang      = data.get('lang', 'en')
    t         = translations.get(lang, translations['en'])

    weather = fetch_weather(location)
    advice  = generate_advice(weather, t)
    crops   = recommend_crops(weather, soil_type, t)
    alerts  = check_alerts(weather)
    save_log(location, weather, advice)

    return jsonify({
        "weather":  weather,
        "advice":   advice,
        "crops":    crops,
        "alerts":   alerts,
        "location": location.capitalize()
    })

@app.route('/api/forecast', methods=['POST'])
def get_forecast():
    data     = request.json
    location = data.get('location', 'Mysuru')
    forecast = fetch_forecast(location)
    return jsonify({"forecast": forecast})

@app.route('/api/translations/<lang>')
def get_translations(lang):
    return jsonify(translations.get(lang, translations['en']))

if __name__ == '__main__':
    init_db()
    print("Farmer Weather Advisor running at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
