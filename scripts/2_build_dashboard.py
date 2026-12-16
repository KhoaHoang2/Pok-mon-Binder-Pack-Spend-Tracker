"""Build a self-contained US Pokemon Collection P&L & Best Exit HTML Dashboard."""

import argparse
import json
import math
from pathlib import Path
import webbrowser

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT_DIR / "data" / "us_card_catalog.csv"
OUTPUT_DIR = ROOT_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "collection_dashboard.html"


def _clean_records(df: pd.DataFrame) -> list[dict]:
    """Convert catalog DataFrame rows into strict JSON-safe dictionaries."""
    records = df.to_dict(orient="records")
    cleaned: list[dict] = []
    for row in records:
        clean_row = {}
        for key, val in row.items():
            if isinstance(val, float) and math.isnan(val):
                clean_row[key] = None
            elif pd.isna(val):
                clean_row[key] = None
            else:
                clean_row[key] = val
        cleaned.append(clean_row)
    return cleaned


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Pok&eacute;mon Binder &amp; Pack Spend Tracker</title>
<style>
  :root {
    color-scheme: dark;
    --bg: #080c14;
    --surface: rgba(17, 24, 39, 0.88);
    --surface-solid: #111827;
    --surface-card: #131c2e;
    --surface-alt: #1b263b;
    --border: rgba(148, 163, 184, 0.15);
    --border-strong: rgba(148, 163, 184, 0.28);
    --text: #f8fafc;
    --text-muted: #cbd5e1;
    --text-light: #94a3b8;
    --blue: #38bdf8;
    --blue-solid: #2563eb;
    --blue-soft: rgba(56, 189, 248, 0.14);
    --blue-border: rgba(56, 189, 248, 0.36);
    --green: #34d399;
    --green-soft: rgba(16, 185, 129, 0.16);
    --green-border: rgba(52, 211, 153, 0.38);
    --amber: #fbbf24;
    --amber-soft: rgba(245, 158, 11, 0.15);
    --amber-border: rgba(251, 191, 36, 0.42);
    --red: #fb7185;
    --red-soft: rgba(244, 63, 94, 0.16);
    --red-border: rgba(251, 113, 133, 0.38);
    --purple: #c084fc;
    --purple-soft: rgba(168, 85, 247, 0.16);
    --purple-border: rgba(192, 132, 252, 0.4);
    --radius: 16px;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.06);
  }

  * { box-sizing: border-box; }

  body {
    margin: 0;
    background-color: var(--bg);
    background-image:
      radial-gradient(ellipse 75% 45% at 12% -8%, rgba(239, 68, 68, 0.16), transparent 60%),
      radial-gradient(ellipse 70% 45% at 88% -6%, rgba(56, 189, 248, 0.17), transparent 60%),
      radial-gradient(ellipse 50% 35% at 50% 10%, rgba(251, 191, 36, 0.07), transparent 65%);
    background-attachment: fixed;
    color: var(--text);
    font-family: "Avenir Next", "Plus Jakarta Sans", "SF Pro Text", "Segoe UI", system-ui, sans-serif;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }

  .num { font-variant-numeric: tabular-nums; }

  .page {
    max-width: 1280px;
    margin: 0 auto;
    padding: 30px 22px 64px;
  }

  /* Hero Header */
  .header-box {
    padding: 4px 2px 20px;
    margin-bottom: 14px;
  }

  .header-top {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 18px;
  }

  .hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 5px 12px;
    border-radius: 999px;
    background: linear-gradient(90deg, rgba(239, 68, 68, 0.18), rgba(251, 191, 36, 0.14));
    border: 1px solid rgba(251, 191, 36, 0.34);
    color: #fde68a;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 10px;
  }

  .header-top h1 {
    margin: 0;
    font-family: "Avenir Next", "SF Pro Display", "Segoe UI", system-ui, sans-serif;
    font-size: clamp(1.85rem, 3.1vw, 2.45rem);
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.12;
    background: linear-gradient(115deg, #ffffff 10%, #bae6fd 58%, #fde68a 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }

  .header-sub {
    margin: 8px 0 0;
    max-width: 660px;
    font-size: 1rem;
    font-weight: 400;
    color: var(--text-muted);
    line-height: 1.5;
  }

  .meta-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .meta-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(17, 24, 39, 0.8);
    backdrop-filter: blur(8px);
    border: 1px solid var(--border);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
    border-radius: 999px;
    padding: 6px 14px;
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--text-muted);
  }

  .controls-bar {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-start;
    gap: 14px 28px;
    padding-bottom: 16px;
    margin-bottom: 18px;
    border-bottom: 1px solid var(--border);
    align-items: end;
  }

  .control-group {
    display: flex;
    flex-direction: column;
    gap: 7px;
  }

  .control-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-light);
  }

  .pill-group {
    display: inline-flex;
    flex-wrap: nowrap;
    background: #0d1422;
    border: 1px solid var(--border);
    border-radius: 11px;
    padding: 4px;
    gap: 4px;
  }

  .pill-btn {
    border: none;
    background: transparent;
    color: var(--text-muted);
    padding: 7px 12px;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition: all 0.16s ease;
  }

  .pill-btn:hover { color: #ffffff; background: rgba(255, 255, 255, 0.05); }

  .pill-btn.active {
    background: linear-gradient(135deg, #2563eb, #0ea5e9);
    color: #ffffff;
    box-shadow: 0 3px 10px rgba(14, 165, 233, 0.32);
  }

  .vendor-control-wrap {
    display: flex;
    flex-wrap: nowrap;
    align-items: flex-end;
    gap: 10px;
  }

  .custom-pct-wrap {
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
  }

  .custom-pct-label {
    font-size: 0.63rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-light);
    line-height: 1;
  }

  .custom-pct-box {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    background: #0d1422;
    border: 1px solid var(--border-strong);
    border-radius: 9px;
    padding: 4px 7px;
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--text-muted);
    white-space: nowrap;
  }

  .custom-pct-box input {
    width: 38px;
    padding: 2px 1px;
    border: none;
    background: transparent;
    color: #ffffff;
    font-size: 0.8rem;
    font-weight: 700;
    text-align: right;
    box-shadow: none;
  }

  .custom-pct-box input:focus { box-shadow: none; }

  /* KPI Strip */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 20px;
  }

  @media (max-width: 980px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  @media (max-width: 540px) {
    .kpi-grid { grid-template-columns: 1fr; }
  }

  .kpi-card {
    position: relative;
    overflow: hidden;
    background: linear-gradient(180deg, rgba(22, 31, 50, 0.92), rgba(15, 23, 42, 0.95));
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px 20px 18px;
    box-shadow: var(--shadow);
  }

  .kpi-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, #ef4444, #f59e0b);
  }

  .kpi-card.k-binder::before { background: linear-gradient(90deg, #0ea5e9, #38bdf8); }
  .kpi-card.k-pnl::before { background: linear-gradient(90deg, #10b981, #34d399); }
  .kpi-card.k-pack::before { background: linear-gradient(90deg, #a855f7, #f59e0b); }

  .kpi-label {
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-light);
    margin-bottom: 8px;
  }

  .kpi-value {
    font-size: 1.95rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.1;
  }

  .kpi-value.green { color: var(--green); }
  .kpi-value.red { color: var(--red); }
  .kpi-value.blue { color: var(--blue); }
  .kpi-value.purple { color: var(--purple); }

  .kpi-sub {
    margin-top: 8px;
    font-size: 0.81rem;
    color: var(--text-muted);
    line-height: 1.4;
  }

  .recovery-track {
    margin-top: 10px;
    height: 9px;
    background: #090e1a;
    border: 1px solid var(--border);
    border-radius: 999px;
    overflow: hidden;
  }

  .recovery-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #a855f7, #ec4899, #f59e0b);
    transition: width 0.25s ease;
  }

  /* Quick-Add Action Bar */
  .action-bar {
    position: relative;
    z-index: 40;
    background: var(--surface);
    backdrop-filter: blur(10px);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 20px;
    box-shadow: var(--shadow);
    margin-bottom: 20px;
  }

  .action-top {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }

  .action-buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
  }

  .toolbar-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .drawer-panel {
    margin-top: 16px;
    padding-top: 18px;
    border-top: 1px solid var(--border);
    display: none;
  }

  .drawer-panel.open { display: block; }

  /* Sample Banner */
  .sample-banner {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    background: linear-gradient(90deg, rgba(56, 189, 248, 0.14), rgba(168, 85, 247, 0.12));
    border: 1px solid var(--blue-border);
    color: #e0f2fe;
    border-radius: 12px;
    padding: 11px 16px;
    font-size: 0.86rem;
    font-weight: 500;
    margin-bottom: 18px;
  }

  .dismiss-btn {
    border: 1px solid var(--blue-border);
    background: var(--surface-solid);
    color: #bae6fd;
    padding: 5px 12px;
    border-radius: 8px;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
  }

  /* Forms & Inputs */
  .search-filters {
    display: grid;
    grid-template-columns: minmax(260px, 540px);
    gap: 14px;
    margin-bottom: 16px;
  }

  .add-form {
    display: grid;
    grid-template-columns: 1.9fr 165px 86px 175px 140px auto;
    gap: 12px;
    align-items: end;
  }

  #drawer-add-card .field-label {
    font-size: 0.78rem;
  }

  #drawer-add-card input[type="text"],
  #drawer-add-card input[type="number"],
  #drawer-add-card select {
    padding: 12px 14px;
    font-size: 0.96rem;
    min-height: 46px;
  }

  #drawer-add-card .btn-primary {
    padding: 12px 22px;
    font-size: 0.96rem;
    min-height: 46px;
  }

  .pack-form {
    display: grid;
    grid-template-columns: 145px 1.3fr 1fr 90px 120px auto;
    gap: 12px;
    align-items: end;
  }

  @media (max-width: 980px) {
    .search-filters { grid-template-columns: 1fr; }
    .add-form, .pack-form { grid-template-columns: 1fr 1fr; }
    .search-col { grid-column: 1 / -1; }
  }

  .field-wrap {
    display: flex;
    flex-direction: column;
    gap: 6px;
    position: relative;
  }

  .field-label {
    font-size: 0.73rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-light);
  }

  input[type="text"], input[type="number"], input[type="date"], select {
    width: 100%;
    padding: 9px 12px;
    border: 1px solid var(--border-strong);
    border-radius: 10px;
    background: #0d1422;
    color: var(--text);
    font-family: inherit;
    font-size: 0.88rem;
    outline: none;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }

  input:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  input:focus, select:focus {
    border-color: var(--blue);
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.18);
  }

  .field-hint {
    font-size: 0.76rem;
    color: var(--text-light);
    margin-top: 6px;
  }

  .btn-primary {
    border: none;
    background: linear-gradient(135deg, #2563eb, #0ea5e9);
    color: #ffffff;
    padding: 10px 18px;
    border-radius: 10px;
    font-family: inherit;
    font-size: 0.88rem;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
    transition: transform 0.12s ease, filter 0.12s ease;
  }

  .btn-primary:hover { filter: brightness(1.08); transform: translateY(-1px); }

  .btn-toggle {
    border: 1px solid rgba(56, 189, 248, 0.4);
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.22), rgba(14, 165, 233, 0.16));
    color: #bae6fd;
    padding: 9px 16px;
    border-radius: 10px;
    font-family: inherit;
    font-size: 0.88rem;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.15s ease;
  }

  .btn-toggle:hover { filter: brightness(1.12); transform: translateY(-1px); }

  .btn-toggle.active {
    background: linear-gradient(135deg, #2563eb, #0ea5e9);
    border-color: transparent;
    color: #ffffff;
    box-shadow: 0 4px 14px rgba(14, 165, 233, 0.32);
  }

  #toggle-add-pack {
    border-color: rgba(251, 191, 36, 0.42);
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.18), rgba(168, 85, 247, 0.14));
    color: #fde68a;
  }

  #toggle-add-pack.active {
    background: linear-gradient(135deg, #d97706, #f59e0b);
    color: #0b1120;
    box-shadow: 0 4px 14px rgba(245, 158, 11, 0.32);
  }

  .btn-secondary {
    border: 1px solid var(--border);
    background: rgba(30, 41, 59, 0.65);
    color: var(--text-muted);
    padding: 7px 12px;
    border-radius: 9px;
    font-family: inherit;
    font-size: 0.79rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.14s ease;
  }

  .btn-secondary:hover:not(:disabled) { background: var(--surface-alt); color: #ffffff; border-color: var(--border-strong); }

  .btn-secondary:disabled {
    opacity: 0.42;
    cursor: not-allowed;
  }

  #btn-load-sample {
    border-color: rgba(192, 132, 252, 0.5);
    background: linear-gradient(135deg, rgba(168, 85, 247, 0.28), rgba(99, 102, 241, 0.24));
    color: #f3e8ff;
    font-weight: 700;
  }

  #btn-load-sample:hover {
    background: linear-gradient(135deg, #9333ea, #6366f1);
    border-color: transparent;
    color: #ffffff;
    box-shadow: 0 3px 12px rgba(168, 85, 247, 0.35);
  }

  #btn-save-csv,
  #btn-import-csv {
    border-color: rgba(52, 211, 153, 0.48);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.24), rgba(20, 184, 166, 0.2));
    color: #a7f3d0;
    font-weight: 700;
  }

  #btn-save-csv:hover,
  #btn-import-csv:hover {
    background: linear-gradient(135deg, #059669, #0d9488);
    border-color: transparent;
    color: #ffffff;
    box-shadow: 0 3px 12px rgba(16, 185, 129, 0.32);
  }

  .btn-danger {
    border: 1px solid var(--red-border);
    background: var(--red-soft);
    color: var(--red);
    padding: 7px 12px;
    border-radius: 9px;
    font-family: inherit;
    font-size: 0.79rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }

  .btn-sell {
    border: 1px solid rgba(52, 211, 153, 0.48);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.24), rgba(5, 150, 105, 0.2));
    color: #6ee7b7;
    padding: 6px 13px;
    border-radius: 8px;
    font-family: inherit;
    font-size: 0.78rem;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.14s ease;
  }

  .btn-sell:hover { background: #10b981; color: #052e16; }

  /* Autocomplete */
  .autocomplete-list {
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    z-index: 60;
    margin-top: 6px;
    background: #0f172a;
    border: 1px solid var(--border-strong);
    border-radius: 12px;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.65);
    max-height: 420px;
    overflow-y: auto;
    display: none;
  }

  .ac-item {
    display: grid;
    grid-template-columns: 38px 1fr auto;
    gap: 12px;
    align-items: center;
    padding: 9px 14px;
    border-bottom: 1px solid var(--border);
    cursor: pointer;
  }

  .ac-item:last-child { border-bottom: none; }
  .ac-item:hover { background: var(--blue-soft); }

  .ac-thumb {
    width: 38px;
    height: 53px;
    border-radius: 5px;
    object-fit: cover;
    background: var(--surface-alt);
  }

  .ac-name { font-weight: 700; font-size: 0.9rem; }
  .ac-meta { font-size: 0.76rem; color: var(--text-light); }
  .ac-price { font-weight: 700; font-size: 0.85rem; text-align: right; }

  /* Section Box */
  .section-box {
    position: relative;
    z-index: 1;
    background: var(--surface);
    backdrop-filter: blur(10px);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px 26px;
    box-shadow: var(--shadow);
    margin-bottom: 22px;
  }

  .section-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
  }

  .section-head h2 {
    margin: 0;
    font-size: 1.32rem;
    font-weight: 800;
    letter-spacing: -0.02em;
  }

  .section-head p {
    margin: 3px 0 0;
    font-size: 0.86rem;
    color: var(--text-light);
  }

  .filter-pills {
    display: inline-flex;
    flex-wrap: wrap;
    gap: 7px;
  }

  .filter-pill {
    border: 1px solid var(--border);
    background: #0d1422;
    color: var(--text-muted);
    padding: 6px 14px;
    border-radius: 999px;
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.14s ease;
  }

  .filter-pill:hover { color: #ffffff; border-color: var(--border-strong); }

  .filter-pill.active {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.24), rgba(37, 99, 235, 0.24));
    border-color: var(--blue-border);
    color: #e0f2fe;
  }

  /* Badges */
  .badge-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 10px;
  }

  .badge {
    display: inline-flex;
    align-items: center;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 600;
    border: 1px solid var(--border);
    background: rgba(30, 41, 59, 0.72);
    color: var(--text-muted);
  }

  .b-blue { background: var(--blue-soft); color: #bae6fd; border-color: var(--blue-border); }
  .b-green { background: var(--green-soft); color: #6ee7b7; border-color: var(--green-border); }
  .b-amber { background: var(--amber-soft); color: #fde68a; border-color: var(--amber-border); }
  .b-red { background: var(--red-soft); color: #fda4af; border-color: var(--red-border); }
  .b-purple { background: var(--purple-soft); color: #e9d5ff; border-color: var(--purple-border); }

  /* Owned Cards Grid */
  .cards-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
  }

  @media (max-width: 940px) {
    .cards-grid { grid-template-columns: 1fr; }
  }

  .exit-card {
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px;
    background: linear-gradient(160deg, rgba(24, 34, 56, 0.94), rgba(14, 21, 37, 0.96));
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.05);
    display: grid;
    grid-template-columns: 118px 1fr;
    gap: 18px;
    align-items: start;
    transition: transform 0.18s ease, border-color 0.18s ease;
  }

  .exit-card:hover {
    transform: translateY(-2px);
    border-color: rgba(56, 189, 248, 0.35);
  }

  @media (max-width: 520px) {
    .exit-card { grid-template-columns: 1fr; }
  }

  .card-art {
    width: 118px;
    aspect-ratio: 245 / 342;
    border-radius: 9px;
    overflow: hidden;
    background: var(--surface-alt);
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.55);
  }

  .card-art img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }

  .card-top-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
  }

  .card-title {
    margin: 0;
    font-size: 1.08rem;
    font-weight: 800;
    letter-spacing: -0.015em;
  }

  .card-subtitle {
    font-size: 0.82rem;
    color: var(--text-light);
    margin: 3px 0 9px;
  }

  .undercut-note {
    font-size: 0.77rem;
    color: var(--text-light);
    margin-bottom: 8px;
  }

  .verdict-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    border-radius: 9px;
    font-size: 0.81rem;
    font-weight: 700;
    margin-bottom: 11px;
  }

  /* 3-Bar Exit Comparison */
  .exit-bars {
    display: flex;
    flex-direction: column;
    gap: 9px;
    margin-bottom: 11px;
  }

  .bar-item {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .bar-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    font-size: 0.81rem;
  }

  .bar-name { font-weight: 700; color: var(--text); }
  .bar-meta { font-size: 0.74rem; color: var(--text-light); }

  .bar-track {
    height: 10px;
    background: #090e1a;
    border-radius: 999px;
    overflow: hidden;
  }

  .bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.25s ease;
  }

  .paid-summary {
    font-size: 0.81rem;
    padding: 7px 11px;
    border-radius: 9px;
    background: rgba(13, 20, 34, 0.85);
    border: 1px solid var(--border);
    margin-bottom: 11px;
  }

  .card-actions {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    font-size: 0.79rem;
  }

  .inline-edits {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .inline-edits input, .inline-edits select {
    padding: 4px 8px;
    font-size: 0.78rem;
    border-radius: 7px;
    width: auto;
  }

  .market-links {
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
  }

  .market-links a {
    color: var(--blue);
    text-decoration: none;
    font-weight: 600;
  }

  .market-links a:hover { text-decoration: underline; }

  .remove-btn {
    border: none;
    background: transparent;
    color: var(--red);
    font-family: inherit;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
    padding: 3px 6px;
  }

  /* History Drawer */
  .history-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    margin-top: 14px;
  }

  @media (max-width: 900px) {
    .history-grid { grid-template-columns: 1fr; }
  }

  .history-card {
    background: var(--surface-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    overflow-x: auto;
  }

  .history-card h3 {
    margin: 0 0 10px;
    font-size: 0.96rem;
    font-weight: 700;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.81rem;
  }

  th, td {
    text-align: left;
    padding: 8px 6px;
    border-bottom: 1px solid var(--border);
  }

  th {
    color: var(--text-light);
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }

  .empty-box {
    padding: 26px;
    text-align: center;
    background: rgba(13, 20, 34, 0.7);
    border: 1px dashed var(--border-strong);
    border-radius: 12px;
    color: var(--text-muted);
    font-size: 0.9rem;
  }

  /* Modal */
  .modal-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(2, 6, 23, 0.8);
    backdrop-filter: blur(4px);
    display: none;
    align-items: center;
    justify-content: center;
    padding: 16px;
    z-index: 100;
  }

  .modal-backdrop.open { display: flex; }

  .modal-card {
    background: #111827;
    border: 1px solid var(--border-strong);
    border-radius: var(--radius);
    padding: 24px;
    width: 100%;
    max-width: 440px;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.7);
  }

  .modal-card h3 {
    margin: 0 0 6px;
    font-size: 1.15rem;
    font-weight: 800;
  }

  .modal-form {
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin-top: 14px;
  }

  .modal-actions {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 6px;
  }

  .pos { color: var(--green); font-weight: 700; }
  .neg { color: var(--red); font-weight: 700; }

  .footer-note {
    text-align: center;
    font-size: 0.79rem;
    color: var(--text-light);
    margin-top: 12px;
  }
