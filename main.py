"""
NigelFarmLink - Desktop assistant for Ugandan smallholder farmers.
(First AI Project 
Dat: August, 2026).

Tabs:
Dashboard    - quick regional snapshot + one-click PDF farm report
Prices       - regional crop market prices, with a price trend chart
Weather      - regional forecast; tries a live update, falls back offline
Crop Health  - Ask Nigel (local + online AI research), Photo Diagnosis,(Gemini vision), and a Monitoring Log
Animals & Poultry - common livestock/poultry issues, same search style
Farmer Talk  - a regional community message board

Core price/weather/disease lookups work 100% offline from the CSV files in
this folder. Two features are online-only and need a free Gemini API key
(see README.md): AI photo diagnosis and "Ask AI Online" research. Both fail
gracefully with a clear message if there's no key or no internet - nothing
in the app ever crashes for lack of a connection.

Run this file directly in VSCodium with the Run button - no terminal needed.
"""

import os
import json
import re
import urllib.request
from datetime import date, datetime

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
# pyrefly: ignore [missing-import]
from PIL import Image, ImageTk
# pyrefly: ignore [missing-import]
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Essential custom project module imports restored here:
import ai_client
import charts
import pdf_report

# For the design  Colours / fonts 
NAVY = "#0B3D91"
LIGHT_BLUE = "#EAF2FB"
WHITE = "#FFFFFF"
GREY = "#5A6B7B"
FONT_TITLE = ("Segoe UI", 16, "bold")
FONT_LABEL = ("Segoe UI", 11)
FONT_SMALL = ("Segoe UI", 9)
FONT_TEXT = ("Consolas", 10)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REGIONS = ["Central", "Eastern", "Northern", "Western"]
LANGUAGES = {"English": "en", "Luganda": "lg", "Runyankole (draft)": "nk",     "Ateso (draft)": "at", "Acholi (draft)": "ac"}

REGION_COORDS = {
    "Central": (0.3476, 32.5825), "Eastern": (1.0820, 34.1750),
    "Northern": (2.7809, 32.2990), "Western": (-0.6070, 30.6545),
}

WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Light drizzle", 53: "Drizzle", 55: "Dense drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain", 71: "Light snow",
    80: "Rain showers", 81: "Rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with hail",
}

LUGANDA_NAMES = {
    "Matooke": "Amatooke", "Beans": "Ebijanjaalo", "Maize": "Kasooli",
    "Coffee": "Emwanyi", "Tomatoes": "Ennyaanya", "Soya Beans": "Ensoya",
    "Milk": "Amata", "Cassava": "Muwogo", "Sweet Potatoes": "Lumonde",
    "Irish Potatoes": "Katakkwa", "Groundnuts": "Binyeebwa", "Sorghum": "Kaamu",
    "Millet": "Bulo", "Rice": "Mucheere", "Onions": "Ekyanya", "Cabbage": "Cabbage",
    "Sim Sim": "Ensimsim", "Sunflower": "Nnyaanya y'amafuta", "Cotton": "Pamba", "Tea": "Caayi",
}

AI_TIMEOUT = 30  # seconds


def load_config():
    default = {"enable_online_weather": False, "prices_url": "", "default_language": "en", "request_timeout_seconds": 4, "farmer_name": ""}
    try:
        with open(os.path.join(BASE_DIR, "config.json")) as f:
            default.update(json.load(f))
    except Exception:
        pass
    # Never use a key from JSON, including an old local copy.
    default.pop("gemini_api_key", None)
    return default


