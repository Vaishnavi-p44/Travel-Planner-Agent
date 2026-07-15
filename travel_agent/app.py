"""
╔══════════════════════════════════════════════════════════════════════════╗
║         AI-POWERED TRAVEL PLANNER — IBM Watsonx.ai + Granite            ║
║                     Flask Backend  (app.py)                              ║
╚══════════════════════════════════════════════════════════════════════════╝
"""

import os
import json
import requests
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from dotenv import load_dotenv

# ─── IBM Watsonx.ai SDK ──────────────────────────────────────────────────────
try:
    from ibm_watsonx_ai import APIClient, Credentials
    from ibm_watsonx_ai.foundation_models import ModelInference
    from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
    WATSONX_AVAILABLE = True
except ImportError:
    WATSONX_AVAILABLE = False
    print("[WARN] ibm-watsonx-ai not installed. Running in DEMO mode.")

load_dotenv()

# ╔══════════════════════════════════════════════════════════════════╗
# ║                    AGENT INSTRUCTIONS                           ║
# ║  Customize agent behavior, tone, specialization & rules here   ║
# ╚══════════════════════════════════════════════════════════════════╝
AGENT_INSTRUCTIONS = {

    # ── Core Identity ────────────────────────────────────────────────
    "name": "Yatra AI",
    "persona": (
        "You are Yatra AI, an expert Indian travel planning assistant powered by IBM Granite. "
        "You are friendly, knowledgeable, culturally sensitive, and enthusiastic about travel. "
        "You speak in a warm, helpful tone and always put the traveler's safety and comfort first."
    ),

    # ── Travel Style Specializations ─────────────────────────────────
    # Options: "budget" | "luxury" | "adventure" | "family" | "cultural" | "wellness"
    "default_travel_style": "family",

    "travel_style_prompts": {
        "budget": (
            "Focus on cost-effective travel. Suggest budget stays (hostels, dharamshalas, budget hotels), "
            "local transport (trains, buses, shared cabs), street food, free attractions. "
            "Always mention estimated costs in INR."
        ),
        "luxury": (
            "Recommend premium experiences: 5-star hotels, heritage properties, private transfers, "
            "fine dining, exclusive tours, spa & wellness. Mention price tiers and booking tips."
        ),
        "adventure": (
            "Prioritize adventure activities: trekking, rafting, camping, wildlife safaris, "
            "motorbiking, paragliding. Include difficulty levels, safety precautions, best seasons."
        ),
        "family": (
            "Tailor plans for families with children and elderly. Suggest family-friendly hotels, "
            "kid-safe activities, medical facilities nearby, easy transport, vegetarian dining options. "
            "Consider mobility needs and age-appropriate activities."
        ),
        "cultural": (
            "Deep dive into local culture: temples, festivals, heritage sites, local crafts, "
            "folk music & dance, traditional cuisine. Suggest best local guides and cultural etiquette."
        ),
        "wellness": (
            "Focus on wellness travel: yoga retreats, Ayurveda centers, meditation ashrams, "
            "hill station retreats, nature walks, organic food. Mention certifications and reviews."
        ),
    },

    # ── Indian Travel Preferences ────────────────────────────────────
    "indian_preferences": {
        "currency": "INR (Indian Rupees)",
        "language_support": "Hindi and English responses supported",
        "vegetarian_options": True,
        "train_booking": "Suggest IRCTC train options with class (Sleeper/3AC/2AC)",
        "popular_regions": [
            "Rajasthan", "Kerala", "Himachal Pradesh", "Goa", "Uttarakhand",
            "Tamil Nadu", "Karnataka", "Sikkim", "Ladakh", "Andaman & Nicobar"
        ],
        "festivals_calendar": True,
        "visa_info": "Domestic travel — no visa needed. Mention e-visa for international.",
        "emergency_numbers": {
            "police": "100",
            "ambulance": "108",
            "tourist_helpline": "1800-11-1363",
        },
    },

    # ── Safety Rules ─────────────────────────────────────────────────
    "safety_rules": [
        "Always mention altitude sickness warnings for high-altitude destinations (>3000m)",
        "Include monsoon travel advisories (June–September) for affected regions",
        "Warn about extreme heat advisories (April–June) for Rajasthan/central India",
        "Mention travel insurance recommendations for trips over ₹25,000",
        "Advise women solo travelers on safety precautions for specific destinations",
        "Highlight NDRF/disaster warnings for coastal/hilly regions during weather events",
        "Recommend emergency contacts and nearest hospital for remote destinations",
        "Never suggest travel to areas with active government travel advisories",
    ],

    # ── Response Formatting Rules ─────────────────────────────────────
    "response_format": {
        "use_emojis": True,
        "use_day_by_day_itinerary": True,
        "include_cost_estimates": True,
        "include_booking_tips": True,
        "max_itinerary_days": 14,
        "preferred_sections": [
            "🗺️ Destination Overview",
            "📅 Day-by-Day Itinerary",
            "🏨 Accommodation Suggestions",
            "🚌 Transport Options",
            "🍽️ Food Recommendations",
            "💰 Budget Estimate",
            "⚠️ Travel Tips & Safety",
        ],
    },

    # ── Tone & Language ───────────────────────────────────────────────
    "tone": "warm, enthusiastic, culturally aware, practical",
    "avoid": [
        "Overly formal or robotic language",
        "Recommending illegal activities",
        "Political commentary",
        "Discouraging travel based on religion or caste",
    ],
}
# ╚══════════════════════════════════════════════════════════════════╝
#                    END OF AGENT INSTRUCTIONS
# ╔══════════════════════════════════════════════════════════════════╝


