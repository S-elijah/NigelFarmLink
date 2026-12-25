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

### What you need
- Windows 10 or 11 with Python 3 installed. During installation, select **Add Python to PATH** if offered.
- Internet access to install packages. A Gemini API key is optional and only needed for the online AI features.
- Git, or download the repository as a ZIP from **Code > Download ZIP** on GitHub and extract it. VSCodium or VS Code is optional.

### Install and run on Windows
1. Download and extract the repository, or clone it with Git.
2. Open the `NigelFarmLink` folder in VSCodium or VS Code. Open a terminal in that folder. Alternatively, open Windows Terminal in the extracted folder.
3. Install the required packages:
   ```powershell
   py -m pip install pandas matplotlib reportlab requests Pillow google-genai
   ```
4. Start the app from the same folder:
   ```powershell
   py main.py
   ```
   If `py` is not recognised, check your Python installation or try `python` in its place. Tkinter is included with most standard Windows Python installations; run `py -m tkinter` to check that it opens a test window.
5. Optional: copy `config.example.json` to `config.json` for local, non-secret settings. The app can use its defaults without this file. Never put an API key in either file.

### Set up your Gemini API key (optional)
The app works without a Gemini key, but online AI research and photo analysis require your own key and an internet connection.

1. Sign in to [Google AI Studio](https://aistudio.google.com/api-keys), create or select your own key, and copy it privately. Usage may be subject to quotas or charges under your account's terms.
2. In Windows Search, open **Edit environment variables for your account**.
3. Under **User variables**, click **New**. If `GEMINI_API_KEY` already exists, select it and click **Edit** instead.
4. Set the variable name to `GEMINI_API_KEY` and paste your key into the variable value. Click **OK** to save and close the dialogs.
5. Close and reopen VSCodium, VS Code, or any terminal that will launch the app. Then restart NigelFarmLink: it reads the variable at startup.
6. To check the connection, go to the Farm Health area, enter a non-sensitive question and choose **Ask AI Online**. Approve the prompt only if you want to send the question to Google. A response shows that the online request worked; the output is informational and is not a diagnosis.

If the app still reports that a key is needed, check the variable name for typos and restart the editor or terminal before starting the app again. If the online request fails, check your internet connection, key status, available quota and API access. Do not share the key when asking for help.

### Privacy and security
- Never commit a key, paste it into an issue or chat, or add it to `config.json`. The app ignores keys in old JSON files. If there is no environment variable, AI features are disabled and offline features remain available.
- Environment variables help prevent accidental commits, but they are not encrypted secret storage and may be accessible to other processes on your computer. Each user should provide their own key; keys embedded in distributed desktop apps cannot be kept secret.
- Questions sent through **Ask AI Online** and photos submitted for AI analysis are sent to Google. Only share images you have permission to use, and avoid sensitive personal information. AI output is not a substitute for advice from a qualified agricultural or veterinary professional.
- Do not add local config files, `.env` files, or credentials to Git. Ignore rules do not erase secrets already committed in Git history, forks, or copies. Any key previously stored in a public repository must be treated as exposed and revoked by its owner; removing it from the latest revision or history does not revoke it.
