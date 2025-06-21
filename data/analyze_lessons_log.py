# Analyze Lessons Learned Log
# -----------------------------
# This script analyzes the LessonsLog_*.csv output from your EA.
# It performs descriptive analysis and generates visual charts for trade quality, profit, and signal behavior.
# -----------------------------

# --- Environment Check and Setup ---
try:
    import pandas as pd
    import matplotlib.pyplot as plt
    import seaborn as sns
except ImportError:
    import os
    os.system('pip install pandas matplotlib seaborn')
    import pandas as pd
    import matplotlib.pyplot as plt
    import seaborn as sns

import glob

# --- Find Latest Lessons Log File ---
log_files = sorted(glob.glob("LessonsLog_*.csv"), reverse=True)
if not log_files:
    print("Error: No LessonsLog_*.csv files found in the current directory.")
    exit(1)

file_path = log_files[0]
print(f"Analyzing latest file: {file_path}")

# --- Load CSV File ---
try:
    df = pd.read_csv(file_path)
except Exception as e:
    print(f"Error loading file: {e}")
    exit(1)

# --- Data Preprocessing ---
if 'Time' in df.columns:
    df['Time'] = pd.to_datetime(df['Time'], errors='coerce')
    df.dropna(subset=['Time'], inplace=True)
    df.set_index('Time', inplace=True)

# Fill empty optional columns
optional_fields = ['Anomaly', 'Lifecycle', 'NewsTag']
for field in optional_fields:
    if field in df.columns:
        df[field].fillna('None', inplace=True)

# --- Summary Statistics ---
print("\n--- Summary Statistics ---")
print(df.describe(include='all'))

# --- Profit by Signal ---
print("\n--- Profit by Signal ---")
if 'Signal' in df.columns:
    print(df.groupby('Signal')['Profit'].describe())

# --- Average Profit by Session ---
if 'Session' in df.columns:
    session_perf = df.groupby('Session')['Profit'].mean().sort_values(ascending=False)
    print("\n--- Average Profit by Session ---")
    print(session_perf)

# --- Anomaly Frequency ---
if 'Anomaly' in df.columns:
    print("\n--- Anomaly Count ---")
    print(df['Anomaly'].value_counts())

# --- SHAP Influence Histogram ---
if 'SHAP' in df.columns:
    plt.figure(figsize=(8, 4))
    sns.histplot(df['SHAP'], bins=50, kde=True)
    plt.title("Distribution of SHAP Values")
    plt.xlabel("SHAP Influence Score")
    plt.tight_layout()
    plt.savefig("shap_distribution.png")
    plt.close()

# --- Trade Quality Score Distribution ---
if 'Score' in df.columns:
    plt.figure(figsize=(8, 4))
    sns.histplot(df['Score'], bins=20, kde=True)
    plt.title("Trade Quality Score Distribution")
    plt.xlabel("Score (0-100)")
    plt.tight_layout()
    plt.savefig("score_distribution.png")
    plt.close()

# --- Time Series Cumulative Profit ---
if 'Profit' in df.columns:
    df['Profit'].cumsum().plot(figsize=(10, 4), title="Cumulative Profit Over Time")
    plt.ylabel("Cumulative Profit")
    plt.tight_layout()
    plt.savefig("cumulative_profit.png")
    plt.close()

print("\n--- Charts saved: shap_distribution.png, score_distribution.png, cumulative_profit.png")