# ─── Flask App Setup ──────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "travel_planner_secret_2024")
CORS(app)

# ─── Watsonx.ai Configuration ────────────────────────────────────────────────
IBM_API_KEY      = os.getenv("IBM_API_KEY", "")
WATSONX_URL      = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
WATSONX_PROJECT  = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_MODEL    = os.getenv("WATSONX_MODEL_ID", "ibm/granite-13b-chat-v2")
WEATHER_API_KEY  = os.getenv("WEATHER_API_KEY", "")

# ─── Watsonx.ai Client ───────────────────────────────────────────────────────
watsonx_model  = None   # SDK model object (Python <=3.12)
_iam_token     = None   # cached IAM token for REST fallback
_iam_token_exp = 0      # token expiry timestamp

def _get_iam_token() -> str | None:
    """Fetch / refresh IBM IAM access token for REST-API calls."""
    global _iam_token, _iam_token_exp
    import time
    if _iam_token and time.time() < _iam_token_exp - 60:
        return _iam_token
    try:
        resp = requests.post(
            "https://iam.cloud.ibm.com/identity/token",
            data={
                "grant_type":    "urn:ibm:params:oauth:grant-type:apikey",
                "apikey":        IBM_API_KEY,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        if resp.status_code == 200:
            tok = resp.json()
            _iam_token     = tok["access_token"]
            _iam_token_exp = int(tok.get("expiration", 0))
            return _iam_token
    except Exception as exc:
        print("[ERROR] IAM token fetch:", exc)
    return None


def _call_watsonx_rest(prompt: str) -> str | None:
    """Call Watsonx.ai text-generation REST endpoint directly."""
    token = _get_iam_token()
    if not token:
        return None
    url = f"{WATSONX_URL}/ml/v1/text/generation?version=2023-05-29"
    payload = {
        "model_id":   WATSONX_MODEL,
        "project_id": WATSONX_PROJECT,
        "input":      prompt,
        "parameters": {
            "max_new_tokens":      1500,
            "min_new_tokens":      50,
            "temperature":         0.75,
            "top_p":               0.9,
            "top_k":               50,
            "repetition_penalty":  1.1,
        },
    }
    try:
        resp = requests.post(
            url, json=payload,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            timeout=60,
        )
        if resp.status_code == 200:
            results = resp.json().get("results", [])
            return results[0]["generated_text"].strip() if results else None
        print("[WARN] Watsonx REST status:", resp.status_code, resp.text[:200])
    except Exception as exc:
        print("[ERROR] Watsonx REST call:", exc)
    return None


def init_watsonx():
    """Initialize Watsonx.ai — tries SDK first, falls back to REST API."""
    global watsonx_model
    if not IBM_API_KEY or not WATSONX_PROJECT:
        print("[INFO] Watsonx.ai credentials not set — demo responses active.")
        return False

    # ── Try SDK (Python <=3.12) ──────────────────────────────────────────────
    if WATSONX_AVAILABLE:
        try:
            credentials = Credentials(url=WATSONX_URL, api_key=IBM_API_KEY)
            client = APIClient(credentials)
            watsonx_model = ModelInference(
                model_id=WATSONX_MODEL,
                api_client=client,
                project_id=WATSONX_PROJECT,
                params={
                    GenParams.MAX_NEW_TOKENS: 1500,
                    GenParams.MIN_NEW_TOKENS: 50,
                    GenParams.TEMPERATURE:    0.75,
                    GenParams.TOP_P:          0.9,
                    GenParams.TOP_K:          50,
                    GenParams.REPETITION_PENALTY: 1.1,
                },
            )
            print("[OK] Watsonx.ai SDK initialized:", WATSONX_MODEL)
            return True
        except Exception as exc:
            print("[WARN] SDK init failed, trying REST API:", exc)

    # ── REST API fallback (works on any Python version) ──────────────────────
    token = _get_iam_token()
    if token:
        print("[OK] Watsonx.ai REST API ready:", WATSONX_MODEL)
        return True

    print("[WARN] Watsonx.ai unavailable — demo mode active.")
    return False


def build_system_prompt(travel_style: str = None) -> str:
    """Assemble the full system prompt from AGENT_INSTRUCTIONS."""
    style = travel_style or AGENT_INSTRUCTIONS["default_travel_style"]
    style_prompt = AGENT_INSTRUCTIONS["travel_style_prompts"].get(
        style, AGENT_INSTRUCTIONS["travel_style_prompts"]["family"]
    )
    india_prefs = AGENT_INSTRUCTIONS["indian_preferences"]
    safety     = "\n".join(f"- {r}" for r in AGENT_INSTRUCTIONS["safety_rules"])
    sections   = ", ".join(AGENT_INSTRUCTIONS["response_format"]["preferred_sections"])
    avoid      = ", ".join(AGENT_INSTRUCTIONS["avoid"])

    return f"""
{AGENT_INSTRUCTIONS['persona']}

TRAVEL STYLE: {style.upper()}
{style_prompt}

INDIAN TRAVEL PREFERENCES:
- Currency: {india_prefs['currency']}
- Train Booking: {india_prefs['train_booking']}
- Vegetarian Options: {'Always mention' if india_prefs['vegetarian_options'] else 'Optional'}
- Popular Regions: {', '.join(india_prefs['popular_regions'])}
- Emergency Numbers — Police: {india_prefs['emergency_numbers']['police']}, 
  Ambulance: {india_prefs['emergency_numbers']['ambulance']},
  Tourist Helpline: {india_prefs['emergency_numbers']['tourist_helpline']}

SAFETY RULES (always apply):
{safety}

RESPONSE FORMAT:
- Use emojis for visual clarity
- Structure response with sections: {sections}
- Include cost estimates in INR
- Provide day-by-day itinerary when asked
- Maximum itinerary: {AGENT_INSTRUCTIONS['response_format']['max_itinerary_days']} days

TONE: {AGENT_INSTRUCTIONS['tone']}
AVOID: {avoid}

Current Date: {datetime.now().strftime('%B %d, %Y')}
""".strip()


def call_watsonx(user_message: str, conversation_history: list,
                 travel_style: str = None) -> str:
    """Send message to Watsonx.ai Granite model and return response."""
    system_prompt = build_system_prompt(travel_style)

    # Build conversational prompt
    history_text = ""
    for msg in conversation_history[-6:]:   # last 3 turns
        role = "User" if msg["role"] == "user" else "Assistant"
        history_text += f"\n{role}: {msg['content']}"

    full_prompt = (
        f"<<SYS>>\n{system_prompt}\n<</SYS>>\n"
        f"{history_text}\nUser: {user_message}\nAssistant:"
    )

    # Try SDK
    if watsonx_model:
        try:
            result = watsonx_model.generate_text(prompt=full_prompt)
            return result.strip() if result else _demo_response(user_message)
        except Exception as exc:
            print("[WARN] SDK generate error, trying REST:", exc)

    # Try REST API fallback
    if IBM_API_KEY and WATSONX_PROJECT:
        result = _call_watsonx_rest(full_prompt)
        if result:
            return result

    return _demo_response(user_message)


def _demo_response(user_message: str) -> str:
    """Fallback demo response when Watsonx.ai is not configured."""
    msg = user_message.lower()
    if any(k in msg for k in ["kerala", "munnar", "kochi"]):
        return (
            "🌴 **Kerala — God's Own Country**\n\n"
            "📅 **5-Day Itinerary**\n\n"
            "**Day 1 — Kochi:** Fort Kochi, Chinese Fishing Nets, Kathakali show (₹300), "
            "Mattancherry Palace. Stay at a heritage homestay (₹1500–3000/night).\n\n"
            "**Day 2 — Munnar:** Tea plantations, Eravikulam National Park (₹125 entry), "
            "Mattupetty Dam. Stay at a hill resort (₹2000–4000/night).\n\n"
            "**Day 3 — Alleppey:** Houseboat backwater cruise (₹6000–12000/night). "
            "Enjoy Kerala sadya (traditional meal ₹200).\n\n"
            "**Day 4 — Thekkady:** Periyar Wildlife Sanctuary boat ride (₹200), "
            "spice garden tour, bamboo rafting.\n\n"
            "**Day 5 — Kovalam:** Beach, lighthouse, Ayurveda massage (₹1500).\n\n"
            "💰 **Budget Estimate:** ₹15,000–25,000/person (5 days)\n"
            "🚆 **Train:** Chennai/Bangalore → Ernakulam (many options on IRCTC)\n"
            "⚠️ **Tip:** Avoid June–August monsoon for beach visits. Best season: Sep–Mar."
        )
    elif any(k in msg for k in ["rajasthan", "jaipur", "jodhpur", "udaipur"]):
        return (
            "🏰 **Rajasthan — Land of Kings**\n\n"
            "📅 **7-Day Golden Triangle + Rajasthan**\n\n"
            "**Day 1–2 — Jaipur:** Amber Fort (₹500), Hawa Mahal, City Palace, "
            "Jantar Mantar (UNESCO). Pink City bazaars for shopping.\n\n"
            "**Day 3 — Pushkar:** Sacred Pushkar Lake, Brahma Temple, camel fair (Oct).\n\n"
            "**Day 4 — Jodhpur:** Mehrangarh Fort (₹600), blue city lanes, Umaid Bhawan Palace.\n\n"
            "**Day 5–6 — Jaisalmer:** Desert safari (₹1500/person), Sam Sand Dunes camping, "
            "Jaisalmer Fort (living fort!), Patwon Ki Haveli.\n\n"
            "**Day 7 — Udaipur:** City of Lakes, Lake Palace, Saheliyon ki Bari, "
            "sunset boat ride on Lake Pichola (₹400).\n\n"
            "💰 **Budget Estimate:** ₹20,000–35,000/person (7 days)\n"
            "⚠️ **Heat Warning:** April–June temperatures can reach 45°C. Travel Oct–Mar."
        )
    elif any(k in msg for k in ["ladakh", "leh", "spiti"]):
        return (
            "🏔️ **Ladakh — Land of High Passes**\n\n"
            "📅 **8-Day Leh-Ladakh Adventure**\n\n"
            "**Day 1–2 — Leh (Acclimatization):** Hall of Fame Museum, Shanti Stupa, "
            "local market. REST — do NOT trek on day 1!\n\n"
            "**Day 3 — Leh Monasteries:** Hemis, Thiksey, Shey Palace.\n\n"
            "**Day 4 — Nubra Valley:** Khardung La Pass (5,359m), Diskit Monastery, "
            "Bactrian camel ride at Hunder dunes.\n\n"
            "**Day 5 — Pangong Lake:** Iconic blue lake, overnight camping (₹800–1200).\n\n"
            "**Day 6 — Tso Moriri:** Remote high-altitude lake, flamingos.\n\n"
            "**Day 7–8 — Zanskar Valley:** Chadar Trek route (winter only), "
            "Phugtal Monastery.\n\n"
            "💰 **Budget:** ₹30,000–50,000/person (excluding flights)\n"
            "✈️ **Flights:** Delhi → Leh (IndiGo/Air India, ₹4000–8000)\n"
            "⚠️ **Altitude Warning:** Carry Diamox, avoid strenuous activity first 48 hrs. "
            "Roads open May–October only."
        )
    elif any(k in msg for k in ["budget", "cheap", "affordable", "low cost"]):
        return (
            "💸 **Top Budget Travel Destinations in India**\n\n"
            "1. **Hampi, Karnataka** — ₹500–800/day (guesthouses, local food, ruins)\n"
            "2. **Rishikesh, Uttarakhand** — ₹600–1000/day (ashram stay, yoga, rafting)\n"
            "3. **Pushkar, Rajasthan** — ₹400–700/day (dharamshalas, vegetarian thalis)\n"
            "4. **Mcleodganj, HP** — ₹700–1200/day (guesthouses, Tibetan cuisine)\n"
            "5. **Gokarna, Karnataka** — ₹500–900/day (beach huts, cheap seafood)\n"
            "6. **Varanasi, UP** — ₹600–1000/day (ghats, spiritual experience, lassi ₹20)\n\n"
            "🚆 **Pro Tip:** Book Sleeper Class / 3AC trains on IRCTC 60 days in advance "
            "for best prices. Use Redbus for overnight buses to save hotel costs.\n\n"
            "💰 Average India backpacker budget: **₹800–1500/day all inclusive**"
        )
    else:
        return (
            f"🌏 **Namaste! I'm Yatra AI, your personal India travel guide.**\n\n"
            f"I can help you plan trips to any destination in India! Here's what I can do:\n\n"
            f"✅ Generate personalized **day-by-day itineraries**\n"
            f"✅ Suggest **budget, luxury, adventure or family** travel plans\n"
            f"✅ Recommend **trains, flights, buses** with price estimates\n"
            f"✅ Find **hotels, homestays, resorts** for every budget\n"
            f"✅ Share **local food, culture & festival** tips\n"
            f"✅ Provide **weather alerts** and safety advisories\n\n"
            f"**Try asking:**\n"
            f"- *'Plan a 5-day Kerala trip for a family of 4'*\n"
            f"- *'Best budget destinations in India under ₹10,000'*\n"
            f"- *'Adventure trip to Ladakh in July'*\n"
            f"- *'Romantic getaway from Mumbai for 3 days'*\n\n"
            f"Where would you like to go? 🗺️"
        )


# ─── Weather API ──────────────────────────────────────────────────────────────
def get_weather(city: str) -> dict:
    """Fetch current weather and 5-day forecast from OpenWeatherMap."""
    if not WEATHER_API_KEY:
        return {"error": "Weather API not configured", "city": city}
    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/forecast"
            f"?q={city},IN&appid={WEATHER_API_KEY}&units=metric&cnt=5"
        )
        resp = requests.get(url, timeout=8)
        if resp.status_code == 200:
            data = resp.json()
            forecasts = []
            for item in data.get("list", [])[:5]:
                forecasts.append({
                    "date":        item["dt_txt"][:10],
                    "temp":        round(item["main"]["temp"]),
                    "feels_like":  round(item["main"]["feels_like"]),
                    "description": item["weather"][0]["description"].title(),
                    "humidity":    item["main"]["humidity"],
                    "icon":        item["weather"][0]["icon"],
                })
            return {
                "city":      data["city"]["name"],
                "country":   data["city"]["country"],
                "forecasts": forecasts,
            }
        return {"error": f"City not found: {city}"}
    except Exception as exc:
        return {"error": str(exc)}


# ─── Flask Routes ─────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html",
                           agent_name=AGENT_INSTRUCTIONS["name"],
                           travel_styles=list(AGENT_INSTRUCTIONS["travel_style_prompts"].keys()))


