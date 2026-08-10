"""
charts.py - Builds a small matplotlib Figure showing a crop's recent price
trend for one region, from Price_History.csv. Uses matplotlib's Figure
class directly (not pyplot), so it works whether it's being embedded in a
tkinter window (via FigureCanvasTkAgg) or saved straight to a PNG for the
PDF report - no display/backend needed either way.
"""

# pyrefly: ignore [missing-import]
from matplotlib.figure import Figure
import pandas as pd

NAVY = "#0B3D91"


def build_price_trend_figure(history_df, region, crop):
    """Return a matplotlib Figure of Price_Ugx_Per_Kg over time for one region+crop, or None."""
    if history_df is None or history_df.empty:
        return None

    # Ensure required columns exist to avoid unexpected KeyErrors
    required_cols = {"Region", "Crop", "Date", "Price_Ugx_Per_Kg"}
    if not required_cols.issubset(history_df.columns):
        return None

    # Filter and sort subset
    subset = history_df[
        (history_df["Region"] == region) & (history_df["Crop"] == crop)
    ].sort_values("Date")
    
    if subset.empty:
        return None

    try:
        fig = Figure(figsize=(6, 3.6), dpi=100)
        ax = fig.add_subplot(111)

        # Plot data line
        ax.plot(
            subset["Date"], 
            subset["Price_Ugx_Per_Kg"], 
            marker="o", 
            color=NAVY, 
            linewidth=2, 
            markersize=5
        )

        # Labels & Styling
        ax.set_title(f"{crop} Price Trend - {region}", fontsize=11, color=NAVY, fontweight="bold")
        ax.set_ylabel("Price (UGX / kg)", fontsize=9, color="#333333")
        ax.set_xlabel("Date", fontsize=9, color="#333333")
        
        # Format ticks and layout
        ax.tick_params(axis="x", rotation=30, labelsize=8)
        ax.tick_params(axis="y", labelsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)

        # Tight layout with extra padding to prevent label clipping
        fig.tight_layout(pad=1.2)
        return fig
        
    except Exception as e:
        print(f"Error generating price trend figure: {e}")
        return None


def save_figure_png(fig, path):
    """Save a matplotlib Figure to a PNG file securely. Returns True on success."""
    if fig is None or not path:
        return False
        
    try:
        fig.savefig(path, format="png", bbox_inches="tight", dpi=150)
        return True
    except Exception as e:
        print(f"Failed to save figure to {path}: {e}")
        return False