</style>
</head>
<body>
<div class="page">
  <header class="header-box">
    <div class="header-top">
      <div>
        <div class="hero-eyebrow">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
            <path d="M2 12h7a3 3 0 0 0 6 0h7" stroke="currentColor" stroke-width="2"/>
            <circle cx="12" cy="12" r="2.2" fill="currentColor"/>
          </svg>
          US Collector Edition
        </div>
        <h1>Pok&eacute;mon Binder &amp; Pack Spend Tracker</h1>
        <p class="header-sub">Keep tabs on your pulls, card purchases, and sales, and compare your real payout options using daily US market prices.</p>
      </div>
      <div class="meta-pills">
        <span class="meta-pill">Updated: <span id="meta-date" class="num">--</span></span>
        <span class="meta-pill">US Catalog: <span id="meta-count" class="num">0</span> cards</span>
      </div>
    </div>
  </header>

  <section class="kpi-grid">
    <div class="kpi-card k-binder">
      <div class="kpi-label">Binder Value Today</div>
      <div class="kpi-value blue num" id="kpi-binder-val">$0.00</div>
      <div class="kpi-sub num" id="kpi-binder-sub">Best Realistic Cashout: <strong>$0.00</strong> (0% kept)</div>
    </div>
    <div class="kpi-card k-pnl">
      <div class="kpi-label">Total Net P&amp;L (After Fees)</div>
      <div class="kpi-value green num" id="kpi-pnl-val">$0.00</div>
      <div class="kpi-sub num" id="kpi-pnl-sub">Realized Cash Banked: $0.00 &bull; App Market P&amp;L: $0.00</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Total Cash Spent</div>
      <div class="kpi-value num" id="kpi-spent-val">$0.00</div>
      <div class="kpi-sub num" id="kpi-spent-sub">Singles: $0.00 &bull; Packs: $0.00</div>
    </div>
    <div class="kpi-card k-pack">
      <div class="kpi-label">Pack Recovery</div>
      <div class="kpi-value purple num" id="kpi-pack-val">0%</div>
      <div class="kpi-sub num" id="kpi-pack-sub">$0.00 recovered of $0.00 spent</div>
      <div class="recovery-track"><div class="recovery-fill" id="kpi-pack-bar" style="width:0%"></div></div>
    </div>
  </section>

  <section class="action-bar">
    <div class="action-top">
      <div class="action-buttons">
        <button type="button" class="btn-toggle" id="toggle-add-card">+ Add Card to Binder</button>
        <button type="button" class="btn-toggle" id="toggle-add-pack">+ Packs &amp; Boxes Bought</button>
      </div>
      <div class="toolbar-actions">
        <button type="button" class="btn-secondary" id="btn-load-sample" title="Load the 30th Celebration sample template">Sample</button>
        <button type="button" class="btn-secondary" id="btn-save-csv">Save &amp; Export</button>
        <button type="button" class="btn-secondary" id="btn-import-csv">Import</button>
        <input type="file" id="import-csv-file" accept=".csv,text/csv" style="display:none" />
        <button type="button" class="btn-secondary" id="btn-undo" disabled>Undo</button>
        <button type="button" class="btn-danger" id="btn-reset-all">Reset</button>
      </div>
    </div>

    <div class="drawer-panel" id="drawer-add-card">
      <div class="search-filters">
        <div class="field-wrap">
          <label class="field-label" for="search-set">Filter by Set</label>
          <select id="search-set"><option value="ALL">All Sets</option></select>
        </div>
      </div>

      <form class="add-form" id="add-card-form" autocomplete="off">
        <div class="field-wrap search-col">
          <label class="field-label" for="card-search">Search Card Name or # (Click to Browse)</label>
          <input type="text" id="card-search" placeholder="Type name or # (e.g. Charizard or 199), or click to browse set..." />
          <div class="autocomplete-list" id="ac-list"></div>
        </div>

        <div class="field-wrap">
          <label class="field-label" for="add-source">How You Got It</label>
          <select id="add-source">
            <option value="bought">Bought Single</option>
            <option value="pulled">Pulled from Pack</option>
            <option value="traded">Traded For</option>
          </select>
        </div>

        <div class="field-wrap">
          <label class="field-label" for="add-qty">Qty</label>
          <input type="number" id="add-qty" min="1" max="99" value="1" />
        </div>

        <div class="field-wrap">
          <label class="field-label" for="add-cond">Condition</label>
          <select id="add-cond">
            <option value="Near Mint">Near Mint (100%)</option>
            <option value="Lightly Played">Lightly Played (85%)</option>
            <option value="Moderately Played">Moderately Played (70%)</option>
          </select>
        </div>

        <div class="field-wrap">
          <label class="field-label" for="add-paid">Total Paid ($)</label>
          <input type="number" id="add-paid" min="0" step="0.01" placeholder="0.00" />
        </div>

        <button type="submit" class="btn-primary">Add Card</button>
      </form>

      <div id="pack-link-row" style="display:none;margin-top:10px;grid-template-columns:1fr 2fr;gap:12px;align-items:center;">
        <div class="field-wrap">
          <label class="field-label" for="add-pack-session">Tag Pack Purchase (Optional)</label>
          <select id="add-pack-session"><option value="">No specific pack session</option></select>
        </div>
        <div class="field-hint">Locked at <strong>$0 card cost</strong> &mdash; real cash spent is counted once under Packs &amp; Boxes Bought (zero double-counting).</div>
      </div>
    </div>

    <div class="drawer-panel" id="drawer-add-pack">
      <form class="pack-form" id="add-pack-form" autocomplete="off">
        <div class="field-wrap">
          <label class="field-label" for="pack-date">Date</label>
          <input type="date" id="pack-date" required />
        </div>
        <div class="field-wrap">
          <label class="field-label" for="pack-set">Set Name</label>
          <select id="pack-set"><option value="Other / Mixed">Other / Mixed</option></select>
        </div>
        <div class="field-wrap">
          <label class="field-label" for="pack-note">Product</label>
          <input type="text" id="pack-note" list="pack-product-presets" placeholder="ETB, Booster Box, 3 Packs..." required />
          <datalist id="pack-product-presets">
            <option value="Booster Packs"></option>
            <option value="ETB"></option>
            <option value="Booster Bundle"></option>
            <option value="Booster Box"></option>
          </datalist>
        </div>
        <div class="field-wrap">
          <label class="field-label" for="pack-count">Packs</label>
          <input type="number" id="pack-count" min="1" max="500" value="1" required />
        </div>
        <div class="field-wrap">
          <label class="field-label" for="pack-cost">Total Spent ($)</label>
          <input type="number" id="pack-cost" min="0" step="0.01" placeholder="55.00" required />
        </div>
        <button type="submit" class="btn-primary">Save Purchase</button>
      </form>
    </div>
  </section>

  <div id="sample-banner-slot"></div>

  <section class="section-box">
    <div class="controls-bar">
      <div class="control-group">
        <span class="control-label">Instant Vendor Cashout %</span>
        <div class="vendor-control-wrap">
          <div class="pill-group" id="ctrl-vendor">
            <button type="button" class="pill-btn" data-val="70">70%</button>
            <button type="button" class="pill-btn" data-val="75">75%</button>
            <button type="button" class="pill-btn active" data-val="80">80%</button>
            <button type="button" class="pill-btn" data-val="85">85%</button>
          </div>
          <div class="custom-pct-wrap" title="Enter any custom cashout percentage (1-100%)">
            <span class="custom-pct-label">Custom</span>
            <label class="custom-pct-box">
              <input type="number" id="vendor-custom" min="1" max="100" step="0.5" value="80" aria-label="Custom vendor cashout percentage" />
              <span>%</span>
            </label>
          </div>
        </div>
      </div>
    </div>

    <div class="section-head">
      <div>
        <h2>My Binder</h2>
        <p>Exact 2026 payouts after TCGplayer/eBay fees &amp; domestic shipping ($1.25 under $20, $4.50 for $20+)</p>
      </div>
      <div class="filter-pills" id="binder-filters">
        <button type="button" class="filter-pill active" data-filter="all">All Cards</button>
        <button type="button" class="filter-pill" data-filter="pulled">Pulled</button>
        <button type="button" class="filter-pill" data-filter="bought">Bought</button>
      </div>
    </div>
    <div id="owned-grid"></div>
  </section>

  <section class="section-box">
    <div class="section-head" style="margin-bottom:0;">
      <div>
        <h2>Packs &amp; Boxes Bought &amp; Sold History</h2>
        <p id="history-summary-line">0 pack purchases &bull; 0 sold cards recorded</p>
      </div>
      <button type="button" class="btn-secondary" id="toggle-history-btn">Show History Tables</button>
    </div>
    <div id="history-drawer" style="display:none;">
      <div class="history-grid">
        <div class="history-card">
          <h3>Packs &amp; Boxes Bought</h3>
          <div id="pack-history-slot"></div>
        </div>
        <div class="history-card">
          <h3>Sold Cards Log</h3>
          <div id="sold-history-slot"></div>
        </div>
      </div>
    </div>
  </section>

  <p class="footer-note">
    2026 US Fee Schedule: TCGplayer 10.75% (capped at $75/card) + 2.5% + $0.30 &bull; eBay 13.25% up to $7,500 (2.35% above) + $0.30/$0.40 &bull; Shipping $1.25 (&lt;$20) / $4.50 ($20+).
  </p>
