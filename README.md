# NigelFarmLink

**An offline-first farming information hub for Uganda’s smallholder farmers.**

Built by **Elijah Senabulya**, NigelFarmLink is a Python desktop prototype that brings locally stored market, weather and farm-health reference data together with optional online tools. Its core lookups can run from CSV files; internet-dependent features are separate and should be used only when deliberately enabled.

> **Use with care:** Market and saved forecast values may be stale or sample data. Local health search is word matching, not a diagnosis. AI answers and photo analysis are unverified and are not a substitute for a qualified agricultural extension officer or veterinarian. The photo-analysis flow needs further safety review.

## Contents

- [Project goals](#project-goals)
- [Architecture and features](#architecture-and-features)
- [How it works](#how-it-works)
- [Setup and testing](#setup-and-testing)
- [Screenshot suggestions](#screenshot-suggestions)
- [Security and privacy precautions](#security-and-privacy-precautions)
- [Limitations](#limitations)
- [Context and value](#context-and-value)
- [Possible improvements](#possible-improvements)
- [Author](#author)

## Project goals

1. Keep useful farm information available from local files when connectivity is unavailable.
2. Let a user browse crop prices and weather notes by Uganda region.
3. Make local crop and livestock reference tables searchable without presenting a text match as a diagnosis.
4. Offer optional online research and photo analysis with an explicit confirmation before sending a question to Google.
5. Practise building a desktop interface, handling CSV data, generating charts and reports, and documenting data and safety limits.

## Architecture and features

This is a single-user desktop application, not a hosted service or a shared cloud database.

| Part | Implementation | Role |
|---|---|---|
| Interface and application flow | Python 3, `tkinter` / `ttk` (`main.py`) | Tabs for dashboard, prices, weather, farm health, animal references, Farmer Talk and monitoring. |
| Local records | CSV files in the project folder; `pandas` | Reads reference and demo data, and writes selected updates locally. |
| Charts and reports | `matplotlib` (`charts.py`), `reportlab` (`pdf_report.py`) | Price-history chart and generated regional farm report. |
| Optional online services | Open-Meteo, configurable price JSON endpoint, Google Gemini (`ai_client.py`) | Live weather, optional price refresh and user-requested AI research / image analysis. |
| Translation labels | `translations.json` | Interface text; language options include draft translations. |

### Features in the source

- Regional crop prices in UGX/kg, Luganda crop-name labels and historical trend charts when history exists.
- Regional weather display, a small set of rule-based tips and saved-data fallback when a live request is unavailable.
- Offline search across crop and livestock reference CSVs, plus a monitoring log.
- Optional Gemini online question and photo-analysis flows, enabled with a user-supplied key.
- Regional dashboard, PDF report generation and a local Farmer Talk message board.

`Farmer Talk` posts are stored in local `Community.csv`; this is not an online community feed. The price-history file includes seeded demonstration history, so its chart should not be represented as verified market history.

## How it works

1. On startup, the app loads CSV files beside `main.py` and reads `GEMINI_API_KEY` from the process environment.
2. Local tabs filter or search the loaded data. Some actions save refreshed or newly entered rows back into those same CSV files.
3. Weather is fetched from Open-Meteo only when `enable_online_weather` is enabled in local configuration; if the request fails, the app uses a saved regional row when available.
4. The optional price refresh expects a URL that returns JSON rows compatible with the app’s price columns. The example configuration points to `https://humdata.org`, which may be a website rather than a compatible JSON endpoint; verify or replace it before enabling price refresh. Leave the URL blank for local prices.
5. Online questions display a confirmation before the selected subject and question are sent to Google. Photo analysis sends the selected image to Google when requested. Do not include private information.
6. A PDF report is generated on the user’s computer from the available local records.

## Setup and testing

### Requirements

- Python 3 on Windows 10/11 (other desktop platforms may work but are not documented here).
- Tkinter, normally included with the Windows Python installer.
- Internet only to install packages or use optional online features.

### Install and launch (PowerShell)

```powershell
# From the NigelFarmLink project folder
py -m pip install pandas matplotlib reportlab requests Pillow google-genai
py main.py
```

If `py` is not recognised, check Python installation or try `python` in its place. To confirm Tkinter is available, run `py -m tkinter`. Keep the CSV files beside `main.py`; the application expects them at those relative project paths.

Optional local settings: copy `config.example.json` to `config.json` and edit non-secret settings. The app has defaults if the file is absent. Set `prices_url` only to a trusted JSON endpoint with a response shape the app can read. `enable_online_weather` controls live weather; it is not needed for saved weather rows.

### Optional Gemini setup

1. Create or select your own key through [Google AI Studio](https://aistudio.google.com/api-keys).
2. Set a Windows **user environment variable** named `GEMINI_API_KEY` to that key; do not put it in a JSON file or source code.
3. Close and reopen the terminal or editor that launches the app, then restart it.
4. Use a non-sensitive test question. The app asks before sending the subject and question to Google.

Google API usage may be subject to quotas or charges under the account’s terms. An environment variable helps avoid committing the key but is not encrypted secret storage.

### Tests and manual checks

A focused offline test module is included at `tests/test_farm_health.py`. Run it from the project folder with:

```powershell
py -m unittest discover -s tests -v
```

The tests cover the local crop/livestock reference matcher, not the full GUI, AI requests, live weather, price endpoint, PDF output or all data files. For manual checks, launch the app with the key unset, check a known local reference and a no-match query, and verify that offline tabs still work. Test online calls only with non-sensitive inputs and your own configured account.

## Screenshot suggestions

No screenshots are embedded here. If you add any, take them from a real run of the current project and place them in an `images/` folder; redact private paths, personal information and credentials first.

| Suggested file | Capture |
|---|---|
| `images/dashboard.png` | Regional dashboard with displayed data date visible. |
| `images/prices.png` | Region/crop price lookup, clearly labelled as saved or live data. |
| `images/price-trend.png` | Trend chart with the demo-history caveat visible. |
| `images/farm-health-local.png` | Local-reference result and its “not a diagnosis” notice. |
| `images/weather.png` | Saved or live weather result with its source/status. |
| `images/farmer-talk.png` | Local message board using non-personal example content only. |

Only add a Markdown image link after the corresponding file has actually been committed.

## Security and privacy precautions

- Never commit or share API keys. If a key was ever committed to a public repository, treat it as exposed and revoke/rotate it; deleting the visible copy does not invalidate it or erase forks and history.
- `GEMINI_API_KEY` is read from the environment. Do not place it in `config.json`, `.env`, screenshots, issues or chat. Environment variables are not a secure vault.
- Questions submitted to online research and photos submitted for analysis are sent to Google. Obtain permission for any image and avoid faces, identifying details, sensitive records or confidential farm information.
- Do not treat AI output or keyword matches as veterinary or agronomic instructions. Seek qualified local advice, especially for severe or rapidly spreading animal/crop issues. Do not administer medicines, pesticides or dosages based only on generated output.
- Local CSVs can contain farmer messages, observations or other sensitive information. Limit access to the machine and back up files appropriately; do not publish real people’s records.
- Review `prices_url` before enabling it; use a trusted source and do not send confidential data to an untrusted endpoint.

## Limitations

- The program is a local prototype; it has no multi-user account system, synchronisation, server database or automatic backup.
- CSV reference and forecast records may be incomplete, stale or demonstration data. A local match is based on overlapping words; no region-specific validation or clinical/agronomic diagnosis is performed.
- The price refresh requires a compatible JSON response; the example URL may not provide one. No market source or live-price accuracy is guaranteed.
- Weather coverage uses fixed regional coordinates and a one-day request. Rule-based tips are general prompts, not locally validated agricultural forecasts.
- Gemini responses can be wrong or incomplete. Photo analysis is not independently validated and should not be relied on for treatment decisions.
- Data files are read and written beside the program; this can be unsuitable for concurrent users, and edits may overwrite prior local state.
- The current test suite is narrow; GUI behaviour and external integrations need more validation.

## Context and value

NigelFarmLink is a learning prototype that demonstrates how locally stored information and optional online tools might be combined for a smallholder-facing desktop workflow. Its offline approach can be explored where connectivity is intermittent, but the project has not established that its prices, forecasts or advice are authoritative or that the app is ready for operational farm decisions.

## Possible improvements

- Identify and document licensed, trustworthy sources for prices and forecasts; validate timestamps, units and incoming JSON before replacing local files.
- Add reliable CSV backups, safer writes, file validation and a clearer data freshness/source display.
- Independently review and redesign the photo-analysis flow before any real-world use; strengthen non-diagnostic warnings and professional referral guidance.
- Expand automated tests to cover CSV loading, error paths, configuration, report generation and safe handling of online-service failures.
- Add a documented, tested release process and real screenshots made from a non-sensitive run.

## Author

**Elijah Senabulya**