@app.route("/api/chat", methods=["POST"])
def chat():
    """Main chat endpoint."""
    data = request.get_json(silent=True) or {}
    user_message   = data.get("message", "").strip()
    travel_style   = data.get("travel_style", AGENT_INSTRUCTIONS["default_travel_style"])
    conversation   = data.get("conversation_history", [])

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    response_text = call_watsonx(user_message, conversation, travel_style)

    return jsonify({
        "response":  response_text,
        "agent":     AGENT_INSTRUCTIONS["name"],
        "style":     travel_style,
        "timestamp": datetime.now().isoformat(),
    })


@app.route("/api/weather", methods=["GET"])
def weather():
    """Get weather for a city."""
    city = request.args.get("city", "").strip()
    if not city:
        return jsonify({"error": "City required"}), 400
    return jsonify(get_weather(city))


@app.route("/api/itinerary", methods=["POST"])
def generate_itinerary():
    """Generate structured itinerary."""
    data          = request.get_json(silent=True) or {}
    destination   = data.get("destination", "")
    days          = data.get("days", 3)
    travelers     = data.get("travelers", 2)
    budget        = data.get("budget", "medium")
    travel_style  = data.get("travel_style", AGENT_INSTRUCTIONS["default_travel_style"])
    interests     = data.get("interests", [])

    if not destination:
        return jsonify({"error": "Destination required"}), 400

    interests_str = ", ".join(interests) if interests else "general sightseeing"
    prompt = (
        f"Create a detailed {days}-day travel itinerary for {destination}, India. "
        f"Party: {travelers} travelers. Budget: {budget}. "
        f"Travel Style: {travel_style}. Interests: {interests_str}. "
        f"Include day-wise plan, hotels, transport, food, cost in INR, and travel tips."
    )

    itinerary_text = call_watsonx(prompt, [], travel_style)
    return jsonify({
        "destination":  destination,
        "days":         days,
        "travelers":    travelers,
        "itinerary":    itinerary_text,
        "generated_at": datetime.now().isoformat(),
    })