</div>

<!-- Mark Sold Modal -->
<div class="modal-backdrop" id="sold-modal">
  <div class="modal-card">
    <h3>Mark Card as Sold</h3>
    <p id="sold-modal-subtitle" style="margin:0;font-size:0.84rem;color:var(--text-light);"></p>
    <form class="modal-form" id="sold-modal-form">
      <div class="field-wrap">
        <label class="field-label" for="sold-qty">Quantity Sold</label>
        <input type="number" id="sold-qty" min="1" max="99" value="1" required />
      </div>
      <div class="field-wrap">
        <label class="field-label" for="sold-channel">Sale Channel</label>
        <select id="sold-channel">
          <option value="TCGplayer">TCGplayer</option>
          <option value="eBay">eBay</option>
          <option value="Instant Vendor">Instant Vendor</option>
          <option value="Other">Other</option>
        </select>
      </div>
      <div class="field-wrap">
        <label class="field-label" for="sold-net">Net Cash Received ($)</label>
        <input type="number" id="sold-net" min="0" step="0.01" required />
      </div>
      <div class="field-wrap">
        <label class="field-label" for="sold-date">Sale Date</label>
        <input type="date" id="sold-date" required />
      </div>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" id="sold-cancel">Cancel</button>
        <button type="submit" class="btn-primary">Confirm &amp; Bank Cash</button>
      </div>
    </form>
  </div>
</div>

<script>
const CATALOG = __DATA_JSON__;
const CATALOG_MAP = new Map(CATALOG.map((c) => [c.card_id, c]));

const STORAGE_KEY = "pokemon_us_planner_v3";
const LEGACY_V2_KEY = "pokemon_us_planner_v2";
const LEGACY_V1_KEY = "pokemon_us_binder_v1";
const SAMPLE_BANNER_KEY = "pokemon_us_sample_dismissed_v3";

const COND_MULT = {
  "Near Mint": 1.0,
  "Lightly Played": 0.85,
  "Moderately Played": 0.70
};

const SOURCE_LABELS = {
  bought: "Bought Single",
  pulled: "Pulled from Pack",
  traded: "Traded For"
};

const state = {
  vendorPct: 80,
  binderFilter: "all",
  historyOpen: false,
  selectedCatalogId: null,
  binder: [],
  packLogs: [],
  soldLogs: [],
  undoStack: [],
  isSample: false,
  bannerDismissed: false,
  sellingEntryId: null
};

const FALLBACK_ART =
  `<svg viewBox="0 0 120 168" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">` +
  `<rect width="120" height="168" fill="#1e293b"/>` +
  `<circle cx="60" cy="76" r="20" fill="#334155"/>` +
  `<text x="60" y="118" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#94a3b8">No Art</text>` +
  `</svg>`;

function uid(prefix = "id") {
  return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;
}

function todayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function round2(n) {
  return Math.round((Number(n) || 0) * 100) / 100;
}

function fmtUsd(val, signed = false) {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  const abs = Math.abs(val).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (val < -0.005) return `-$${abs}`;
  return signed && val > 0.005 ? `+$${abs}` : `$${abs}`;
}

function fmtPct(val, decimals = 1, signed = false) {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  const sign = signed && val > 0 ? "+" : "";
  return `${sign}${val.toFixed(decimals)}%`;
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function tcgProductUrl(card) {
  return card.product_url && String(card.product_url).trim()
    ? card.product_url
    : `https://www.tcgplayer.com/search/pokemon/product?q=${encodeURIComponent(`${card.card_name} ${card.local_id}`)}`;
}

function ebaySoldUrl(card) {
  const q = encodeURIComponent(`${card.card_name} ${card.local_id} ${card.set_name}`);
  return `https://www.ebay.com/sch/i.html?_nkw=${q}&LH_Sold=1&LH_Complete=1`;
}

function calcChannelNets(salePrice, condMarket, vendorPct) {
  const shipping = salePrice < 20.0 ? 1.25 : 4.50;
  const tcgCapHit = salePrice > 697.67;
  const tcgCommission = Math.min(salePrice * 0.1075, 75.0);
  const tcgTx = salePrice * 0.025 + 0.30;
  const tcgFeesTotal = tcgCommission + tcgTx + shipping;
  const tcgNet = Math.max(0, salePrice - tcgFeesTotal);

  const ebayFvf = Math.min(salePrice, 7500) * 0.1325 + Math.max(0, salePrice - 7500) * 0.0235;
  const ebayOrder = salePrice <= 10.0 ? 0.30 : 0.40;
  const ebayFeesTotal = ebayFvf + ebayOrder + shipping;
  const ebayNet = Math.max(0, salePrice - ebayFeesTotal);

  const vendorNet = condMarket * (vendorPct / 100.0);
  const bestOnlineNet = Math.max(tcgNet, ebayNet);
  const bestOnlineVenue = tcgNet >= ebayNet ? "TCGplayer" : "eBay";
  const bestCashout = Math.max(bestOnlineNet, vendorNet);

  let bestChannel = bestOnlineVenue;
  if (vendorNet >= bestOnlineNet) bestChannel = "Instant Vendor";

  return {
    shipping,
    tcgCapHit,
    tcgFeesTotal,
    tcgNet,
    ebayFeesTotal,
    ebayNet,
    vendorNet,
    bestOnlineNet,
    bestOnlineVenue,
    bestCashout,
    bestChannel
  };
}

function evaluateEntry(entry) {
  const card = CATALOG_MAP.get(entry.card_id);
  if (!card) return null;

  const qty = Math.max(1, Number(entry.qty) || 1);
  const cond = COND_MULT[entry.condition] ? entry.condition : "Near Mint";
  const mult = COND_MULT[cond];
  const source = SOURCE_LABELS[entry.source] ? entry.source : "bought";
  const totalPaid = source === "pulled" ? 0 : Math.max(0, Number(entry.paid_usd) || 0);
  const paidPerUnit = totalPaid > 0 ? totalPaid / qty : 0;

  const baseApiMarket = card.tcg_market_usd !== null && card.tcg_market_usd > 0 ? card.tcg_market_usd : null;
  const customMarket = entry.custom_market !== null && entry.custom_market !== undefined && entry.custom_market !== "" && Number(entry.custom_market) > 0
    ? Number(entry.custom_market)
    : null;
  const baseMarket = baseApiMarket !== null ? baseApiMarket : customMarket;
  const hasPrice = baseMarket !== null;

  if (!hasPrice) {
    return {
      entry,
      card,
      qty,
      condition: cond,
      source,
      totalPaid,
      paidPerUnit,
      hasPrice: false,
      customMarket: null,
      condMarket: 0,
      condLow: 0,
      salePrice: 0,
      shipping: 0,
      tcgCapHit: false,
      tcgFeesTotal: 0,
      tcgNetUnit: 0,
      ebayFeesTotal: 0,
      ebayNetUnit: 0,
      vendorNetUnit: 0,
      bestOnlineNetUnit: 0,
      bestOnlineVenue: "TCGplayer",
      bestCashoutUnit: 0,
      bestChannel: "TCGplayer",
      isSqueeze: false,
      verdictText: "No US API Price — Enter Value or Check Links",
      verdictClass: "b-amber"
    };
  }

  const condMarket = baseMarket * mult;
  const rawLow = (baseApiMarket !== null && card.tcg_low_usd > 0) ? card.tcg_low_usd : baseMarket;
  const condLow = rawLow * mult;
  const isSqueeze = card.market_status === "Supply Squeeze";

  const salePrice = isSqueeze && condLow > 0
    ? Math.max(condMarket, condLow * 0.95)
    : condMarket;

  const nets = calcChannelNets(salePrice, condMarket, state.vendorPct);
  const vendorBeatsOrNearOnline = nets.vendorNet >= nets.bestOnlineNet * 0.97;

  let verdictText = vendorBeatsOrNearOnline ? "Best: Instant Vendor Cash" : `Best: Sell on ${nets.bestOnlineVenue}`;
  let verdictClass = vendorBeatsOrNearOnline ? "b-blue" : "b-green";

  if (isSqueeze) {
    verdictText = "Hold / List Near Buy Now";
    verdictClass = "b-amber";
  }

  return {
    entry,
    card,
    qty,
    condition: cond,
    source,
    totalPaid,
    paidPerUnit,
    hasPrice: true,
    customMarket,
    condMarket,
    condLow,
    salePrice,
    shipping: nets.shipping,
    tcgCapHit: nets.tcgCapHit,
    tcgFeesTotal: nets.tcgFeesTotal,
    tcgNetUnit: nets.tcgNet,
    ebayFeesTotal: nets.ebayFeesTotal,
    ebayNetUnit: nets.ebayNet,
    vendorNetUnit: nets.vendorNet,
    bestOnlineNetUnit: nets.bestOnlineNet,
    bestOnlineVenue: nets.bestOnlineVenue,
    bestCashoutUnit: nets.bestCashout,
    bestChannel: nets.bestChannel,
    isSqueeze,
    verdictText,
    verdictClass
  };
}

function buildSampleData() {
  const findCelebrationCard = (exactName) => {
    const target = exactName.toLowerCase();
    const matches = CATALOG
      .filter((c) => c.set_name === "30th Celebration" && String(c.card_name || "").trim().toLowerCase() === target)
      .sort((a, b) => (b.tcg_market_usd ?? -1) - (a.tcg_market_usd ?? -1));
    return matches[0] || null;
  };

  const pack1Id = uid("pack");
  const d = todayIso();

  const packLogs = [
    {
      id: pack1Id,
      date: d,
      set_name: "30th Celebration",
      product_note: "30th Celebration ETB",
      pack_count: 9,
      cost_usd: 55.0
    }
  ];

  const starterNames = ["Gengar ex", "Mewtwo ex", "Greninja ex", "Meowth"];
  const binder = [];
  for (const name of starterNames) {
    const card = findCelebrationCard(name);
    if (card) {
      binder.push({
        id: uid("card"),
        card_id: card.card_id,
        card_name: card.card_name,
        set_name: card.set_name,
        qty: 1,
        condition: "Near Mint",
        source: "pulled",
        paid_usd: 0,
        pack_session_id: pack1Id,
        added_date: d
      });
    }
  }

  return { binder, packLogs, soldLogs: [], isSample: true };
}

function pushUndoSnapshot() {
  state.undoStack.push(JSON.parse(JSON.stringify({
    binder: state.binder,
    packLogs: state.packLogs,
    soldLogs: state.soldLogs,
    isSample: state.isSample
  })));
  if (state.undoStack.length > 30) {
    state.undoStack.shift();
  }
}

function undoLastAction() {
  if (!state.undoStack.length) return;
  const prev = state.undoStack.pop();
  state.binder = Array.isArray(prev.binder) ? prev.binder : [];
  state.packLogs = Array.isArray(prev.packLogs) ? prev.packLogs : [];
  state.soldLogs = Array.isArray(prev.soldLogs) ? prev.soldLogs : [];
  state.isSample = Boolean(prev.isSample);
  saveState();
  renderAll();
}

function saveState() {
  const enrichedBinder = state.binder.map((item) => {
    const c = CATALOG_MAP.get(item.card_id);
    return c ? { ...item, card_name: c.card_name, set_name: c.set_name } : item;
  });
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    isSample: state.isSample,
    binder: enrichedBinder,
    packLogs: state.packLogs,
    soldLogs: state.soldLogs
  }));
}

function resolveCatalogItem(item) {
  if (CATALOG_MAP.has(item.card_id)) return item;
  if (item.card_name && item.set_name) {
    const normName = String(item.card_name).trim().toLowerCase();
    const normSet = String(item.set_name).trim().toLowerCase();
    const match = CATALOG.find(
      (c) => c.card_name.trim().toLowerCase() === normName &&
        (c.set_name.trim().toLowerCase() === normSet || c.set_name.toLowerCase().includes(normSet) || normSet.includes(c.set_name.toLowerCase()))
    );
    if (match) return { ...item, card_id: match.card_id };
  }
  return null;
}

function loadState() {
  state.bannerDismissed = localStorage.getItem(SAMPLE_BANNER_KEY) === "1";

  const rawV3 = localStorage.getItem(STORAGE_KEY);
  if (rawV3) {
    try {
      const parsed = JSON.parse(rawV3);
      if (parsed && Array.isArray(parsed.binder)) {
        state.binder = parsed.binder.map(resolveCatalogItem).filter(Boolean);
        state.packLogs = Array.isArray(parsed.packLogs) ? parsed.packLogs : [];
        state.soldLogs = Array.isArray(parsed.soldLogs) ? parsed.soldLogs : [];
        state.isSample = Boolean(parsed.isSample);
        return;
      }
    } catch (_) {}
  }

  // Migrate non-sample v2 data automatically if present
  const rawV2 = localStorage.getItem(LEGACY_V2_KEY);
  if (rawV2) {
    try {
      const parsed = JSON.parse(rawV2);
      if (parsed && Array.isArray(parsed.binder) && !parsed.isSample) {
        state.binder = parsed.binder.map(resolveCatalogItem).filter(Boolean);
        state.packLogs = Array.isArray(parsed.packLogs) ? parsed.packLogs : [];
        state.soldLogs = Array.isArray(parsed.soldLogs) ? parsed.soldLogs : [];
        state.isSample = false;
        saveState();
        return;
      }
    } catch (_) {}
  }

  // Migrate non-sample legacy v1 data if present
  const rawV1 = localStorage.getItem(LEGACY_V1_KEY);
  if (rawV1) {
    try {
      const parsed = JSON.parse(rawV1);
      if (parsed && Array.isArray(parsed.items) && !parsed.isSample) {
        state.binder = parsed.items.map(resolveCatalogItem).filter(Boolean).map((it) => ({
          id: uid("card"),
          card_id: it.card_id,
          card_name: it.card_name || "",
          set_name: it.set_name || "",
          qty: Math.max(1, Number(it.qty) || 1),
          condition: COND_MULT[it.condition] ? it.condition : "Near Mint",
          source: "bought",
          paid_usd: (it.paid !== null && it.paid !== undefined && it.paid !== "") ? round2(Number(it.paid) * (Number(it.qty) || 1)) : 0,
          custom_market: it.customMarket ?? null,
          pack_session_id: null,
          added_date: todayIso()
        }));
        state.packLogs = [];
        state.soldLogs = [];
        state.isSample = false;
        saveState();
        return;
      }
    } catch (_) {}
  }

  const sample = buildSampleData();
  state.binder = sample.binder;
  state.packLogs = sample.packLogs;
  state.soldLogs = sample.soldLogs;
  state.isSample = true;
  saveState();
}

