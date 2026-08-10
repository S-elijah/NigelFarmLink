"""
pdf_report.py - Builds a one-region "Farm Report" PDF: today's weather,
today's market prices, a price trend chart (if available), and the
farmer's monitoring log entries. Uses reportlab, which is pure Python and
works headlessly (no display needed) - good for both the live demo and
for judges to open afterwards.
"""

import os
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage

NAVY = colors.HexColor("#0B3D91")


def generate_farm_report(path, region, prices_df, weather_df, monitoring_df, chart_png_path=None):
    """Build the PDF at `path`. Any missing dataframe/section is skipped gracefully."""
    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("NigelFarmLink - Farm Report", styles["Title"]),
        Paragraph(f"Region: {region} &nbsp;&nbsp;|&nbsp;&nbsp; Generated: {date.today().isoformat()}", styles["Normal"]),
        Spacer(1, 14),
    ]

    #  Weather
    story.append(Paragraph("Weather Summary", styles["Heading2"]))
    if weather_df is not None:
        wrow = weather_df[weather_df["Region"] == region]
        if not wrow.empty:
            r = wrow.iloc[0]
            story.append(Paragraph(f"Forecast: {r['Forecast']} | Rain chance: {r['Rain_Chance']}", styles["Normal"]))
            story.append(Paragraph(f"Tip from Nigel: {r['Tip_From_Nigel']}", styles["Normal"]))
        else:
            story.append(Paragraph("No weather data available for this region.", styles["Normal"]))
    story.append(Spacer(1, 14))

    # Prices table
    story.append(Paragraph("Market Prices", styles["Heading2"]))
    if prices_df is not None:
        prow = prices_df[prices_df["Region"] == region]
        if not prow.empty:
            data = [["Crop", "Price (UGX/kg)", "Trend"]] + prow[["Crop", "Price_Ugx_Per_Kg", "Trend"]].values.tolist()
            table = Table(data, colWidths=[180, 140, 100])
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]))
            story.append(table)
        else:
            story.append(Paragraph("No price data available for this region.", styles["Normal"]))
    story.append(Spacer(1, 14))

    #  Price trend chart
    if chart_png_path and os.path.exists(chart_png_path):
        story.append(Paragraph("Price Trend", styles["Heading2"]))
        story.append(RLImage(chart_png_path, width=380, height=230))
        story.append(Spacer(1, 14))

    # Monitoring log
    story.append(Paragraph("Monitoring Log", styles["Heading2"]))
    if monitoring_df is not None:
        mrow = monitoring_df[monitoring_df["Region"] == region]
        if not mrow.empty:
            cols = ["Date", "Subject", "Notes", "AI_Diagnosis"]
            data = [["Date", "Subject", "Notes", "AI Diagnosis"]] + mrow[cols].fillna("").values.tolist()
            mtable = Table(data, colWidths=[60, 70, 190, 140])
            mtable.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
            ]))
            story.append(mtable)
        else:
            story.append(Paragraph("No monitoring entries yet for this region.", styles["Normal"]))

    doc.build(story)
    return path
