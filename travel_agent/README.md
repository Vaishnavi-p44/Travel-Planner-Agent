# 🌏 Yatra AI — IBM Watsonx.ai Travel Planner

> **AI-powered Indian travel planner** built with Python Flask, IBM Watsonx.ai (Granite models), Bootstrap 5, and a modern dark-mode responsive UI.

---

## 📁 Project Structure

```
travel_agent/
├── app.py                  ← Flask backend + AGENT_INSTRUCTIONS
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .env                    ← Your actual secrets (never commit!)
├── templates/
│   └── index.html          ← Single-page frontend
└── static/
    ├── css/style.css       ← Dark mode + animations
    └── js/app.js           ← Chat, Itinerary, Budget, Profiles
```

---

## ⚡ Quick Start (Local)

### 1. Clone / navigate to project
```bash
cd travel_agent
```

### 2. Create virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
# Copy template
cp .env.example .env
```

Edit `.env` and fill in your keys:

| Variable | Where to get it |
|---|---|
| `IBM_API_KEY` | [cloud.ibm.com](https://cloud.ibm.com) → Manage → Access → API Keys |
| `WATSONX_PROJECT_ID` | [watsonx.ai](https://dataplatform.cloud.ibm.com) → Projects → Your Project → ID |
| `WATSONX_URL` | `https://us-south.ml.cloud.ibm.com` (or your region) |
| `WATSONX_MODEL_ID` | `ibm/granite-13b-chat-v2` (or `ibm/granite-3-8b-instruct`) |
| `WEATHER_API_KEY` | [openweathermap.org](https://openweathermap.org/api) → Free API key |
| `FLASK_SECRET_KEY` | Any long random string |

### 5. Run the app
```bash
python app.py
```

Open: **http://localhost:5000**

> **Note:** The app runs in **demo mode** without IBM credentials — it provides pre-written responses for popular Indian destinations. All features (UI, budget, weather, profiles) work in demo mode.

---

## 🤖 Customizing the Agent (AGENT_INSTRUCTIONS)

Open [`app.py`](app.py) and find the `AGENT_INSTRUCTIONS` dictionary (around line 30). You can customize:

### Change default travel style
```python
"default_travel_style": "adventure",  # budget | luxury | adventure | family | cultural | wellness
```

### Edit persona/tone
```python
"persona": "You are a minimalist budget-travel expert...",
"tone": "direct, no-nonsense, budget-focused",
```

### Add safety rules
```python
"safety_rules": [
    "Always mention nearest hospital for remote treks",
    # Add your own rules here
],
```

### Add Indian preferences
```python
"indian_preferences": {
    "currency": "INR",
    "vegetarian_options": True,
    # Customize regional preferences
}
```

---

## 🎨 Features

| Feature | Description |
|---|---|
| 💬 **AI Chat** | Real-time conversation with Granite LLM |
| 🗺️ **Itinerary Builder** | Day-by-day AI-generated trip plans |
| 💰 **Budget Tracker** | Estimate + log actual travel expenses |
| 🌤️ **Weather Alerts** | 5-day forecasts via OpenWeatherMap |
| 👨‍👩‍👧‍👦 **Traveler Profiles** | Multi-traveler / family group management |
| 🧭 **Explore** | Curated Indian destinations by category |
| 🌙 **Dark Mode** | Full dark/light theme toggle |
| 📱 **Mobile Responsive** | Works on all screen sizes |

---

## 🚀 Deployment on IBM Cloud (Lite/Free Tier)

### Option A — IBM Code Engine (Recommended for Lite)

#### 1. Install IBM Cloud CLI
```bash
# Windows (PowerShell as Admin)
winget install IBM.IBMCloudCLI

# Mac
curl -fsSL https://clis.cloud.ibm.com/install/osx | sh
```

#### 2. Login and set region
```bash
ibmcloud login --apikey YOUR_IBM_API_KEY -r us-south
ibmcloud ce project create --name travel-planner-project
ibmcloud ce project select --name travel-planner-project
```

#### 3. Create Dockerfile
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "app:app"]
```

#### 4. Deploy as Code Engine application
```bash
ibmcloud ce app create \
  --name yatra-ai \
  --image your-registry/yatra-ai:latest \
  --env IBM_API_KEY=your_key \
  --env WATSONX_PROJECT_ID=your_project \
  --env FLASK_SECRET_KEY=your_secret \
  --min-scale 0 \
  --max-scale 2 \
  --port 8080
```

---

### Option B — IBM Cloud Foundry (Free 256MB)

#### 1. Create `manifest.yml` in project root
```yaml
applications:
  - name: yatra-ai-travel
    memory: 256M
    instances: 1
    buildpack: python_buildpack
    command: gunicorn --bind 0.0.0.0:$PORT app:app
    env:
      IBM_API_KEY: your_key_here
      WATSONX_PROJECT_ID: your_project_id
      WATSONX_URL: https://us-south.ml.cloud.ibm.com
      FLASK_SECRET_KEY: your_secret
```

#### 2. Deploy
```bash
ibmcloud cf push
```

---

### Option C — Local with ngrok (Quick sharing)
```bash
python app.py &
ngrok http 5000
```

---

## 🔑 IBM Cloud Free Tier Notes

- **Watsonx.ai Lite**: 50,000 tokens/month free (enough for ~100 detailed itineraries)
- **Code Engine Lite**: 100K vCPU-seconds + 200K GB-seconds/month free
- **OpenWeatherMap Free**: 1M API calls/month

---

## 🛠️ API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET`  | `/` | Main web app |
| `POST` | `/api/chat` | AI chat with Granite |
| `POST` | `/api/itinerary` | Generate itinerary |
| `POST` | `/api/budget` | Calculate budget estimate |
| `GET`  | `/api/weather?city=` | Weather forecast |
| `GET`  | `/api/destinations` | Popular destinations |
| `GET`  | `/api/health` | Service health check |

### Chat API Example
```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Plan a 5-day Goa trip", "travel_style": "budget"}'
```

---

## 📦 Tech Stack

| Layer | Technology |
|---|---|
| AI / LLM | IBM Watsonx.ai — Granite 13B Chat |
| Backend | Python 3.11 · Flask 3.0 · Flask-CORS |
| Frontend | Bootstrap 5.3 · Vanilla JS · Custom CSS |
| Weather | OpenWeatherMap API |
| Deployment | IBM Code Engine / Cloud Foundry |

---

## 📄 License
MIT — Free to use and modify.

---

*Made with ❤️ for India travel lovers · Powered by IBM Granite AI*