function computePortfolioMetrics(evals) {
  let binderMarketValue = 0;
  let binderBestCashout = 0;
  let activeSinglesSpend = 0;
  let activePulledCashout = 0;

  for (const ev of evals) {
    binderMarketValue += ev.condMarket * ev.qty;
    binderBestCashout += ev.bestCashoutUnit * ev.qty;
    if (ev.source === "pulled") {
      activePulledCashout += ev.bestCashoutUnit * ev.qty;
    } else {
      activeSinglesSpend += ev.totalPaid;
    }
  }

  let soldSinglesSpend = 0;
  let realizedSoldCash = 0;
  let soldPulledCash = 0;
  for (const s of state.soldLogs) {
    const net = Number(s.net_received_usd) || 0;
    realizedSoldCash += net;
    if (s.source === "pulled") {
      soldPulledCash += net;
    } else {
      soldSinglesSpend += Number(s.original_paid_usd) || 0;
    }
  }

  let packSpend = 0;
  for (const p of state.packLogs) {
    packSpend += Number(p.cost_usd) || 0;
  }

  const singlesSpend = activeSinglesSpend + soldSinglesSpend;
  const totalCashSpent = singlesSpend + packSpend;
  const trueCashoutPnL = (binderBestCashout + realizedSoldCash) - totalCashSpent;
  const marketValuePnL = (binderMarketValue + realizedSoldCash) - totalCashSpent;
  const pulledValue = activePulledCashout + soldPulledCash;
  const packRecoveryPct = packSpend > 0 ? (pulledValue / packSpend) * 100 : 0;

  return {
    singlesSpend,
    packSpend,
    totalCashSpent,
    realizedSoldCash,
    binderMarketValue,
    binderBestCashout,
    trueCashoutPnL,
    marketValuePnL,
    pulledValue,
    packRecoveryPct
  };
}

function renderSampleBanner() {
  const slot = document.getElementById("sample-banner-slot");
  if (state.isSample && !state.bannerDismissed) {
    slot.innerHTML = `
      <div class="sample-banner">
        <span>Viewing sample binder &amp; pack log &mdash; click Reset to start tracking your own.</span>
        <button type="button" class="dismiss-btn" id="dismiss-banner">Dismiss</button>
      </div>
    `;
    document.getElementById("dismiss-banner").addEventListener("click", () => {
      state.bannerDismissed = true;
      localStorage.setItem(SAMPLE_BANNER_KEY, "1");
      renderSampleBanner();
    });
  } else {
    slot.innerHTML = "";
  }
}

function renderKpis(evals) {
  const m = computePortfolioMetrics(evals);

  document.getElementById("kpi-spent-val").textContent = fmtUsd(m.totalCashSpent);
  document.getElementById("kpi-spent-sub").textContent = `Singles: ${fmtUsd(m.singlesSpend)} \u2022 Packs: ${fmtUsd(m.packSpend)}`;

  const keptPct = m.binderMarketValue > 0 ? (m.binderBestCashout / m.binderMarketValue) * 100 : 0;
  document.getElementById("kpi-binder-val").textContent = fmtUsd(m.binderMarketValue);
  document.getElementById("kpi-binder-sub").innerHTML =
    `Best Realistic Cashout: <strong>${fmtUsd(m.binderBestCashout)}</strong> (${keptPct.toFixed(0)}% kept)`;

  const pnlEl = document.getElementById("kpi-pnl-val");
  pnlEl.textContent = fmtUsd(m.trueCashoutPnL, true);
  pnlEl.className = `kpi-value num ${m.trueCashoutPnL >= 0 ? "green" : "red"}`;
  document.getElementById("kpi-pnl-sub").textContent =
    `Realized Cash Banked: ${fmtUsd(m.realizedSoldCash)} \u2022 App Market P&L: ${fmtUsd(m.marketValuePnL, true)}`;

  document.getElementById("kpi-pack-val").textContent = `${m.packRecoveryPct.toFixed(0)}%`;
  document.getElementById("kpi-pack-sub").textContent =
    m.packSpend > 0
      ? `${fmtUsd(m.pulledValue)} recovered of ${fmtUsd(m.packSpend)} spent`
      : "No pack spend logged yet";
  document.getElementById("kpi-pack-bar").style.width = `${Math.min(100, Math.max(0, m.packRecoveryPct)).toFixed(1)}%`;
}

function demandBadge(card) {
  if (card.demand_level === "High Demand") return `<span class="badge b-blue">High Demand</span>`;
  if (card.demand_level === "Steady Demand") return `<span class="badge">Steady Demand</span>`;
  if (card.demand_level === "Unpriced") return `<span class="badge b-amber">No API Price</span>`;
  return `<span class="badge">Steady Demand</span>`;
}

function marketStatusBadge(card) {
  const gap = card.low_vs_market_pct !== null && card.low_vs_market_pct !== undefined
    ? ` (${fmtPct(card.low_vs_market_pct, 1, true)})`
    : "";
  if (card.market_status === "Supply Squeeze") {
    return `<span class="badge b-amber">Supply Squeeze${gap}</span>`;
  }
  if (card.market_status === "Under-Market Lead") {
    return `<span class="badge b-green">Under-Market Lead${gap}</span>`;
  }
  return `<span class="badge">Fairly Priced</span>`;
}

function sourceBadge(ev) {
  if (ev.source === "pulled") return `<span class="badge b-purple">Pulled ($0 cost)</span>`;
  if (ev.source === "traded") return `<span class="badge b-blue">Traded &bull; ${fmtUsd(ev.totalPaid)} basis</span>`;
  return ev.totalPaid > 0
    ? `<span class="badge">Bought &bull; ${fmtUsd(ev.totalPaid)}</span>`
    : `<span class="badge">Bought Single</span>`;
}

function marketLinksHtml(card, includeEbay = true, extraStyle = "") {
  const styleAttr = extraStyle ? ` style="${esc(extraStyle)}"` : "";
  const ebayPart = includeEbay
    ? `<a href="${esc(ebaySoldUrl(card))}" target="_blank" rel="noopener noreferrer">Check eBay Sold &nearr;</a>`
    : "";
  return `<div class="market-links"${styleAttr}>
    <a href="${esc(tcgProductUrl(card))}" target="_blank" rel="noopener noreferrer">Check TCGplayer &nearr;</a>
    ${ebayPart}
  </div>`;
}

function refreshPackSessionSelect() {
  const sel = document.getElementById("add-pack-session");
  if (!sel) return;
  const current = sel.value;
  sel.innerHTML = `<option value="">No specific pack session</option>`;
  state.packLogs.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = p.id;
    opt.textContent = `${p.date} \u2022 ${p.set_name} (${p.product_note} \u2022 ${fmtUsd(p.cost_usd)})`;
    sel.appendChild(opt);
  });
  sel.value = current;
}

