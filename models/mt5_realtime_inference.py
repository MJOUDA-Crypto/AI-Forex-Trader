# File: C:/AI-Forex-Trader/models/mt5_realtime_inference.py

import time
import os
import sys
import joblib
import json
import pandas as pd
import traceback
from datetime import datetime
from sklearn.exceptions import NotFittedError

# --- CONFIG ---
DATA_PATH = "C:/AI-Forex-Trader/data/M15_EURUSD.parquet"
MODEL_DIR = "C:/AI-Forex-Trader/model"
SUMMARY_JSON = "C:/AI-Forex-Trader/logs/model_summary.json"
SIGNAL_FILE = "C:/AI-Forex-Trader/logs/latest_signal.json"
FEATURE_COLUMNS = [
    'open', 'high', 'low', 'close', 'tick_volume',
    'returns', 'sma_20', 'sma_50', 'rsi_14', 'atr_14',
    'volatility_20', 'range', 'range_avg',
    'body_size', 'upper_wick', 'lower_wick',
    'momentum', 'trend_strength', 'hour', 'day_of_week'
]

SLEEP_MINUTES = 15

# --- REALTIME LOOP ---
def run_inference_loop():
    print("[📡] Starting MT5 real-time inference loop...")
    while True:
        try:
            print("[+] Reloading model and data...")
            if not os.path.exists(SUMMARY_JSON):
                raise FileNotFoundError("Model summary JSON not found.")
            summary = json.load(open(SUMMARY_JSON))
            best_model = summary['best_model']
            model_file = [f for f in os.listdir(MODEL_DIR) if best_model in f][-1]
            model_path = os.path.join(MODEL_DIR, model_file)
            model = joblib.load(model_path)

            df = pd.read_parquet(DATA_PATH)
            X = df[FEATURE_COLUMNS].copy()
            y_pred = model.predict(X)
            latest_signal = int(y_pred[-1])
            latest_time = str(df.index[-1])

            signal_data = {
                "datetime": latest_time,
                "signal": latest_signal
            }
            with open(SIGNAL_FILE, 'w') as f:
                json.dump(signal_data, f, indent=2)

            print(f"[✓] Signal {latest_signal} exported at {latest_time} -> {SIGNAL_FILE}")

        except NotFittedError:
            print("[!] Model is not fitted. Please retrain.")
        except Exception as e:
            print("[!] Error during inference:")
            traceback.print_exc()

        print(f"[⏳] Sleeping for {SLEEP_MINUTES} minutes...")
        time.sleep(SLEEP_MINUTES * 60)

# --- MAIN ---
if __name__ == '__main__':
    run_inference_loop()