def load_translations():
    try:
        with open(os.path.join(BASE_DIR, "translations.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"en": {}}


def get_text(translations, lang, key):
    return translations.get(lang, {}).get(key) or translations.get("en", {}).get(key) or key


def load_csv(filename):
    try:
        return pd.read_csv(os.path.join(BASE_DIR, filename))
    except Exception:
        return None


def save_csv(df, filename):
    try:
        df.to_csv(os.path.join(BASE_DIR, filename), index=False)
        return True
    except Exception:
        return False


def fetch_json(url, timeout):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception:
        return None


def fetch_open_meteo(lat, lon, timeout):
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}" ,"&current=temperature_2m,weather_code&daily=precipitation_probability_max", "&timezone=Africa%2FKampala&forecast_days=1")
    data = fetch_json(url, timeout)
    if not data:
        return None
    try:
        return {"temp": data["current"]["temperature_2m"], "code": data["current"]["weather_code"],
                "precip": data["daily"]["precipitation_probability_max"][0]}
    except Exception:
        return None


def generate_tip(precip, code):
    if code in (95, 96, 99):
        return "Thunderstorms expected : Secure structures and move animals to shelter."
    if precip is not None and precip >= 60:
        return "High rain chance: Delay spraying pesticides and protect harvested crops from moisture."
    if precip is not None and precip <= 20:
        return "Low rain chance:  A good day for drying grain and harvested produce."
    return "Mixed weather expected - keep an eye on your fields and adjust watering as needed."


def search_issues(df, subject_col, subject, query):
    if df is None:
        return []
    subset = df if not subject else df[df[subject_col] == subject]
    if subset.empty:
        return []
    query = (query or "").lower().strip()
    if not query:
        return list(subset.itertuples()) if subject else []
    words = query.split()
    scored = []
    for row in subset.itertuples():
        subj_val = str(getattr(row, subject_col))
        haystack = f"{subj_val} {row.Issue} {row.Symptom}".lower()
        score = sum(1 for w in words if w in haystack)
        if subj_val.lower() in query:
            score += 2
        if score > 0:
            scored.append((score, row))
    if not scored:
        return []
    top = max(s for s, _ in scored)
    return [r for s, r in scored if s == top][:3]


# Offline text matching across crop and livestock reference tables. Not diagnosis.
_HEALTH_STOP = {"a", "an", "and", "are", "as", "at", "for", "from", "has", "have", "in", "is", "it", "its", "my", "of", "on", "or", "some", "the", "their", "these", "they", "to", "was", "were", "what", "which", "with", "i", "see", "there", "this", "crop", "crops", "animal", "animals", "bird", "birds"}
_HEALTH_WORDS = {"leaves":"leaf", "yellowing":"yellow", "yellowish":"yellow", "streaks":"streak", "spots":"spot", "holes":"hole", "dropping":"droppings", "diarrhea":"diarrhoea", "death":"deaths", "blister":"blisters", "blood":"bloody"}
_HEALTH_NEGATIONS = {"no", "not", "without", "never", "none"}
def _health_tokens(text):
    words = re.findall(r"[a-z0-9]+", str(text).lower())
    return {_HEALTH_WORDS.get(w, w) for w in words if len(w) > 1 and w not in _HEALTH_STOP}

def search_health_references(df, subject_col, subject, query):
    if df is None or not {subject_col, "Issue", "Symptom"}.issubset(df.columns):
        return {"status":"data_error", "matches":[]}
    if not subject or subject not in set(df[subject_col].dropna()):
        return {"status":"choose_subject", "matches":[]}
    text = (query or "").lower()
    if set(re.findall(r"[a-z0-9]+", text)) & _HEALTH_NEGATIONS or re.search(r"\b(?:isn|aren|doesn|don|hasn|haven|wasn|weren)['’]t\b", text):
        return {"status":"negated", "matches":[]}
    terms = _health_tokens(text) - _health_tokens(subject)
    if not terms:
        return {"status":"need_symptom", "matches":[]}
    ranked=[]
    for row in df[df[subject_col] == subject].itertuples(index=False):
        matched = terms & _health_tokens(f"{row.Issue} {row.Symptom}")
        if matched:
            ranked.append((row, sorted(matched), sorted(terms-matched)))
    ranked.sort(key=lambda item: -len(item[1]))
    return {"status":"ok" if ranked else "no_match", "matches":ranked[:3]}


def append_row(df, row_dict):
    return pd.concat([df, pd.DataFrame([row_dict])], ignore_index=True) if df is not None else pd.DataFrame([row_dict])


class NigelFarmLinkApp:
    def __init__(self, root):
        self.root = root
        self.config = load_config()
        self.translations = load_translations()
        self.translations.setdefault("en", {})["tab_farm_health"] = "Farm Health"
        self.lang = self.config.get("default_language", "en")
        self.i18n_registry = []
        self.photo_path = None
        self.last_diagnosis = ""

        self.root.title("\t  NigelFarmLink \t Market, Weather & Crop Health Assistant")
        self.root.geometry("820x680")
        self.root.configure(bg=WHITE)

        self.prices_df = load_csv("Prices.csv")
        self.weather_df = load_csv("Weather.csv")
        self.diseases_df = load_csv("Diseases.csv")
        self.livestock_df = load_csv("Livestock.csv")
        self.community_df = load_csv("Community.csv")
        self.monitoring_df = load_csv("Monitoring.csv")
        self.price_history_df = load_csv("Price_History.csv")

        self.gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

        self._build_header()
        self._build_tabs()
        self._build_footer()

    def tr(self, key):
        return get_text(self.translations, self.lang, key)

    def reg_label(self, widget, key):
        widget.config(text=self.tr(key))
        self.i18n_registry.append(("widget", widget, key))
        return widget

    def reg_tab(self, notebook, index, key):
        notebook.tab(index, text=self.tr(key))
        self.i18n_registry.append(("tab", (notebook, index), key))

    def on_language_change(self, event=None):
        self.lang = LANGUAGES.get(self.lang_var.get(), "en")
        for kind, target, key in self.i18n_registry:
            if kind == "widget":
                target.config(text=self.tr(key))
            else:
                nb, idx = target
                nb.tab(idx, text=self.tr(key))

    def _build_header(self):
        header = tk.Frame(self.root, bg=NAVY)
        header.pack(fill="x")
        tk.Label(header, text="NigelFarmLink", bg=NAVY, fg=WHITE, font=FONT_TITLE, pady=8).grid(row=0, column=0, padx=14, sticky="w")
        sub = tk.Label(header, bg=NAVY, fg=LIGHT_BLUE, font=FONT_SMALL)
        self.reg_label(sub, "header_subtitle")
        sub.grid(row=1, column=0, padx=14, sticky="w", pady=(0, 6))

        lang_frame = tk.Frame(header, bg=NAVY)
        lang_frame.grid(row=0, column=1, rowspan=2, padx=14, sticky="e")
        header.columnconfigure(1, weight=1)
        lang_label = tk.Label(lang_frame, bg=NAVY, fg=WHITE, font=FONT_SMALL)
        self.reg_label(lang_label, "label_language")
        lang_label.pack(side="left", padx=(0, 4))
        self.lang_var = tk.StringVar(value=[k for k, v in LANGUAGES.items() if v == self.lang][0])
        lang_box = ttk.Combobox(lang_frame, textvariable=self.lang_var, values=list(LANGUAGES.keys()), state="readonly", width=16)
        lang_box.pack(side="left")
        lang_box.bind("<<ComboboxSelected>>", self.on_language_change)

    def _build_footer(self):
        footer = tk.Frame(self.root, bg=WHITE)
        footer.pack(fill="x", side="bottom")
        lbl = tk.Label(footer, bg=WHITE, fg=GREY, font=FONT_SMALL, pady=4)
        self.reg_label(lbl, "footer_text")
        lbl.pack()

    def _build_tabs(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=WHITE)
        style.configure("TNotebook.Tab", font=FONT_LABEL, padding=[12, 7])
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.dashboard_tab = tk.Frame(self.notebook, bg=LIGHT_BLUE)
        self.prices_tab = tk.Frame(self.notebook, bg=LIGHT_BLUE)
        self.weather_tab = tk.Frame(self.notebook, bg=LIGHT_BLUE)
        self.crop_health_tab = tk.Frame(self.notebook, bg=LIGHT_BLUE)
        self.talk_tab = tk.Frame(self.notebook, bg=LIGHT_BLUE)

        for i, (frame, key) in enumerate([
            (self.dashboard_tab, "tab_dashboard"), (self.prices_tab, "tab_prices"),
            (self.weather_tab, "tab_weather"), (self.crop_health_tab, "tab_farm_health"),
            (self.talk_tab, "tab_talk"),
        ]):
            self.notebook.add(frame, text=key)
            self.reg_tab(self.notebook, i, key)

        self._build_dashboard_tab()
        self._build_prices_tab()
        self._build_weather_tab()
        self._build_crop_health_tab()
        self._build_talk_tab()

    def _build_dashboard_tab(self):
        frame = self.dashboard_tab
        welcome = tk.Label(frame, bg=LIGHT_BLUE, fg=NAVY, font=("Segoe UI", 12, "bold"),      wraplength=740, justify="left")
        self.reg_label(welcome, "dashboard_welcome")
        welcome.grid(row=0, column=0, columnspan=3, padx=10, pady=(10, 6), sticky="w")

        lbl = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL)
        self.reg_label(lbl, "label_region")
        lbl.grid(row=1, column=0, padx=10, pady=8, sticky="e")
        self.dash_region_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.dash_region_var, values=REGIONS, state="readonly").grid(row=1, column=1, padx=10, pady=8, sticky="w")

        refresh_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.refresh_dashboard)
        self.reg_label(refresh_btn, "btn_refresh")
        refresh_btn.grid(row=1, column=2, padx=6)

        report_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.generate_report)
        self.reg_label(report_btn, "btn_generate_report")
        report_btn.grid(row=1, column=3, padx=6)

        self.dashboard_result = tk.Text(frame, width=90, height=20, font=FONT_TEXT, wrap="word")
        self.dashboard_result.grid(row=2, column=0, columnspan=4, padx=10, pady=10)
        if not self.gemini_key:
            self.dashboard_result.insert(tk.END,
                "Note: AI photo diagnosis and online research are not active yet - add a free Gemini "
                "API key in the GEMINI_API_KEY environment variable to switch them on. See README.md. \n\n")
        self.dashboard_result.insert(tk.END, "Choose a region and click Refresh for a quick snapshot.")

    def refresh_dashboard(self):
        self.dashboard_result.delete("1.0", tk.END)
        region = self.dash_region_var.get()
        if not region:
            self.dashboard_result.insert(tk.END, "Choose a region first.")
            return

        today = date.today().isoformat()
        lines = [f"NigelFarmLink Snapshot - {region} - {today}", "=" * 50, ""]

        if self.weather_df is not None:
            wrow = self.weather_df[self.weather_df["Region"] == region]
            if not wrow.empty:
                r = wrow.iloc[0]
                lines += [f"Weather: {r['Forecast']} (rain chance {r['Rain_Chance']})",       f"Tip: {r['Tip_From_Nigel']}", ""]

        if self.prices_df is not None:
            prow = self.prices_df[self.prices_df["Region"] == region]
            up = prow[prow["Trend"] == "Up"]["Crop"].tolist()
            down = prow[prow["Trend"] == "Down"]["Crop"].tolist()
            lines.append("Price movement:")
            lines.append(f"  Up: {', '.join(up) if up else 'none today'}")
            lines.append(f"  Down: {', '.join(down) if down else 'none today'}")
            lines.append("")

        if self.monitoring_df is not None:
            count = len(self.monitoring_df[self.monitoring_df["Region"] == region])
            lines.append(f"Monitoring log entries for this region: {count}")

        if self.community_df is not None:
            count = len(self.community_df[self.community_df["Region"] == region])
            lines.append(f"Farmer Talk posts for this region: {count}")

        self.dashboard_result.insert(tk.END, "\n".join(lines))

    def generate_report(self):
        region = self.dash_region_var.get()
        if not region:
            messagebox.showinfo("Choose a region", "Choose a region on the Dashboard tab first.")
            return
        prow = self.prices_df[self.prices_df["Region"] == region] if self.prices_df is not None else None
        crop_for_chart = prow.iloc[0]["Crop"] if prow is not None and not prow.empty else None

        chart_path = None
        if crop_for_chart:
            fig = charts.build_price_trend_figure(self.price_history_df, region, crop_for_chart)
            if fig is not None:
                chart_path = os.path.join(BASE_DIR, f"_chart_{region}.png")
                charts.save_figure_png(fig, chart_path)

        out_path = os.path.join(BASE_DIR, f"NigelFarmLink_Report_{region}_{date.today().isoformat()}.pdf")
        try:
            pdf_report.generate_farm_report(out_path, region, self.prices_df, self.weather_df,  self.monitoring_df, chart_path)
            messagebox.showinfo("Report saved", f"Farm report saved to:\n{out_path}")
        except Exception as e:
            messagebox.showerror("Report failed", f"Could not generate the report:\n{e}")

    def _build_prices_tab(self):
        frame = self.prices_tab
        crops = sorted(self.prices_df["Crop"].unique()) if self.prices_df is not None else []
        lbl1 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl1, "label_region")
        lbl1.grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.price_region_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.price_region_var, values=REGIONS, state="readonly").grid(row=0, column=1, padx=10, pady=10)
        lbl2 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl2, "label_crop")
        lbl2.grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.crop_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.crop_var, values=crops, state="readonly").grid(row=1, column=1, padx=10, pady=10)

        search_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.search_prices)
        self.reg_label(search_btn, "btn_search")
        search_btn.grid(row=0, column=2, padx=6)
        trend_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.show_price_trend)
        self.reg_label(trend_btn, "btn_price_trend")
        trend_btn.grid(row=1, column=2, padx=6)

        self.prices_status = tk.Label(frame, text="", bg=LIGHT_BLUE, fg=GREY, font=FONT_SMALL)
        self.prices_status.grid(row=2, column=0, columnspan=3, sticky="w", padx=10)
        self.prices_result = tk.Text(frame, width=88, height=18, font=FONT_TEXT, wrap="word")
        self.prices_result.grid(row=3, column=0, columnspan=3, padx=10, pady=6)

    def search_prices(self):
        self.prices_result.delete("1.0", tk.END)
        if self.prices_df is None:
            self.prices_result.insert(tk.END, "No data found: Prices.csv is missing or unreadable.")
            return

        url = self.config.get("prices_url", "").strip()
        status = "Offline data (saved on disk)"
        if url:
            payload = fetch_json(url, self.config.get("request_timeout_seconds", 4))
            if payload:
                try:
                    new_df = pd.DataFrame(payload)
                    self.prices_df = new_df
                    save_csv(new_df, "Prices.csv")
                    status = "Live update applied just now"
                except Exception:
                    pass
        self.prices_status.config(text=status)

        region, crop = self.price_region_var.get(), self.crop_var.get()
        rows = self.prices_df
        if region:
            rows = rows[rows["Region"] == region]
        if crop:
            rows = rows[rows["Crop"] == crop]
        if rows.empty:
            self.prices_result.insert(tk.END, "No data found for that selection.")
            return

        for r in rows.itertuples():
            luganda = LUGANDA_NAMES.get(r.Crop, "Ennoni")
            self.prices_result.insert(tk.END,
                f"Region: {r.Region}\nCrop: {r.Crop}\nPrice: {r.Price_Ugx_Per_Kg} UGX/kg\n"
                f"Updated: {r.Date_Updated}   Trend: {r.Trend}\n"
                f"Luganda: {luganda}: {r.Price_Ugx_Per_Kg} UGX/kg\n"
                "_______________________________________\n")

    def show_price_trend(self):
        region, crop = self.price_region_var.get(), self.crop_var.get()
        if not region or not crop:
            messagebox.showinfo("Choose region and crop", "Please choose both a region and a crop to see a trend.")
            return
        fig = charts.build_price_trend_figure(self.price_history_df, region, crop)
        if fig is None:
            messagebox.showinfo("No history yet", "No price history is available yet for that selection.")
            return
        win = tk.Toplevel(self.root)
        win.title(f"{crop} price trend - {region}")
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        tk.Label(win, text="Note: earlier days are seeded sample data for this demo; today's point is live.",  fg=GREY, font=FONT_SMALL).pack(pady=4)

    def _build_weather_tab(self):
        frame = self.weather_tab
        lbl = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl, "label_region")
        lbl.grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.weather_region_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.weather_region_var, values=REGIONS, state="readonly").grid(row=0, column=1, padx=10, pady=10)
        btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.get_weather)
        self.reg_label(btn, "btn_get_weather")
        btn.grid(row=0, column=2, padx=10)
        self.weather_status = tk.Label(frame, text="", bg=LIGHT_BLUE, fg=GREY, font=FONT_SMALL)
        self.weather_status.grid(row=1, column=0, columnspan=3, sticky="w", padx=10)
        self.weather_result = tk.Text(frame, width=88, height=18, font=FONT_TEXT, wrap="word")
        self.weather_result.grid(row=2, column=0, columnspan=3, padx=10, pady=6)

    def get_weather(self):
        self.weather_result.delete("1.0", tk.END)
        region = self.weather_region_var.get()
        if not region:
            self.weather_result.insert(tk.END, "Please choose a region first.")
            return

        live = None
        if self.config.get("enable_online_weather") and region in REGION_COORDS:
            lat, lon = REGION_COORDS[region]
            live = fetch_open_meteo(lat, lon, self.config.get("request_timeout_seconds", 4))

        if live:
            forecast = WEATHER_CODES.get(live["code"], "Variable weather")
            rain_chance = f"{live['precip']}%" if live["precip"] is not None else "N/A"
            tip = generate_tip(live["precip"], live["code"])
            today = date.today().isoformat()
            self.weather_status.config(text=f"Live update ({today}, {live['temp']} deg C)")
            if self.weather_df is not None:
                self.weather_df = self.weather_df[self.weather_df["Region"] != region]
                new_row = pd.DataFrame([{"Region": region, "Forecast": forecast, "Rain_Chance": rain_chance, "Tip_From_Nigel": tip, "Date_Updated": today}])
                self.weather_df = pd.concat([self.weather_df, new_row], ignore_index=True)
                save_csv(self.weather_df, "Weather.csv")
        else:
            if self.weather_df is None:
                self.weather_result.insert(tk.END, "No data found: Weather.csv is missing or unreadable.")
                return
            row = self.weather_df[self.weather_df["Region"] == region]
            if row.empty:
                self.weather_result.insert(tk.END, "No data found for that region.")
                return
            r = row.iloc[0]
            forecast, rain_chance, tip = r["Forecast"], r["Rain_Chance"], r["Tip_From_Nigel"]
            self.weather_status.config(text=f"Offline data (saved {r['Date_Updated']}) - no internet connection detected")

        self.weather_result.insert(tk.END,
            f"Region: {region}\nForecast: {forecast}\nRain Chance: {rain_chance}\nTip from Nigel: {tip}\n")

    def _build_crop_health_tab(self):
        outer = self.crop_health_tab
        inner = ttk.Notebook(outer)
        inner.pack(fill="both", expand=True, padx=6, pady=6)
        self.ask_tab = tk.Frame(inner, bg=LIGHT_BLUE)
        self.photo_tab = tk.Frame(inner, bg=LIGHT_BLUE)
        self.monitor_tab = tk.Frame(inner, bg=LIGHT_BLUE)
        for i, (frame, key) in enumerate([(self.ask_tab, "sub_ask_nigel"), (self.photo_tab, "sub_photo_diagnosis"),  (self.monitor_tab, "sub_monitoring")]):
            inner.add(frame, text=key)
            self.reg_tab(inner, i, key)
        self._build_ask_tab()
        self._build_photo_tab()
        self._build_monitor_tab()

    def _build_ask_tab(self):
        frame = self.ask_tab
        tk.Label(frame, text="Choose category:", bg=LIGHT_BLUE, font=FONT_LABEL).grid(row=0, column=0, padx=10, pady=6, sticky="e")
        self.health_type_var = tk.StringVar(value="Crops")
        kind = ttk.Combobox(frame, textvariable=self.health_type_var, values=["Crops", "Livestock"], state="readonly", width=18)
        kind.grid(row=0, column=1, padx=10, pady=6, sticky="w")
        kind.bind("<<ComboboxSelected>>", self._change_health_type)
        tk.Label(frame, text="Crop or animal:", bg=LIGHT_BLUE, font=FONT_LABEL).grid(row=1, column=0, padx=10, pady=6, sticky="e")
        self.health_subject_var = tk.StringVar()
        self.health_subject_box = ttk.Combobox(frame, textvariable=self.health_subject_var, state="readonly", width=18)
        self.health_subject_box.grid(row=1, column=1, padx=10, pady=6, sticky="w")
        self._change_health_type()
        lbl = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl, "label_question")
        lbl.grid(row=2, column=0, padx=10, pady=6, sticky="e")
        self.question_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.question_var, width=42, font=FONT_LABEL).grid(row=2, column=1, padx=10, pady=6, sticky="w")
        btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.ask_nigel_local)
        self.reg_label(btn, "btn_search"); btn.grid(row=1, column=2, padx=6)
        tk.Button(frame, bg="#B5121B", fg=WHITE, font=FONT_LABEL, text="Ask AI Online", command=self.ask_nigel_ai).grid(row=2, column=2, padx=6)
        tk.Label(frame, text="Offline lookup only compares words in the local references. It does not diagnose. AI, photo and monitoring features are separate; photo analysis needs further safety review.", bg=LIGHT_BLUE, fg=GREY, font=FONT_SMALL, wraplength=650, justify="left").grid(row=3, column=0, columnspan=3, padx=10, sticky="w")
        self.ask_result = tk.Text(frame, width=86, height=13, font=FONT_TEXT, wrap="word")
        self.ask_result.grid(row=4, column=0, columnspan=3, padx=10, pady=6)

    def _change_health_type(self, event=None):
        kind = self.health_type_var.get()
        df, col = (self.diseases_df, "Crop") if kind == "Crops" else (self.livestock_df, "Animal")
        values = [] if df is None or col not in df.columns else sorted(str(v) for v in df[col].dropna().unique())
        # The existing diseases file contains two milk-related entries.
        if kind == "Crops":
            values = [v for v in values if v != "Milk"]
        elif self.diseases_df is not None and "Crop" in self.diseases_df.columns and "Milk" in set(self.diseases_df["Crop"].dropna()):
            values = sorted(set(values + ["Milk"]))
        self.health_subject_var.set("")
        self.health_subject_box["values"] = values

    def ask_nigel_local(self):
        self.ask_result.delete("1.0", tk.END)
        kind, subject, query = self.health_type_var.get(), self.health_subject_var.get(), self.question_var.get()
        if kind not in ("Crops", "Livestock"):
            self.ask_result.insert(tk.END, "Please choose Crops or Livestock."); return
        df, col = (self.diseases_df, "Crop") if kind == "Crops" or subject == "Milk" else (self.livestock_df, "Animal")
        result = search_health_references(df, col, subject, query)
        errors = {"data_error": "The local reference data is missing or incomplete. Contact the app maintainer.",
                  "choose_subject": "Please select a crop or animal first.",
                  "need_symptom": "Enter a symptom or condition, not just the crop or animal name.",
                  "negated": "Describe signs that ARE present. This search cannot safely interpret negation such as 'no', 'not', or 'without'.",
                  "no_match": "No local reference matched. This does not rule out illness or other problems. Consult a local agricultural extension officer or veterinarian. Report sudden animal deaths, rapid spread, mouth/foot blisters or severe breathing trouble promptly."}
        if result["status"] != "ok":
            self.ask_result.insert(tk.END, errors[result["status"]]); return
        self.ask_result.insert(tk.END, "LOCAL REFERENCES ONLY - NOT A DIAGNOSIS. Partial word matches may be unrelated. Region is not used.\nConsult an agricultural extension officer for crops or a veterinarian for animals. Report sudden deaths, rapid spread, mouth/foot blisters or severe breathing problems promptly.\n\n")
        for row, matched, missing in result["matches"]:
            self.ask_result.insert(tk.END, f"Reference: {row.Issue}\nRecorded signs: {row.Symptom}\nMatched: {', '.join(matched)}\nNot matched: {', '.join(missing) if missing else 'none'}\n____________________________\n")

    def ask_nigel_ai(self):
        kind, subject, query = self.health_type_var.get(), self.health_subject_var.get(), self.question_var.get().strip()
        if kind not in ("Crops", "Livestock") or not subject or not query:
            messagebox.showinfo("More information needed", "Select a category and subject, then enter a question."); return
        if not self.gemini_key:
            self.ask_result.delete("1.0", tk.END)
            self.ask_result.insert(tk.END, "AI Online requires a Gemini API key in GEMINI_API_KEY."); return
        if not messagebox.askyesno("Send to Google?", "Your selected subject and question will be sent to Google's Gemini service for online research. Do not include personal or confidential information. Continue?"):
            return
        self.ask_result.delete("1.0", tk.END)
        self.ask_result.insert(tk.END, "Asking online, please wait...\n")
        self.root.update_idletasks()
        prompt = (f"A smallholder in Uganda asks about {subject} ({kind}): {query}\n"
                  "Give general educational information only; do not claim a diagnosis or prescribe medicines, pesticides or dosages. "
                  "Explain uncertainty, do not recommend destroying crops or animals without local expert confirmation, and suggest an agricultural extension officer or veterinarian. Flag urgent animal signs.")
        answer, sources = ai_client.ask_gemini_research(prompt, self.gemini_key, AI_TIMEOUT)
        self.ask_result.delete("1.0", tk.END)
        if answer:
            text = "[AI ONLINE: UNVERIFIED, NOT A DIAGNOSIS]\n" + answer
            if sources:
                text += "\nSources:\n" + "\n".join(f"- {s.get('title', 'Source')}: {s.get('url', '')}" for s in sources[:3])
            self.ask_result.insert(tk.END, text)
        else:
            self.ask_result.insert(tk.END, "Could not reach the AI service. Check the connection and API key.")

    def _build_photo_tab(self):
        frame = self.photo_tab
        subjects = sorted(set((self.diseases_df["Crop"].unique().tolist() if self.diseases_df is not None else []) +   (self.livestock_df["Animal"].unique().tolist() if self.livestock_df is not None else [])))

        lbl1 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL, text="Subject (optional):")
        lbl1.grid(row=0, column=0, padx=10, pady=6, sticky="e")
        self.photo_subject_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.photo_subject_var, values=subjects, state="readonly", width=20).grid(row=0, column=1, padx=10, pady=6, sticky="w")

        lbl2 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl2, "label_region")
        lbl2.grid(row=1, column=0, padx=10, pady=6, sticky="e")
        self.photo_region_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.photo_region_var, values=REGIONS, state="readonly", width=20).grid(row=1, column=1, padx=10, pady=6, sticky="w")

        choose_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.choose_photo)
        self.reg_label(choose_btn, "btn_upload_photo")
        choose_btn.grid(row=0, column=2, padx=6)
        diagnose_btn = tk.Button(frame, bg="#B5121B", fg=WHITE, font=FONT_LABEL, command=self.diagnose_photo)
        self.reg_label(diagnose_btn, "btn_diagnose")
        diagnose_btn.grid(row=1, column=2, padx=6)

        self.photo_preview_label = tk.Label(frame, bg=WHITE, text="No photo chosen", fg=GREY,   font=FONT_SMALL, width=34, height=10, relief="groove")
        self.photo_preview_label.grid(row=2, column=0, columnspan=2, padx=10, pady=8, sticky="nw")

        self.photo_result = tk.Text(frame, width=52, height=15, font=FONT_TEXT, wrap="word")
        self.photo_result.grid(row=2, column=2, padx=10, pady=8, sticky="nw")
        if not self.gemini_key:
            self.photo_result.insert(tk.END, "AI photo diagnosis needs a Gemini API key in the GEMINI_API_KEY environment variable. See README.md.")

        save_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, text="Save to Monitoring Log",                              command=self.save_photo_to_log)
        save_btn.grid(row=3, column=0, columnspan=3, padx=10, pady=6, sticky="w")

    def choose_photo(self):
        path = filedialog.askopenfilename(title="Choose a photo",                      filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")])
        if not path:
            return
        self.photo_path = path
        try:
            img = Image.open(path)
            img.thumbnail((230, 230))
            self._photo_thumb = ImageTk.PhotoImage(img)
            self.photo_preview_label.config(image=self._photo_thumb, text="", width=230, height=230)
        except Exception:
            self.photo_preview_label.config(text="Could not preview this image.", image="")

    def _known_issues_summary(self, subject):
        parts = []
        if self.diseases_df is not None:
            sub = self.diseases_df if not subject else self.diseases_df[self.diseases_df["Crop"] == subject]
            for r in sub.head(4).itertuples():
                parts.append(f"- {r.Issue} ({r.Symptom}): {r.Nigel_Tip}")
        if self.livestock_df is not None and (not subject or self.livestock_df["Animal"].eq(subject).any()):
            sub = self.livestock_df if not subject else self.livestock_df[self.livestock_df["Animal"] == subject]
            for r in sub.head(4).itertuples():
                parts.append(f"- [Animal] {r.Issue} ({r.Symptom}): {r.Nigel_Tip}")
        return "\n".join(parts) if parts else "No local reference details found for this subject."

    def diagnose_photo(self):
        if not self.photo_path:
            messagebox.showinfo("Choose a photo", "Please choose a photo of a crop leaf or animal first.")
            return
        if not self.gemini_key:
            self.photo_result.delete("1.0", tk.END)
            self.photo_result.insert(tk.END, "AI photo diagnosis needs a Gemini API key in the GEMINI_API_KEY environment variable. See README.md.")
            return

        subject = self.photo_subject_var.get()
        known = self._known_issues_summary(subject)

        self.photo_result.delete("1.0", tk.END)
        self.photo_result.insert(tk.END, "Analysing farm photo with Gemini Vision, please wait...\n")
        self.root.update_idletasks()

        prompt = (f"A smallholder farmer in Uganda has uploaded this photo of a {subject or 'crop/animal'}.\n" f"Local knowledge base context:\n{known}\n\n"                 "Please examine the photo: identify any disease, pest, or deficiency; explain likely causes; "   "and give clear, practical, low-cost treatment steps suited for a Ugandan smallholder farmer.")
        
        answer = ai_client.analyze_image(self.photo_path, prompt, self.gemini_key, AI_TIMEOUT)
        self.last_diagnosis = answer
        self.photo_result.delete("1.0", tk.END)
        self.photo_result.insert(tk.END, answer if answer else "Could not reach the AI service for photo diagnosis.")

    def save_photo_to_log(self):
        if not self.last_diagnosis:
            messagebox.showinfo("Nothing to save", "Please run a photo diagnosis first before saving to the log.")
            return
        region = self.photo_region_var.get() or "Central"
        subject = self.photo_subject_var.get() or "General crop/animal"
        today = date.today().isoformat()
        
        new_entry = {
            "Date": today,
            "Region": region,
            "Subject": subject,
            "Diagnosis": self.last_diagnosis.replace("\n", " ")[:200]
        }
        self.monitoring_df = append_row(self.monitoring_df, new_entry)
        if save_csv(self.monitoring_df, "Monitoring.csv"):
            messagebox.showinfo("Saved", "Photo diagnosis successfully saved to Monitoring Log!")
        else:
            messagebox.showerror("Error", "Could not save to Monitoring.csv file.")

    def _build_monitor_tab(self):
        frame = self.monitor_tab
        tk.Label(frame, text="Field Monitoring Log - track past observations and diagnoses:",  bg=LIGHT_BLUE, font=FONT_LABEL).grid(row=0, column=0, columnspan=2, padx=10, pady=10, sticky="w")
        
        self.monitor_result = tk.Text(frame, width=90, height=18, font=FONT_TEXT, wrap="word")
        self.monitor_result.grid(row=1, column=0, columnspan=2, padx=10, pady=6)
        
        refresh_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.load_monitoring_log)
        self.reg_label(refresh_btn, "btn_refresh")
        refresh_btn.grid(row=2, column=0, padx=10, pady=10, sticky="w")
        self.load_monitoring_log()

    def load_monitoring_log(self):
        self.monitor_result.delete("1.0", tk.END)
        if self.monitoring_df is None or self.monitoring_df.empty:
            self.monitor_result.insert(tk.END, "No monitoring records logged yet.")
            return
        for r in self.monitoring_df.itertuples():
            self.monitor_result.insert(tk.END,
                f"Date: {getattr(r, 'Date', 'N/A')} | Region: {getattr(r, 'Region', 'N/A')} | "
                f"Subject: {getattr(r, 'Subject', 'N/A')}\n"
                f"Details: {getattr(r, 'Diagnosis', 'N/A')}\n"
                "_______________________________________\n")

    def _build_animals_tab(self):
        frame = self.animals_tab
        animals = sorted(self.livestock_df["Animal"].unique()) if self.livestock_df is not None else []
        
        lbl1 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl1, "label_region")
        lbl1.grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.animal_region_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.animal_region_var, values=REGIONS, state="readonly").grid(row=0, column=1, padx=10, pady=10)
        
        lbl2 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL, text="Animal / Poultry:")
        lbl2.grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.animal_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.animal_var, values=animals, state="readonly").grid(row=1, column=1, padx=10, pady=10)

        lbl3 = tk.Label(frame, bg=LIGHT_BLUE, font=FONT_LABEL); self.reg_label(lbl3, "label_question")
        lbl3.grid(row=2, column=0, padx=10, pady=10, sticky="e")
        self.animal_query_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.animal_query_var, width=32, font=FONT_LABEL).grid(row=2, column=1, padx=10, pady=10, sticky="w")

        search_btn = tk.Button(frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, command=self.search_animals)
        self.reg_label(search_btn, "btn_search")
        search_btn.grid(row=2, column=2, padx=6)

        self.animal_result = tk.Text(frame, width=88, height=14, font=FONT_TEXT, wrap="word")
        self.animal_result.grid(row=3, column=0, columnspan=3, padx=10, pady=6)

    def search_animals(self):
        self.animal_result.delete("1.0", tk.END)
        if self.livestock_df is None:
            self.animal_result.insert(tk.END, "No data found: Livestock.csv is missing or unreadable.")
            return
        animal = self.animal_var.get()
        query = self.animal_query_var.get()
        matches = search_issues(self.livestock_df, "Animal", animal, query)
        if not matches:
            self.animal_result.insert(tk.END, "No local livestock issues matched your query. Try another symptom or term.")
            return
        for r in matches:
            self.animal_result.insert(tk.END,
                f"Animal: {r.Animal}\nIssue: {r.Issue}\nSymptom: {r.Symptom}\n"
                f"Nigel's Treatment Tip: {r.Nigel_Tip}\n_______________________________________\n")

    def _build_talk_tab(self):
        frame = self.talk_tab
        tk.Label(frame, text="Farmer Talk - Regional Community Board:", bg=LIGHT_BLUE, font=FONT_LABEL).grid(
            row=0, column=0, columnspan=2, padx=10, pady=10, sticky="w")
        
        self.talk_result = tk.Text(frame, width=90, height=14, font=FONT_TEXT, wrap="word")
        self.talk_result.grid(row=1, column=0, columnspan=2, padx=10, pady=6)

        entry_frame = tk.Frame(frame, bg=LIGHT_BLUE)
        entry_frame.grid(row=2, column=0, columnspan=2, padx=10, pady=10, sticky="w")

        tk.Label(entry_frame, text="Region:", bg=LIGHT_BLUE, font=FONT_LABEL).grid(row=0, column=0, sticky="e", padx=4)
        self.talk_region_var = tk.StringVar(value="Central")
        ttk.Combobox(entry_frame, textvariable=self.talk_region_var, values=REGIONS, state="readonly", width=12).grid(row=0, column=1, padx=4)

        tk.Label(entry_frame, text="Message:", bg=LIGHT_BLUE, font=FONT_LABEL).grid(row=0, column=2, sticky="e", padx=4)
        self.talk_msg_var = tk.StringVar()
        tk.Entry(entry_frame, textvariable=self.talk_msg_var, width=45, font=FONT_LABEL).grid(row=0, column=3, padx=4)

        post_btn = tk.Button(entry_frame, bg=NAVY, fg=WHITE, font=FONT_LABEL, text="Post Message", command=self.post_community_msg)
        post_btn.grid(row=0, column=4, padx=6)

        self.load_community_posts()

    def load_community_posts(self):
        self.talk_result.delete("1.0", tk.END)
        if self.community_df is None or self.community_df.empty:
            self.talk_result.insert(tk.END, "No community posts found yet.")
            return
        for r in self.community_df.itertuples():
            self.talk_result.insert(tk.END,
                f"[{getattr(r, 'Date', 'Today')}] Region: {getattr(r, 'Region', 'General')} | "
                f"Farmer: {getattr(r, 'Author', 'Anonymous')}\n"
                f"Message: {getattr(r, 'Message', '')}\n"
                "_______________________________________\n")

    def post_community_msg(self):
        msg = self.talk_msg_var.get().strip()
        if not msg:
            messagebox.showinfo("Empty message", "Please enter a message before posting.")
            return
        region = self.talk_region_var.get()
        today = date.today().isoformat()
        
        config = load_config()
        author = config.get("farmer_name") or "Nigel Kintu"

        new_row = {"Date": today, "Region": region, "Author": author, "Message": msg}
        self.community_df = append_row(self.community_df, new_row)
        if save_csv(self.community_df, "Community.csv"):
            self.talk_msg_var.set("")
            self.load_community_posts()
            messagebox.showinfo("Success", "Message posted to Farmer Talk community board!")
        else:
            messagebox.showerror("Error", "Could not save post to Community.csv file.")

if __name__ == "__main__":
    root = tk.Tk()
    app = NigelFarmLinkApp(root)
    root.mainloop()