function renderOwnedCards(evals) {
  const container = document.getElementById("owned-grid");

  const visible = evals.filter((ev) => {
    if (state.binderFilter === "pulled") return ev.source === "pulled";
    if (state.binderFilter === "bought") return ev.source === "bought" || ev.source === "traded";
    return true;
  });

  if (!visible.length) {
    container.innerHTML = `<div class="empty-box">${
      evals.length
        ? "No cards match this filter."
        : "Your binder is empty. Click <strong>+ Add Card to Binder</strong> above to track cards and compare TCGplayer, eBay, and Vendor payouts."
    }</div>`;
    return;
  }

  container.innerHTML = `<div class="cards-grid">${visible
    .map((ev) => {
      const c = ev.card;
      const eid = esc(ev.entry.id);
      const art = c.image_url
        ? `<img src="${esc(c.image_url)}" alt="${esc(c.card_name)}" onerror="this.parentElement.innerHTML=FALLBACK_ART" />`
        : FALLBACK_ART;

      const tcgTotal = ev.tcgNetUnit * ev.qty;
      const ebayTotal = ev.ebayNetUnit * ev.qty;
      const vendorTotal = ev.vendorNetUnit * ev.qty;
      const marketTotal = ev.condMarket * ev.qty;

      const pctOfMkt = (net) => (marketTotal > 0 ? (net / marketTotal) * 100 : 0);
      const widthOf = (pct) => Math.min(100, Math.max(0, pct)).toFixed(1);
      const tcgPct = pctOfMkt(tcgTotal);
      const ebayPct = pctOfMkt(ebayTotal);
      const vendorPct = pctOfMkt(vendorTotal);

      const statusAlertHtml = c.market_status === "Under-Market Lead"
        ? `<div class="undercut-note">Sellers are undercutting Market online; check active listings before pricing.</div>`
        : "";

      let paidHtml = "";
      if (ev.source === "pulled") {
        const pack = state.packLogs.find((p) => p.id === ev.entry.pack_session_id);
        const packLabel = pack ? ` &bull; ${esc(pack.product_note)}` : "";
        paidHtml = `<div class="paid-summary">Pack Pull ($0 direct card cost${packLabel})</div>`;
      } else if (ev.hasPrice && ev.totalPaid > 0) {
        const bestCash = ev.bestCashoutUnit * ev.qty;
        const profit = bestCash - ev.totalPaid;
        const gainPct = (profit / ev.totalPaid) * 100;
        const cls = profit >= 0 ? "pos" : "neg";
        paidHtml = `
          <div class="paid-summary num">
            Paid ${fmtUsd(ev.totalPaid)} &rarr; Best Exit <strong>${fmtUsd(bestCash)}</strong> <span class="${cls}">(${fmtUsd(profit, true)} / ${fmtPct(gainPct, 0, true)})</span>
          </div>
        `;
      }

      const capNote = ev.tcgCapHit ? ` &bull; <strong class="pos">$75 Cap Active</strong>` : "";
      const needsManualPrice = c.tcg_market_usd === null || c.tcg_market_usd <= 0;
      const manualPriceBox = needsManualPrice
        ? `<div class="paid-summary" style="display:flex;align-items:center;gap:8px;justify-content:space-between;">
             <span>Enter US Market ($):</span>
             <input type="number" min="0" step="0.01" placeholder="e.g. 45.00" value="${ev.customMarket ?? ""}" data-custom-mkt="${eid}" style="width:110px;padding:4px 8px;font-size:0.8rem;" />
           </div>`
        : "";

      const barsHtml = ev.hasPrice
        ? `<div class="exit-bars num">
              <div class="bar-item">
                <div class="bar-head">
                  <span class="bar-name">TCGplayer${ev.isSqueeze ? " (Near Buy Now)" : ""}</span>
                  <span><strong>${fmtUsd(tcgTotal)}</strong> (${tcgPct.toFixed(1)}%) <span class="bar-meta">&minus;${fmtUsd(ev.tcgFeesTotal * ev.qty)} fees/ship${capNote}</span></span>
                </div>
                <div class="bar-track"><div class="bar-fill" style="width:${widthOf(tcgPct)}%;background:linear-gradient(90deg,#059669,#34d399);"></div></div>
              </div>

              <div class="bar-item">
                <div class="bar-head">
                  <span class="bar-name">eBay${ev.isSqueeze ? " (Near Buy Now)" : ""}</span>
                  <span><strong>${fmtUsd(ebayTotal)}</strong> (${ebayPct.toFixed(1)}%) <span class="bar-meta">&minus;${fmtUsd(ev.ebayFeesTotal * ev.qty)} fees/ship</span></span>
                </div>
                <div class="bar-track"><div class="bar-fill" style="width:${widthOf(ebayPct)}%;background:linear-gradient(90deg,#0284c7,#38bdf8);"></div></div>
              </div>

              <div class="bar-item">
                <div class="bar-head">
                  <span class="bar-name">Instant Vendor Cashout</span>
                  <span><strong>${fmtUsd(vendorTotal)}</strong> (${state.vendorPct}% of Market &bull; $0 fees)</span>
                </div>
                <div class="bar-track"><div class="bar-fill" style="width:${widthOf(vendorPct)}%;background:linear-gradient(90deg,#6366f1,#a78bfa);"></div></div>
              </div>
            </div>`
        : `<div class="empty-box" style="padding:12px;margin-bottom:10px;font-size:0.8rem;">Live US price not available yet. Check TCGplayer or eBay below and enter an estimate above.</div>`;

      return `
        <div class="exit-card">
          <div class="card-art">${art}</div>
          <div>
            <div class="card-top-row">
              <div>
                <h3 class="card-title">${esc(c.card_name)}${ev.qty > 1 ? ` <span class="badge">x${ev.qty}</span>` : ""}</h3>
                <div class="card-subtitle">${esc(c.set_name)} #${esc(c.local_id)} &bull; Market: <strong class="num">${ev.hasPrice ? fmtUsd(marketTotal) : "Not priced"}</strong></div>
              </div>
              <button type="button" class="remove-btn" data-remove="${eid}">Remove</button>
            </div>

            <div class="badge-row">
              ${sourceBadge(ev)}
              <span class="badge">${esc(ev.condition)}</span>
              ${marketStatusBadge(c)}
              ${demandBadge(c)}
            </div>

            ${statusAlertHtml}

            <div class="verdict-pill badge ${ev.verdictClass}">${ev.verdictText}</div>

            ${manualPriceBox}
            ${barsHtml}
            ${paidHtml}

            <div class="card-actions">
              <div class="inline-edits">
                <label>Qty: <input type="number" min="1" max="99" value="${ev.qty}" data-qty="${eid}" style="width:52px;" /></label>
                <select data-cond="${eid}">
                  <option value="Near Mint" ${ev.condition === "Near Mint" ? "selected" : ""}>Near Mint</option>
                  <option value="Lightly Played" ${ev.condition === "Lightly Played" ? "selected" : ""}>Lightly Played</option>
                  <option value="Moderately Played" ${ev.condition === "Moderately Played" ? "selected" : ""}>Moderately Played</option>
                </select>
              </div>
              <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                ${marketLinksHtml(c, true)}
                <button type="button" class="btn-sell" data-mark-sold="${eid}">Mark Sold</button>
              </div>
            </div>
          </div>
        </div>
      `;
    })
    .join("")}</div>`;

  container.querySelectorAll("[data-remove]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pushUndoSnapshot();
      const id = btn.getAttribute("data-remove");
      state.binder = state.binder.filter((b) => b.id !== id);
      state.isSample = false;
      saveState();
      renderAll();
    });
  });

  container.querySelectorAll("[data-qty]").forEach((inp) => {
    inp.addEventListener("change", () => {
      const id = inp.getAttribute("data-qty");
      const item = state.binder.find((b) => b.id === id);
      if (item) {
        pushUndoSnapshot();
        item.qty = Math.max(1, Number(inp.value) || 1);
        state.isSample = false;
        saveState();
        renderAll();
      }
    });
  });

  container.querySelectorAll("[data-cond]").forEach((sel) => {
    sel.addEventListener("change", () => {
      const id = sel.getAttribute("data-cond");
      const item = state.binder.find((b) => b.id === id);
      if (item) {
        pushUndoSnapshot();
        item.condition = sel.value;
        state.isSample = false;
        saveState();
        renderAll();
      }
    });
  });

  container.querySelectorAll("[data-custom-mkt]").forEach((inp) => {
    inp.addEventListener("change", () => {
      const id = inp.getAttribute("data-custom-mkt");
      const item = state.binder.find((b) => b.id === id);
      if (item) {
        pushUndoSnapshot();
        const val = inp.value.trim();
        item.custom_market = val !== "" && Number(val) > 0 ? Number(val) : null;
        state.isSample = false;
        saveState();
        renderAll();
      }
    });
  });

  container.querySelectorAll("[data-mark-sold]").forEach((btn) => {
    btn.addEventListener("click", () => {
      openSoldModal(btn.getAttribute("data-mark-sold"));
    });
  });
}

function renderHistoryDrawer() {
  const pCount = state.packLogs.length;
  const sCount = state.soldLogs.length;
  document.getElementById("history-summary-line").textContent =
    `${pCount} pack session${pCount === 1 ? "" : "s"} logged \u2022 ${sCount} sold card${sCount === 1 ? "" : "s"} recorded`;

  const packSlot = document.getElementById("pack-history-slot");
  if (!state.packLogs.length) {
    packSlot.innerHTML = `<div class="empty-box" style="padding:14px;">No pack purchases logged yet.</div>`;
  } else {
    packSlot.innerHTML = `
      <table>
        <thead><tr><th>Date</th><th>Set &amp; Product</th><th>Packs</th><th>Spent</th><th></th></tr></thead>
        <tbody>
          ${state.packLogs
            .map((p) => `
              <tr>
                <td class="num">${esc(p.date)}</td>
                <td><strong>${esc(p.product_note)}</strong><br/><span style="color:var(--text-light);font-size:0.74rem;">${esc(p.set_name)}</span></td>
                <td class="num">${Number(p.pack_count) || 0}</td>
                <td class="num"><strong>${fmtUsd(p.cost_usd)}</strong></td>
                <td><button type="button" class="remove-btn" data-del-pack="${esc(p.id)}">Delete</button></td>
              </tr>
            `)
            .join("")}
        </tbody>
      </table>
    `;
    packSlot.querySelectorAll("[data-del-pack]").forEach((btn) => {
      btn.addEventListener("click", () => {
        pushUndoSnapshot();
        const id = btn.getAttribute("data-del-pack");
        state.packLogs = state.packLogs.filter((p) => p.id !== id);
        state.isSample = false;
        saveState();
        renderAll();
      });
    });
  }

  const soldSlot = document.getElementById("sold-history-slot");
  if (!state.soldLogs.length) {
    soldSlot.innerHTML = `<div class="empty-box" style="padding:14px;">No sold cards logged yet. Click <strong>Mark Sold</strong> on any card in your binder to bank realized cash.</div>`;
  } else {
    soldSlot.innerHTML = `
      <table>
        <thead><tr><th>Date</th><th>Card</th><th>Channel</th><th>Net Cash</th><th></th></tr></thead>
        <tbody>
          ${state.soldLogs
            .map((s) => `
              <tr>
                <td class="num">${esc(s.date)}</td>
                <td><strong>${esc(s.card_name)}</strong>${s.qty > 1 ? ` x${s.qty}` : ""}<br/><span style="color:var(--text-light);font-size:0.74rem;">${esc(s.set_name)}</span></td>
                <td>${esc(s.channel)}</td>
                <td class="num pos">${fmtUsd(s.net_received_usd)}</td>
                <td>
                  <button type="button" class="btn-secondary" style="padding:3px 8px;font-size:0.72rem;" data-undo-sold="${esc(s.id)}">Undo</button>
                  <button type="button" class="remove-btn" data-del-sold="${esc(s.id)}">Delete</button>
                </td>
              </tr>
            `)
            .join("")}
        </tbody>
      </table>
    `;
    soldSlot.querySelectorAll("[data-del-sold]").forEach((btn) => {
      btn.addEventListener("click", () => {
        pushUndoSnapshot();
        const id = btn.getAttribute("data-del-sold");
        state.soldLogs = state.soldLogs.filter((s) => s.id !== id);
        state.isSample = false;
        saveState();
        renderAll();
      });
    });
    soldSlot.querySelectorAll("[data-undo-sold]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-undo-sold");
        const idx = state.soldLogs.findIndex((s) => s.id === id);
        if (idx >= 0) {
          pushUndoSnapshot();
          const s = state.soldLogs[idx];
          state.soldLogs.splice(idx, 1);
          if (CATALOG_MAP.has(s.card_id)) {
            state.binder.unshift({
              id: uid("card"),
              card_id: s.card_id,
              card_name: s.card_name,
              set_name: s.set_name,
              qty: Math.max(1, Number(s.qty) || 1),
              condition: "Near Mint",
              source: s.source || "bought",
              paid_usd: s.source === "pulled" ? 0 : (Number(s.original_paid_usd) || 0),
              pack_session_id: null,
              added_date: todayIso()
            });
          }
          state.isSample = false;
          saveState();
          renderAll();
        }
      });
    });
  }
}

function openSoldModal(entryId) {
  const ev = evaluateEntry(state.binder.find((b) => b.id === entryId));
  if (!ev) return;

  state.sellingEntryId = entryId;
  const qtyInput = document.getElementById("sold-qty");
  const chanSel = document.getElementById("sold-channel");
  const netInput = document.getElementById("sold-net");
  const dateInput = document.getElementById("sold-date");

  document.getElementById("sold-modal-subtitle").textContent =
    `${ev.card.card_name} (${ev.card.set_name} #${ev.card.local_id})`;
  qtyInput.max = String(ev.qty);
  qtyInput.value = String(ev.qty);
  chanSel.value = ev.bestChannel;
  dateInput.value = todayIso();

  const updateSuggestedNet = () => {
    const q = Math.min(ev.qty, Math.max(1, Number(qtyInput.value) || 1));
    let unitNet = ev.bestCashoutUnit;
    if (chanSel.value === "TCGplayer") unitNet = ev.tcgNetUnit;
    else if (chanSel.value === "eBay") unitNet = ev.ebayNetUnit;
    else if (chanSel.value === "Instant Vendor") unitNet = ev.vendorNetUnit;
    netInput.value = ev.hasPrice ? round2(unitNet * q).toFixed(2) : "0.00";
  };

  qtyInput.oninput = updateSuggestedNet;
  chanSel.onchange = updateSuggestedNet;
  updateSuggestedNet();

  document.getElementById("sold-modal").classList.add("open");
}

function renderAll() {
  const evals = state.binder.map(evaluateEntry).filter(Boolean);
  renderSampleBanner();
  renderKpis(evals);
  refreshPackSessionSelect();
  renderOwnedCards(evals);
  renderHistoryDrawer();
  const undoBtn = document.getElementById("btn-undo");
  if (undoBtn) {
    undoBtn.disabled = state.undoStack.length === 0;
    undoBtn.title = state.undoStack.length ? `Undo last change (${state.undoStack.length} available)` : "Nothing to undo";
  }
}

