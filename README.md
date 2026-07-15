# 🧳 Yatra AI — Travel Planner Agent

**AI-powered Travel Planner Agent** built with Python Flask and **IBM Watsonx.ai (Granite models)**. Yatra AI generates personalized itineraries, real-time weather-based alerts, and smart travel recommendations — powered by IBM Cloud Lite services.

---

## ✨ Features

- 🗺️ **Personalized Itinerary Planning** — Day-by-day trip plans based on budget, travel style, and preferences
- 💬 **Conversational Chat UI** — Talk to the agent to plan, adjust, and refine your trip
- 🌦️ **Weather-Aware Alerts** — Real-time weather integration to flag disruptions and suggest re-plans
- 💰 **Budget Tracker** — Visual breakdown of trip costs across categories
- 👨‍👩‍👧‍👦 **Multi-Traveler / Family Profiles** — Plan trips for individuals, families, or groups
- 🌙 **Modern Responsive UI** — Bootstrap-based design with dark mode and mobile support
- 🔐 **Secure Configuration** — IBM Cloud API keys managed via `.env` (never committed to source)

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| AI/LLM | IBM Watsonx.ai — Granite Models |
| Frontend | HTML, CSS, Bootstrap, JavaScript |
| Data | Real-time Weather & Maps APIs |
| Cloud | IBM Cloud Lite Services |

---

## 🤖 Multi-Agent Architecture

- **Destination Knowledge Agent** — Fetches destination, weather, and local guide data
- **Itinerary Recommendation Agent** — Builds personalized trip plans
- **Travel Advisory Agent** — Real-time alerts and schedule optimization
- **Booking & Feedback Agent** — Tracks bookings and itinerary changes

---

## 📂 Project Structure

```
travel-planner-agent/
├── app.py                  # Flask application entry point
├── agent_instructions.py   # Customizable agent behavior/tone/rules
├── static/                 # CSS, JS, images
├── templates/               # HTML templates
├── requirements.txt         # Python dependencies
├── .env.example              # Sample environment variable file
└── README.md
```

---

## ⚙️ Setup & Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Vaishnavi-p44/Travel-Planner-Agent.git
   cd Travel-Planner-Agent
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   Copy `.env.example` to `.env` and fill in your credentials:
   ```
   IBM_CLOUD_API_KEY=your_api_key_here
   WATSONX_PROJECT_ID=your_project_id_here
   WEATHER_API_KEY=your_weather_api_key_here
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. Visit `http://localhost:5000` in your browser.

---

## 🔐 Security Note

The `.env` file is excluded via `.gitignore` and should **never** be committed. If an API key is ever exposed, rotate it immediately from the IBM Cloud console.

---

## 📌 Problem Statement

Planning a trip involves juggling destinations, budgets, transport, accommodation, weather, and local attractions across scattered, unreliable sources. Yatra AI solves this by providing a single, intelligent assistant that delivers personalized, real-time travel planning for individuals, families, and groups.

---

## 🏷️ Domain

Tourism & Travel (AI / Cloud Computing)

---

## 📄 License

This project was built for an IBM Cloud Lite / Watsonx.ai hackathon submission.
