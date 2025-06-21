# File: C:/AI-Forex-Trader/models/backtest_model.py

import os
import sys
import subprocess
import importlib.util
import traceback
import json
import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report

# --- AUTO-INSTALL DEPENDENCIES ---
def ensure_dependencies():
    packages = ['pandas', 'numpy', 'joblib', 'matplotlib', 'sklearn', 'pyarrow']
    for pkg in packages:
        if importlib.util.find_spec(pkg) is None:
            print(f"[+] Installing {pkg}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
        else:
            print(f"[✓] {pkg} is ready.")

ensure_dependencies()

# --- CONFIG ---
DATA_PATH = "C:/AI-Forex-Trader/data/M15_EURUSD.parquet"
MODEL_DIR = "C:/AI-Forex-Trader/model"
LOG_DIR = "C:/AI-Forex-Trader/logs"
SUMMARY_JSON = os.path.join(LOG_DIR, "model_summary.json")
SIGNAL_FILE = os.path.join(LOG_DIR, "latest_signal.json")
MISCLASS_FILE = os.path.join(LOG_DIR, "misclassifications.csv")
PLOT_FILE = os.path.join(LOG_DIR, "pred_vs_actual.png")
TRADE_LOG_FILE = os.path.join(LOG_DIR, "strategy_trades.csv")

TP_PCT = 0.02
SL_PCT = 0.01
MAX_HOLD = 5

os.makedirs(LOG_DIR, exist_ok=True)

FEATURE_COLUMNS = [
    'open', 'high', 'low', 'close', 'tick_volume',
    'returns', 'sma_20', 'sma_50', 'rsi_14', 'atr_14',
    'volatility_20', 'range', 'range_avg',
    'body_size', 'upper_wick', 'lower_wick',
    'momentum', 'trend_strength',
    'hour', 'day_of_week'
]

# --- STRATEGY SIMULATOR ---
def simulate_strategy_sl_tp(df, y_pred):
    df = df.copy()
    df['signal'] = y_pred
    trades, equity = [], [1.0]

    for i in range(len(df)):
        if df.iloc[i]['signal'] != 1:
            equity.append(equity[-1])
            continue

        entry_price = df.iloc[i]['open']
        entry_time = str(df.index[i])
        tp_price = entry_price * (1 + TP_PCT)
        sl_price = entry_price * (1 - SL_PCT)
        outcome = 0.0

        for j in range(1, MAX_HOLD + 1):
            if i + j >= len(df): break
            high, low = df.iloc[i + j]['high'], df.iloc[i + j]['low']
            if high >= tp_price:
                outcome = TP_PCT
                break
            elif low <= sl_price:
                outcome = -SL_PCT
                break

        if outcome == 0.0:
            exit_price = df.iloc[min(i + MAX_HOLD, len(df) - 1)]['open']
            outcome = (exit_price - entry_price) / entry_price

        trades.append({"datetime": entry_time, "entry_price": entry_price, "return": outcome})
        equity.append(equity[-1] * (1 + outcome))

    return pd.DataFrame(trades), pd.Series(equity[1:], name="equity_curve")

# --- STRATEGY METRICS ---
def evaluate_strategy(trades, equity_curve):
    total_return = equity_curve.iloc[-1] - 1
    win_rate = (trades['return'] > 0).mean()
    sharpe = trades['return'].mean() / (trades['return'].std() + 1e-6) * np.sqrt(252)
    print("\n📈 Strategy Performance:")
    print(f"  Total Return:   {total_return:.2%}")
    print(f"  Win Rate:       {win_rate:.2%}")
    print(f"  Sharpe Ratio:   {sharpe:.2f}")
    print(f"  Trades Executed:{len(trades)}")
    equity_curve.plot(title="Equity Curve (With SL/TP)", figsize=(10, 4))
    plt.grid(True)
    plt.tight_layout()
    plt.show()

# --- MAIN ---
try:
    print("[+] Loading model summary and data...")
    summary = json.load(open(SUMMARY_JSON))
    best_name = summary['best_model']
    best_file = [f for f in os.listdir(MODEL_DIR) if best_name in f][-1]
    model = joblib.load(os.path.join(MODEL_DIR, best_file))
    df = pd.read_parquet(DATA_PATH)

    print("[+] Preparing features...")
    X = df[FEATURE_COLUMNS].copy()
    y_true = df['future_direction']
    y_pred = model.predict(X)

    print("[+] Classification Report:")
    print(classification_report(y_true, y_pred))

    misclassified = df[y_pred != y_true].copy()
    misclassified['predicted'] = y_pred[y_pred != y_true]
    misclassified.to_csv(MISCLASS_FILE, index=False)
    print(f"[✓] Misclassifications saved to {MISCLASS_FILE}")

    plt.figure(figsize=(10, 5))
    plt.plot(y_true.reset_index(drop=True), label='Actual', alpha=0.7)
    plt.plot(pd.Series(y_pred), label='Predicted', alpha=0.7)
    plt.title("Predicted vs Actual Direction")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_FILE)
    print(f"[✓] Prediction plot saved to {PLOT_FILE}")

    trades, equity = simulate_strategy_sl_tp(df, y_pred)
    evaluate_strategy(trades, equity)
    trades.to_csv(TRADE_LOG_FILE, index=False)
    print(f"[✓] Trade log saved to {TRADE_LOG_FILE}")

    signal_data = {
        "datetime": str(df.index[-1]),
        "signal": int(y_pred[-1])
    }
    with open(SIGNAL_FILE, 'w') as f:
        json.dump(signal_data, f, indent=2)
    print(f"[✓] Latest signal exported to: {SIGNAL_FILE}")

except Exception:
    print("[!] Exception occurred:")
    traceback.print_exc()
