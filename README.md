NigelFarmLink

AI-Powered Market, Weather & Crop Health Assistant for Uganda's Smallholder Farmers

---

Nigel Farm Link by Elijah Senabulya 

## Executive Summary
NigelFarmLink is a desktop application designed to provide smallholder farmers in Uganda with a single, offline-first hub for regional market prices, weather forecasts, crop/animal health diagnosis, and farming tips. Built to operate without consistent internet, it leverages AI (Google Gemini) only when connectivity is available, ensuring essential services remain accessible under all conditions.

## Key Features

### 📊 Dashboard
- One-glance regional snapshot.
- One-click "Generate PDF Report" (combining weather, prices, trends, and monitoring logs).

### 💰 Prices
- Regional market prices with Luganda translation.
- 7-day trend visualisation using `matplotlib`.

### 🌦️ Weather
- Offline fallback to last saved forecast.
- Live updates via Open-Meteo API when connected.
- Rule-based farming tips (no AI needed).

### 🌿 Crop & Animal Health
- **Ask Nigel:** Local database search for crop/animal issues.
- **AI Diagnosis:** Vision-based diagnosis via Gemini API (grounded in local data).
- **Monitoring Log:** Track observations per region.

### 👥 Farmer Talk
- Regional community message board (File-based implementation).

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Language** | Python 3 | Core application logic |
| **GUI** | `tkinter` | Offline-first desktop interface |
| **Data Handling** | `pandas` | CSV data processing |
| **Charts** | `matplotlib` | Price trend visualization |
| **Reporting** | `reportlab` | PDF farm report generation |
| **Vision/AI** | Gemini API | Photo diagnosis & research |
| **Weather** | Open-Meteo API | Live forecast data |

---

## AI Integration: Graceful Degradation
NigelFarmLink utilises the **Gemini 2.5 Flash** model. We follow a "graceful degradation" philosophy:
1. **No Internet?** No problem. The app relies on its local CSV database.
2. **No API Key?** Core features remain functional.
3. **Connected & Configured?** Unlocks advanced Vision Diagnosis and real-time AI-powered research.

---

## Getting Started

### Prerequisites
- Python 3.x
- [VSCodium](https://vscodium.com/) or VS Code

### Installation
1. Clone the repository.
2. Install the required Python packages:
   ```
   pip install pandas matplotlib reportlab requests Pillow google-genai
   ```
   Tkinter is supplied with most standard Python installations.
3. Optional: copy `config.example.json` to `config.json` and adjust the local, non-secret settings. `config.json` is ignored by Git and is not required when the defaults are sufficient.

### Gemini API key (optional)
AI research and photo diagnosis require an internet connection and a Gemini API key. Obtain your own key through Google AI Studio, and never commit it, paste it into an issue, or add it to `config.json`. Any key previously stored in a public repository must be treated as exposed and revoked by its owner; removing it from the latest revision or history does not revoke it.

On Windows, add a **user environment variable** named `GEMINI_API_KEY` with your key as its value in Windows Environment Variables. Close and reopen VS Code or VSCodium so the app receives the updated variable. The app reads the variable on startup and deliberately ignores keys in old JSON files. If it is absent, the AI features are disabled and the offline features remain available. Environment variables reduce accidental commits but are not encrypted secret storage and may be accessible to other processes on your computer.

Photos submitted for AI analysis are sent to Google. Only submit images you have permission to share, and avoid sensitive personal information. Gemini access and usage may be subject to quotas or charges under your account's terms.

Do not add local config files, `.env` files, or credentials to Git. The ignore rules do not erase secrets already committed in Git history, forks, or copies; rotate or revoke exposed credentials separately and review history before distributing the project.

