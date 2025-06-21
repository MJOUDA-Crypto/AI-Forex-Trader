import os
import sys
import argparse
from datetime import datetime
import subprocess
import shutil
import json

# --- CONFIG ---
DATA_SCRIPT = "data/mt5_feature_engineering.py"
TRAIN_SCRIPT = "models/train_model.py"
BACKTEST_SCRIPT = "models/backtest_model.py"
MODE_FILE = "config/mode.json"
TEST_CONFIG_FILE = "config/test_config.json"

# --- DETECT MODE ---
def detect_mode():
    if os.path.exists(MODE_FILE):
        with open(MODE_FILE, 'r') as f:
            mode_config = json.load(f)
        return mode_config.get("mode", "live").lower()
    return "live"

# --- AUTO-DETECT IF RUNNING UNDER STRATEGY TESTER ---
def is_strategy_test():
    return os.getenv("MT5_STRATEGY_TEST") == "1"

def set_mode_from_environment():
    mode = "test" if is_strategy_test() else "live"
    os.makedirs(os.path.dirname(MODE_FILE), exist_ok=True)
    with open(MODE_FILE, 'w') as f:
        json.dump({"mode": mode}, f)
    return mode

# --- INIT MODE ---
MODE = set_mode_from_environment()

# --- FALLBACK ARGUMENT PARSING ---
def get_args():
    parser = argparse.ArgumentParser(description="Run full AI pipeline for Forex symbol")
    parser.add_argument("--symbol", type=str, help="Symbol to process (e.g. EURUSD)")
    parser.add_argument("--timeframe", type=str, default="M15", help="Timeframe (default: M15)")
    parser.add_argument("--from_date", type=str, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--to_date", type=str, help="End date (YYYY-MM-DD)")
    args = parser.parse_args()

    # Load from config if missing
    if not args.symbol or not args.from_date or not args.to_date:
        if os.path.exists(TEST_CONFIG_FILE):
            with open(TEST_CONFIG_FILE, 'r') as f:
                test_config = json.load(f)
            args.symbol = args.symbol or test_config.get("symbol")
            args.timeframe = args.timeframe or test_config.get("timeframe", "M15")
            args.from_date = args.from_date or test_config.get("from_date")
            args.to_date = args.to_date or test_config.get("to_date")
        else:
            print("[!] Missing required arguments and no fallback test_config.json found.")
            sys.exit(1)
    return args

args = get_args()
symbol = args.symbol.upper()
timeframe = args.timeframe.upper()
start_date = args.from_date
end_date = args.to_date

safe_name = f"{timeframe}_{symbol}_{start_date}_to_{end_date}"
parquet_path = f"data/{safe_name}.parquet"

# --- STEP 1: FETCH DATA FROM MT5 ---
def fetch_mt5_data():
    fetcher_script = f"""
from datetime import datetime
import MetaTrader5 as mt5
import pandas as pd

mt5.initialize()
from_dt = datetime.strptime(\"{start_date}\", \"%Y-%m-%d\")
to_dt = datetime.strptime(\"{end_date}\", \"%Y-%m-%d\")
data = mt5.copy_rates_range(\"{symbol}\", mt5.TIMEFRAME_{timeframe}, from_dt, to_dt)
mt5.shutdown()

if data is None:
    raise RuntimeError(\"[!] No data returned from MT5.\")

import os
import pyarrow as pa
import pyarrow.parquet as pq
import pandas as pd
import numpy as np
df = pd.DataFrame(data)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.set_index('time', inplace=True)
df.to_parquet(\"{parquet_path}\")
print(\"[✓] Saved MT5 historical data to {parquet_path}\")
    """
    temp_path = "temp_fetch_mt5.py"
    with open(temp_path, "w", encoding="utf-8") as f:  # Added encoding="utf-8"
        f.write(fetcher_script)
    subprocess.run([sys.executable, temp_path])
    os.remove(temp_path)

# --- STEP 2: FEATURE ENGINEERING ---
def run_feature_engineering():
    subprocess.run([sys.executable, DATA_SCRIPT, "--input", parquet_path])

# --- STEP 3: TRAIN / BACKTEST / EVAL ---
def run_model_training():
    if MODE != "test":
        subprocess.run([sys.executable, TRAIN_SCRIPT, "--input", parquet_path])
    else:
        print("[~] Skipping training in test mode")

def run_backtesting():
    subprocess.run([sys.executable, BACKTEST_SCRIPT, "--data", parquet_path])

# --- MAIN EXECUTION ---
if __name__ == '__main__':
    print(f"[+] Running full pipeline for {symbol} {timeframe} from {start_date} to {end_date} | MODE: {MODE}")
    fetch_mt5_data()
    run_feature_engineering()
    run_model_training()
    run_backtesting()
    print("[✓] Pipeline complete.")