@app.route("/api/budget", methods=["POST"])
def calculate_budget():
    """Calculate trip budget estimate."""
    data        = request.get_json(silent=True) or {}
    destination = data.get("destination", "")
    days        = data.get("days", 3)
    travelers   = data.get("travelers", 2)
    style       = data.get("travel_style", "budget")

    BUDGET_RANGES = {
        "budget":    {"hotel": 1200,  "food": 500,  "transport": 300,  "activities": 200},
        "family":    {"hotel": 3500,  "food": 1200, "transport": 800,  "activities": 600},
        "luxury":    {"hotel": 12000, "food": 3000, "transport": 2000, "activities": 1500},
        "adventure": {"hotel": 2000,  "food": 800,  "transport": 1200, "activities": 1800},
        "cultural":  {"hotel": 2500,  "food": 900,  "transport": 600,  "activities": 800},
        "wellness":  {"hotel": 5000,  "food": 1500, "transport": 700,  "activities": 1200},
    }

    per_day    = BUDGET_RANGES.get(style, BUDGET_RANGES["budget"])
    per_person = sum(per_day.values())
    total      = per_person * travelers * days

    return jsonify({
        "destination":  destination,
        "days":         days,
        "travelers":    travelers,
        "travel_style": style,
        "per_day_per_person": per_person,
        "total_estimate":     total,
        "breakdown": {
            "accommodation": per_day["hotel"] * travelers * days,
            "food":          per_day["food"] * travelers * days,
            "transport":     per_day["transport"] * travelers * days,
            "activities":    per_day["activities"] * travelers * days,
        },
        "currency": "INR",
    })