function setupAutocompleteAndFilters() {
  const input = document.getElementById("card-search");
  const list = document.getElementById("ac-list");
  const setSel = document.getElementById("search-set");
  const packSetSel = document.getElementById("pack-set");

  const setCounts = new Map();
  for (const c of CATALOG) {
    if (c.set_id) {
      const prev = setCounts.get(c.set_id) || { name: c.set_name, count: 0 };
      prev.count += 1;
      setCounts.set(c.set_id, prev);
    }
  }

  const sortedSets = [...setCounts.entries()].sort((a, b) => a[1].name.localeCompare(b[1].name));
  sortedSets.forEach(([sid, info]) => {
    const opt = document.createElement("option");
    opt.value = sid;
    opt.textContent = `${info.name} (${info.count})`;
    setSel.appendChild(opt);

    const optPack = document.createElement("option");
    optPack.value = info.name;
    optPack.textContent = info.name;
    packSetSel.appendChild(optPack);
  });

  let searchLimit = 100;

  function getFilteredMatches() {
    const rawQ = input.value.trim().toLowerCase();
    const normNumQ = rawQ.replace(/^#/, "").split("/")[0].trim();
    const selSet = setSel.value;

    const filtered = CATALOG.filter((c) => {
      if (selSet !== "ALL" && c.set_id !== selSet) return false;
      if (!rawQ) return true;
      const cname = String(c.card_name || "").toLowerCase();
      const sname = String(c.set_name || "").toLowerCase();
      const lid = String(c.local_id || "").toLowerCase();
      const rar = String(c.rarity || "").toLowerCase();
      return (
        cname.includes(rawQ) ||
        sname.includes(rawQ) ||
        (normNumQ !== "" && lid.includes(normNumQ)) ||
        rar.includes(rawQ)
      );
    });

    filtered.sort((a, b) => (b.tcg_market_usd ?? -1) - (a.tcg_market_usd ?? -1));

    return filtered;
  }

  function showMatches() {
    const allMatches = getFilteredMatches();
    const rawQ = input.value.trim();
    const effectiveLimit = rawQ && allMatches.length <= 300 ? allMatches.length : searchLimit;
    const matches = allMatches.slice(0, effectiveLimit);

    if (!matches.length) {
      list.innerHTML = `<div style="padding:10px 12px;font-size:0.84rem;color:var(--text-light);">No matching US cards for these filters.</div>`;
      list.style.display = "block";
      return;
    }

    const headerHtml = `<div style="position:sticky;top:0;padding:6px 12px;font-size:0.74rem;font-weight:600;color:var(--text-light);background:var(--surface-alt);border-bottom:1px solid var(--border);">Showing ${matches.length.toLocaleString()} of ${allMatches.length.toLocaleString()} matching cards</div>`;

    const rowsHtml = matches
      .map((c) => {
        const priceHtml = c.tcg_market_usd !== null
          ? `<div style="color:var(--green);">Mkt ${fmtUsd(c.tcg_market_usd)}</div><div style="font-size:0.72rem;color:var(--text-light);">Low ${c.tcg_low_usd ? fmtUsd(c.tcg_low_usd) : "--"}</div>`
          : `<span style="color:var(--text-light);font-weight:500;">No API price</span>`;
        return `
          <div class="ac-item" data-cid="${esc(c.card_id)}">
            ${c.image_url ? `<img class="ac-thumb" src="${esc(c.image_url)}" alt="" />` : `<div class="ac-thumb"></div>`}
            <div>
              <div class="ac-name">${esc(c.card_name)} <span style="color:var(--text-light);font-weight:500;">#${esc(c.local_id || "")}</span></div>
              <div class="ac-meta">${esc(c.set_name)} &bull; ${esc(c.rarity || "Standard")} &bull; ${esc(c.market_status || "")}</div>
            </div>
            <div class="ac-price num">${priceHtml}</div>
          </div>
        `;
      })
      .join("");

    const remaining = allMatches.length - matches.length;
    const footerHtml = remaining > 0
      ? `<div style="padding:8px 12px;text-align:center;background:var(--surface-alt);border-top:1px solid var(--border);display:flex;gap:8px;justify-content:center;">
           <button type="button" class="btn-secondary" id="ac-more">+ Show ${Math.min(100, remaining)} more</button>
           <button type="button" class="btn-secondary" id="ac-all">Show all ${allMatches.length.toLocaleString()}</button>
         </div>`
      : "";

    list.innerHTML = headerHtml + rowsHtml + footerHtml;
    list.style.display = "block";

    list.querySelectorAll(".ac-item").forEach((el) => {
      el.addEventListener("click", () => {
        const cid = el.getAttribute("data-cid");
        const chosen = CATALOG_MAP.get(cid);
        if (chosen) {
          state.selectedCatalogId = cid;
          input.value = `${chosen.card_name} (${chosen.set_name} #${chosen.local_id})`;
          list.style.display = "none";
        }
      });
    });

    const moreBtn = document.getElementById("ac-more");
    if (moreBtn) {
      moreBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        searchLimit += 100;
        showMatches();
      });
    }
    const allBtn = document.getElementById("ac-all");
    if (allBtn) {
      allBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        searchLimit = allMatches.length;
        showMatches();
      });
    }
  }

  input.addEventListener("input", () => {
    state.selectedCatalogId = null;
    searchLimit = 100;
    showMatches();
  });

  input.addEventListener("focus", () => {
    if (!state.selectedCatalogId) showMatches();
  });

  setSel.addEventListener("change", () => {
    state.selectedCatalogId = null;
    searchLimit = 100;
    showMatches();
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-col") && !e.target.closest(".search-filters")) {
      list.style.display = "none";
    }
  });

  window._firstSearchMatch = () => getFilteredMatches()[0] || null;
}

