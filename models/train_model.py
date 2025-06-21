# File: C:/AI-Forex-Trader/model/train_model.py

import os
import logging
import json
import joblib
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime

# --- Dependency check ---
import importlib.util
import subprocess
import sys

def ensure_package(pkg_name):
    if importlib.util.find_spec(pkg_name) is None:
        print(f"[+] Installing missing package: {pkg_name}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg_name])

for pkg in ['xgboost', 'lightgbm', 'shap', 'catboost']:
    ensure_package(pkg)

import xgboost as xgb
import lightgbm as lgb
import shap
from catboost import CatBoostClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression

# --- CONFIG ---
DATA_PATH = "C:/AI-Forex-Trader/data/M15_EURUSD.parquet"
MODEL_DIR = "C:/AI-Forex-Trader/model"
LOG_PATH = "C:/AI-Forex-Trader/logs/train_log.txt"
HELP_REQUEST_PATH = "C:/AI-Forex-Trader/logs/help_request.json"
SHAP_PNG_PATH = "C:/AI-Forex-Trader/logs/shap_summary.png"
SUMMARY_JSON_PATH = "C:/AI-Forex-Trader/logs/model_summary.json"

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logging.basicConfig(filename=LOG_PATH, level=logging.INFO, format='%(asctime)s - %(message)s')

print("[+] Loading data...")
logging.info("Loading dataset from parquet")
df = pd.read_parquet(DATA_PATH)

# --- FEATURE SELECTION ---
print("[+] Preparing features and target...")
FEATURE_COLUMNS = [
    'open', 'high', 'low', 'close', 'tick_volume',
    'returns', 'sma_20', 'sma_50', 'rsi_14', 'atr_14',
    'volatility_20', 'range', 'range_avg',
    'body_size', 'upper_wick', 'lower_wick',
    'momentum', 'trend_strength',
    'hour', 'day_of_week'
]
X = df[FEATURE_COLUMNS]
y = df['future_direction']

# --- TRAIN / TEST SPLIT ---
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# --- DEFINE CANDIDATE MODELS ---
models = {
    "xgboost": xgb.XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.01,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric='logloss'
    ),
    "random_forest": RandomForestClassifier(
        n_estimators=200, 
        max_depth=10,
        min_samples_split=20,
        random_state=42
    ),
    "lightgbm": lgb.LGBMClassifier(
        n_estimators=200,
        num_leaves=32,
        learning_rate=0.01,
        feature_fraction=0.8
    ),
    "catboost": CatBoostClassifier(
        iterations=200,
        depth=6,
        learning_rate=0.01,
        verbose=0
    )
}
ensemble = VotingClassifier(estimators=[
    ('xgb', models['xgboost']),
    ('rf', models['random_forest']),
    ('lgbm', models['lightgbm'])
], voting='soft')
models['ensemble'] = ensemble

results = {}

# --- TRAIN AND EVALUATE EACH MODEL ---
for name, model in models.items():
    print(f"[+] Training model: {name}")
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    returns = np.where(y_pred == y_test, 1, -1)
    sharpe = np.mean(returns) / (np.std(returns) + 1e-6)
    results[name] = {"model": model, "accuracy": acc, "sharpe": sharpe}
    print(f" - Accuracy: {acc:.4f}, Sharpe Ratio: {sharpe:.2f}")

# --- SELECT BEST MODEL ---
best_model_name = max(results, key=lambda k: results[k]['sharpe'])
best_model = results[best_model_name]['model']
acc = results[best_model_name]['accuracy']
sharpe = results[best_model_name]['sharpe']

# --- SAVE BEST MODEL ---
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
model_path = os.path.join(MODEL_DIR, f"best_model_{best_model_name}_{timestamp}.pkl")
joblib.dump(best_model, model_path)
print(f"[✓] Best model ({best_model_name}) saved to: {model_path}")
logging.info(f"Best model ({best_model_name}) accuracy={acc:.4f}, sharpe={sharpe:.2f}")

# --- SAVE MODEL SUMMARY ---
summary = {
    name: {"accuracy": round(r['accuracy'], 4), "sharpe_ratio": round(r['sharpe'], 2)}
    for name, r in results.items()
}
summary["best_model"] = best_model_name
with open(SUMMARY_JSON_PATH, 'w') as f:
    json.dump(summary, f, indent=2)
print(f"[✓] Model summary saved to: {SUMMARY_JSON_PATH}")

# --- WATCHDOG: PERFORMANCE CHECK ---
if acc < 0.70 or sharpe < 1.0:
    help_message = {
        "issue": "Performance degradation detected.",
        "accuracy": round(acc, 4),
        "sharpe_ratio": round(sharpe, 2),
        "recommendation": "Consider reviewing recent data or retraining with more samples.",
        "next_steps": [
            "1. Check MT5 connection and data freshness",
            "2. Expand dataset size or time range",
            "3. Run SHAP to understand model feature drift"
        ]
    }
    with open(HELP_REQUEST_PATH, 'w') as f:
        json.dump(help_message, f, indent=2)
    print(f"[!] Help request saved to: {HELP_REQUEST_PATH}")
    logging.warning("Help request triggered due to low performance.")

# --- SHAP EXPLAINABILITY ---
print("[+] Generating SHAP explanations...")
explainer = shap.Explainer(best_model, X_train)
shap_values = explainer(X_test[:100])

shap.summary_plot(shap_values, X_test[:100], plot_type="bar", show=False)
plt.tight_layout()
plt.savefig(SHAP_PNG_PATH)
print(f"[✓] SHAP summary plot saved to: {SHAP_PNG_PATH}")
logging.info("SHAP feature importance saved.")