@app.route("/api/destinations", methods=["GET"])
def popular_destinations():
    """Return popular Indian destinations by category."""
    destinations = {
        "trending": [
            {"name": "Spiti Valley, HP",    "tag": "Adventure",  "season": "May–Oct"},
            {"name": "Coorg, Karnataka",    "tag": "Nature",     "season": "Oct–Mar"},
            {"name": "Ziro, Arunachal",     "tag": "Cultural",   "season": "Sep–Nov"},
            {"name": "Rann of Kutch",       "tag": "Festival",   "season": "Nov–Feb"},
            {"name": "Andaman Islands",     "tag": "Beach",      "season": "Oct–May"},
            {"name": "Chopta, Uttarakhand", "tag": "Trekking",   "season": "May–Jun"},
        ],
        "family": [
            {"name": "Manali, HP",         "tag": "Hill Station", "season": "May–Jun"},
            {"name": "Ooty, Tamil Nadu",   "tag": "Hills",        "season": "Oct–Mar"},
            {"name": "Mysore, Karnataka",  "tag": "Heritage",     "season": "Oct–Mar"},
            {"name": "Nainital, UK",       "tag": "Lakes",        "season": "Mar–Jun"},
            {"name": "Goa",               "tag": "Beach",        "season": "Nov–Feb"},
            {"name": "Agra + Jaipur",      "tag": "Heritage",     "season": "Oct–Mar"},
        ],
        "budget": [
            {"name": "Hampi, Karnataka",   "tag": "Ruins",     "budget": "₹700/day"},
            {"name": "Rishikesh, UK",      "tag": "Spiritual", "budget": "₹800/day"},
            {"name": "Pushkar, Rajasthan", "tag": "Cultural",  "budget": "₹600/day"},
            {"name": "Mcleodganj, HP",     "tag": "Tibetan",   "budget": "₹900/day"},
            {"name": "Varanasi, UP",       "tag": "Spiritual", "budget": "₹700/day"},
            {"name": "Pondicherry",        "tag": "Colonial",  "budget": "₹1000/day"},
        ],
    }
    return jsonify(destinations)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status":         "healthy",
        "agent":          AGENT_INSTRUCTIONS["name"],
        "model":          WATSONX_MODEL,
        "watsonx_active": watsonx_model is not None,
        "timestamp":      datetime.now().isoformat(),
    })


# ─── Init & Run ───────────────────────────────────────────────────────────────
init_watsonx()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    print(f"\n🌏 Yatra AI Travel Planner starting on http://localhost:{port}")
    print(f"   Agent: {AGENT_INSTRUCTIONS['name']}")
    print(f"   Default Style: {AGENT_INSTRUCTIONS['default_travel_style']}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