function setupControls() {
  // Global header controls
  const vendorCustom = document.getElementById("vendor-custom");
  const syncVendorPills = (pct) => {
    document.querySelectorAll("#ctrl-vendor .pill-btn").forEach((b) => {
      b.classList.toggle("active", Number(b.getAttribute("data-val")) === pct);
    });
  };

  document.querySelectorAll("#ctrl-vendor .pill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const val = Number(btn.getAttribute("data-val"));
      state.vendorPct = val;
      vendorCustom.value = String(val);
      syncVendorPills(val);
      renderAll();
    });
  });

  vendorCustom.addEventListener("input", () => {
    const raw = parseFloat(vendorCustom.value);
    if (Number.isNaN(raw)) return;
    state.vendorPct = Math.min(100, Math.max(1, raw));
    syncVendorPills(state.vendorPct);
    renderAll();
  });

  vendorCustom.addEventListener("blur", () => {
    vendorCustom.value = String(state.vendorPct);
  });

  // Binder Filter Pills
  document.querySelectorAll("#binder-filters .filter-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#binder-filters .filter-pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.binderFilter = btn.getAttribute("data-filter");
      renderOwnedCards(state.binder.map(evaluateEntry).filter(Boolean));
    });
  });

  // Quick-Add Drawers
  const btnCard = document.getElementById("toggle-add-card");
  const btnPack = document.getElementById("toggle-add-pack");
  const drawerCard = document.getElementById("drawer-add-card");
  const drawerPack = document.getElementById("drawer-add-pack");

  btnCard.addEventListener("click", () => {
    const opening = !drawerCard.classList.contains("open");
    drawerCard.classList.toggle("open", opening);
    drawerPack.classList.remove("open");
    btnCard.classList.toggle("active", opening);
    btnPack.classList.remove("active");
  });

  btnPack.addEventListener("click", () => {
    const opening = !drawerPack.classList.contains("open");
    drawerPack.classList.toggle("open", opening);
    drawerCard.classList.remove("open");
    btnPack.classList.toggle("active", opening);
    btnCard.classList.remove("active");
  });

  // Source change inside Add Card (No Double-Counting lock when Pulled)
  const sourceSel = document.getElementById("add-source");
  const paidInput = document.getElementById("add-paid");
  const packLinkRow = document.getElementById("pack-link-row");
  const syncSourcePaidLock = () => {
    const isPulled = sourceSel.value === "pulled";
    if (isPulled) {
      paidInput.value = "0.00";
      paidInput.disabled = true;
      packLinkRow.style.display = "grid";
    } else {
      paidInput.disabled = false;
      if (paidInput.value === "0.00") paidInput.value = "";
      packLinkRow.style.display = "none";
    }
  };
  sourceSel.addEventListener("change", syncSourcePaidLock);
  syncSourcePaidLock();

  // Add Card Form Submit
  document.getElementById("add-card-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const searchInput = document.getElementById("card-search");
    let cid = state.selectedCatalogId;
    if (!cid && window._firstSearchMatch) {
      const m = window._firstSearchMatch();
      if (m) cid = m.card_id;
    }
    if (!cid || !CATALOG_MAP.has(cid)) {
      alert("Select a US card from the search dropdown first.");
      return;
    }

    const chosen = CATALOG_MAP.get(cid);
    const source = sourceSel.value;
    const qty = Math.max(1, Number(document.getElementById("add-qty").value) || 1);
    const condition = document.getElementById("add-cond").value;
    const paidUsd = source === "pulled" ? 0 : Math.max(0, Number(paidInput.value) || 0);
    const packSessionId = source === "pulled" ? (document.getElementById("add-pack-session").value || null) : null;

    pushUndoSnapshot();
    state.isSample = false;
    state.binder.unshift({
      id: uid("card"),
      card_id: cid,
      card_name: chosen.card_name,
      set_name: chosen.set_name,
      qty,
      condition,
      source,
      paid_usd: round2(paidUsd),
      pack_session_id: packSessionId,
      added_date: todayIso()
    });
    saveState();

    searchInput.value = "";
    state.selectedCatalogId = null;
    document.getElementById("add-qty").value = "1";
    if (source !== "pulled") paidInput.value = "";
    renderAll();
  });

  // Log Pack Spend Submit
  document.getElementById("pack-date").value = todayIso();
  document.getElementById("add-pack-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const dateVal = document.getElementById("pack-date").value || todayIso();
    const setName = document.getElementById("pack-set").value || "Other / Mixed";
    const note = document.getElementById("pack-note").value.trim() || "Booster Packs";
    const count = Math.max(1, Number(document.getElementById("pack-count").value) || 1);
    const cost = Math.max(0, Number(document.getElementById("pack-cost").value) || 0);

    pushUndoSnapshot();
    state.isSample = false;
    state.packLogs.unshift({
      id: uid("pack"),
      date: dateVal,
      set_name: setName,
      product_note: note,
      pack_count: count,
      cost_usd: round2(cost)
    });
    saveState();

    document.getElementById("pack-note").value = "";
    document.getElementById("pack-cost").value = "";
    renderAll();
  });

  // History Drawer Toggle
  document.getElementById("toggle-history-btn").addEventListener("click", (e) => {
    state.historyOpen = !state.historyOpen;
    document.getElementById("history-drawer").style.display = state.historyOpen ? "block" : "none";
    e.target.textContent = state.historyOpen ? "Hide History Tables" : "Show History Tables";
  });

  // Mark Sold Modal Submit / Cancel
  const soldModal = document.getElementById("sold-modal");
  document.getElementById("sold-cancel").addEventListener("click", () => {
    soldModal.classList.remove("open");
    state.sellingEntryId = null;
  });

  soldModal.addEventListener("click", (e) => {
    if (e.target === soldModal) {
      soldModal.classList.remove("open");
      state.sellingEntryId = null;
    }
  });

  document.getElementById("sold-modal-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const idx = state.binder.findIndex((b) => b.id === state.sellingEntryId);
    if (idx < 0) return;

    const entry = state.binder[idx];
    const origQty = Math.max(1, Number(entry.qty) || 1);
    const sellQty = Math.min(origQty, Math.max(1, Number(document.getElementById("sold-qty").value) || 1));
    const channel = document.getElementById("sold-channel").value;
    const netReceived = Math.max(0, Number(document.getElementById("sold-net").value) || 0);
    const saleDate = document.getElementById("sold-date").value || todayIso();

    pushUndoSnapshot();
    const origPaid = entry.source === "pulled" ? 0 : Math.max(0, Number(entry.paid_usd) || 0);
    const soldPaidBasis = round2(origPaid * (sellQty / origQty));

    state.soldLogs.unshift({
      id: uid("sold"),
      date: saleDate,
      card_id: entry.card_id,
      card_name: entry.card_name || (CATALOG_MAP.get(entry.card_id)?.card_name ?? "Card"),
      set_name: entry.set_name || (CATALOG_MAP.get(entry.card_id)?.set_name ?? ""),
      qty: sellQty,
      source: entry.source || "bought",
      original_paid_usd: soldPaidBasis,
      channel,
      net_received_usd: round2(netReceived)
    });

    if (sellQty >= origQty) {
      state.binder.splice(idx, 1);
    } else {
      entry.qty = origQty - sellQty;
      entry.paid_usd = round2(Math.max(0, origPaid - soldPaidBasis));
    }

    state.isSample = false;
    soldModal.classList.remove("open");
    state.sellingEntryId = null;
    saveState();
    renderAll();
  });

  // Save & Export CSV, Import CSV, Undo, Reset
  function csvCell(val) {
    const s = String(val ?? "");
    return /[",\\r\\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  }

  function parseCsvRows(text) {
    const rows = [];
    let row = [];
    let field = "";
    let inQuotes = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (inQuotes) {
        if (ch === '"' && text[i + 1] === '"') {
          field += '"';
          i++;
        } else if (ch === '"') {
          inQuotes = false;
        } else {
          field += ch;
        }
      } else {
        if (ch === '"') {
          inQuotes = true;
        } else if (ch === ",") {
          row.push(field);
          field = "";
        } else if (ch === "\\r") {
          // ignore CR before LF
        } else if (ch === "\\n") {
          row.push(field);
          if (row.some((cell) => cell !== "")) rows.push(row);
          row = [];
          field = "";
        } else {
          field += ch;
        }
      }
    }
    row.push(field);
    if (row.some((cell) => cell !== "")) rows.push(row);
    return rows;
  }

  document.getElementById("btn-save-csv").addEventListener("click", (e) => {
    saveState();
    const cols = [
      "record_type", "id", "date", "card_id", "card_name", "set_name",
      "qty", "condition", "source", "paid_usd", "channel",
      "net_received_usd", "product_note", "pack_count", "pack_session_id", "custom_market"
    ];
    const lines = [cols.join(",")];

    for (const item of state.binder) {
      lines.push([
        "binder", item.id || uid("card"), item.added_date || todayIso(),
        item.card_id, item.card_name || "", item.set_name || "",
        item.qty ?? 1, item.condition || "Near Mint", item.source || "bought",
        item.source === "pulled" ? 0 : (item.paid_usd ?? 0),
        "", "", "", "", item.pack_session_id || "", item.custom_market ?? ""
      ].map(csvCell).join(","));
    }

    for (const p of state.packLogs) {
      lines.push([
        "pack", p.id || uid("pack"), p.date || todayIso(),
        "", "", p.set_name || "",
        "", "", "", p.cost_usd ?? 0,
        "", "", p.product_note || "", p.pack_count ?? 1, "", ""
      ].map(csvCell).join(","));
    }

    for (const s of state.soldLogs) {
      lines.push([
        "sold", s.id || uid("sold"), s.date || todayIso(),
        s.card_id || "", s.card_name || "", s.set_name || "",
        s.qty ?? 1, "", s.source || "bought",
        s.source === "pulled" ? 0 : (s.original_paid_usd ?? 0),
        s.channel || "Other", s.net_received_usd ?? 0, "", "", "", ""
      ].map(csvCell).join(","));
    }

    const blob = new Blob([lines.join("\\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `pokemon_portfolio_${todayIso()}.csv`;
    a.click();
    URL.revokeObjectURL(url);

    const btn = e.currentTarget;
    const origLabel = btn.textContent;
    btn.textContent = "Saved!";
    setTimeout(() => { btn.textContent = origLabel; }, 1400);
  });

  document.getElementById("btn-load-sample").addEventListener("click", () => {
    pushUndoSnapshot();
    const sample = buildSampleData();
    state.binder = sample.binder;
    state.packLogs = sample.packLogs;
    state.soldLogs = [];
    state.isSample = true;
    state.bannerDismissed = false;
    localStorage.removeItem(SAMPLE_BANNER_KEY);
    saveState();
    renderAll();
  });

  const importCsvInput = document.getElementById("import-csv-file");
  document.getElementById("btn-import-csv").addEventListener("click", () => importCsvInput.click());
  importCsvInput.addEventListener("change", () => {
    const file = importCsvInput.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const rows = parseCsvRows(String(reader.result || ""));
        if (rows.length < 2) {
          alert("This CSV file has no data rows to import.");
          importCsvInput.value = "";
          return;
        }
        const headers = rows[0].map((h) => h.trim().toLowerCase());
        const idxOf = (name) => headers.indexOf(name);
        const typeIdx = idxOf("record_type");

        const importedBinder = [];
        const importedPacks = [];
        const importedSold = [];

        for (let r = 1; r < rows.length; r++) {
          const cols = rows[r];
          const get = (name) => {
            const i = idxOf(name);
            return i >= 0 && i < cols.length ? cols[i].trim() : "";
          };
          const rtype = typeIdx >= 0 ? (get("record_type").toLowerCase() || "binder") : "binder";

          if (rtype === "pack") {
            importedPacks.push({
              id: get("id") || uid("pack"),
              date: get("date") || todayIso(),
              set_name: get("set_name") || "Other / Mixed",
              product_note: get("product_note") || "Booster Packs",
              pack_count: Math.max(1, Number(get("pack_count")) || 1),
              cost_usd: Math.max(0, round2(Number(get("paid_usd")) || 0))
            });
          } else if (rtype === "sold") {
            const rawSrc = get("source");
            const source = SOURCE_LABELS[rawSrc] ? rawSrc : "bought";
            importedSold.push({
              id: get("id") || uid("sold"),
              date: get("date") || todayIso(),
              card_id: get("card_id"),
              card_name: get("card_name") || "Card",
              set_name: get("set_name"),
              qty: Math.max(1, Number(get("qty")) || 1),
              source,
              original_paid_usd: source === "pulled" ? 0 : Math.max(0, round2(Number(get("paid_usd")) || 0)),
              channel: get("channel") || "Other",
              net_received_usd: Math.max(0, round2(Number(get("net_received_usd")) || 0))
            });
          } else {
            const resolved = resolveCatalogItem({
              card_id: get("card_id"),
              card_name: get("card_name"),
              set_name: get("set_name")
            });
            if (!resolved) continue;
            const rawSrc = get("source");
            const source = SOURCE_LABELS[rawSrc] ? rawSrc : "bought";
            const cond = get("condition");
            const cmRaw = get("custom_market");
            importedBinder.push({
              id: get("id") || uid("card"),
              card_id: resolved.card_id,
              card_name: get("card_name") || CATALOG_MAP.get(resolved.card_id)?.card_name || "",
              set_name: get("set_name") || CATALOG_MAP.get(resolved.card_id)?.set_name || "",
              qty: Math.max(1, Number(get("qty")) || 1),
              condition: COND_MULT[cond] ? cond : "Near Mint",
              source,
              paid_usd: source === "pulled" ? 0 : Math.max(0, round2(Number(get("paid_usd")) || 0)),
              pack_session_id: get("pack_session_id") || null,
              custom_market: cmRaw !== "" && Number(cmRaw) > 0 ? Number(cmRaw) : null,
              added_date: get("date") || todayIso()
            });
          }
        }

        if (!importedBinder.length && !importedPacks.length && !importedSold.length) {
          alert("No matching cards or pack records found in that CSV.");
          importCsvInput.value = "";
          return;
        }

        pushUndoSnapshot();
        state.binder = importedBinder;
        state.packLogs = importedPacks;
        state.soldLogs = importedSold;
        state.isSample = false;
        saveState();
        renderAll();
      } catch (_) {
        alert("Could not parse that CSV file.");
      }
      importCsvInput.value = "";
    };
    reader.readAsText(file);
  });

  document.getElementById("btn-undo").addEventListener("click", undoLastAction);

  document.getElementById("btn-reset-all").addEventListener("click", () => {
    pushUndoSnapshot();
    state.binder = [];
    state.packLogs = [];
    state.soldLogs = [];
    state.isSample = false;
    state.bannerDismissed = true;
    saveState();
    renderAll();
  });
}

function init() {
  const first = CATALOG[0] || {};
  document.getElementById("meta-date").textContent = first.fetched_at || "Unknown";
  document.getElementById("meta-count").textContent = CATALOG.length.toLocaleString();

  loadState();
  setupAutocompleteAndFilters();
  setupControls();
  renderAll();
}

init();
</script>
</body>
</html>
"""


def build_dashboard() -> Path:
    """Read us_card_catalog.csv and emit a self-contained HTML dashboard."""
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Missing {INPUT_FILE}. Run scripts/1_fetch_data.py first."
        )

    df = pd.read_csv(INPUT_FILE, dtype={"local_id": str, "set_id": str, "card_id": str})
    for text_col in (
        "card_name",
        "local_id",
        "set_id",
        "set_name",
        "rarity",
        "variant",
        "image_url",
        "product_url",
        "market_status",
        "trend_label",
        "demand_level",
    ):
        if text_col in df.columns:
            df[text_col] = df[text_col].fillna("")
    records = _clean_records(df)
    safe_json = json.dumps(records, ensure_ascii=True).replace("</", "<\\/")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", safe_json)
    OUTPUT_FILE.write_text(html, encoding="utf-8")
    return OUTPUT_FILE


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the self-contained US Pokemon Collection P&L & Best Exit Dashboard."
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Generate the HTML file without opening a browser tab.",
    )
    args = parser.parse_args()

    out_path = build_dashboard()
    print(f"Dashboard generated: {out_path} ({out_path.stat().st_size:,} bytes)")
    if not args.no_open:
        try:
            webbrowser.open(out_path.resolve().as_uri())
        except Exception as exc:
            print(f"Could not auto-open browser ({exc}). Open {out_path} manually.")


if __name__ == "__main__":
    main()
