import os
import sys
import json
import subprocess
import shutil

# --- CONFIG --- 
DATA_SCRIPT = "data/mt5_feature_engineering.py"
TRAIN_SCRIPT = "models/train_model.py"
BACKTEST_SCRIPT = "models/backtest_model.py"
MODE_FILE = "config/mode.json"
TEST_CONFIG_FILE = "config/test_config.json"
LOGS_DIR = "logs"
SYMBOL = "EURUSD"  # Default symbol, can be changed later
TIMEFRAME = "M15"  # Default timeframe
START_DATE = "2023-01-01"
END_DATE = "2023-12-31"

# --- CHECK AND PREPARE CONFIG FILE FOR TEST MODE ---
def prepare_test_config():
    if not os.path.exists(TEST_CONFIG_FILE):
        print("[!] test_config.json not found, creating default test config.")
        config = {
            "symbol": SYMBOL,
            "timeframe": TIMEFRAME,
            "from_date": START_DATE,
            "to_date": END_DATE
        }
        with open(TEST_CONFIG_FILE, 'w') as f:
            json.dump(config, f)
        print("[✓] Created test_config.json")
    else:
        print("[✓] test_config.json found")

# --- CHECK IF THE MODE IS LIVE OR TEST ---
def set_mode():
    if os.path.exists(MODE_FILE):
        with open(MODE_FILE, 'r') as f:
            mode_config = json.load(f)
        return mode_config.get("mode", "live").lower()
    else:
        # Set default mode to "live" if mode file does not exist
        return "live"

# --- AUTO-DETECT STRATEGY TEST MODE ---
def is_strategy_test():
    return os.getenv("MT5_STRATEGY_TEST") == "1"

# --- MAIN PIPELINE ---
def run_pipeline():
    print(f"[+] Running AI Pipeline in {set_mode()} mode")

    if set_mode() == "test":
        print("[~] Running in Test Mode: Skipping Model Training and Running Backtest")
        # Run only backtesting
        subprocess.run([sys.executable, BACKTEST_SCRIPT])
    else:
        print("[~] Running in Live Mode")
        # Full pipeline: fetch data, train model, run backtest
        subprocess.run([sys.executable, DATA_SCRIPT])
        subprocess.run([sys.executable, TRAIN_SCRIPT])
        subprocess.run([sys.executable, BACKTEST_SCRIPT])

# --- SYSTEM CHECK AND START ---
def system_check_and_start():
    print("[+] Starting System Check...")

    # Prepare config for testing if missing
    prepare_test_config()

    # Check if the system is in Strategy Tester or Live Mode
    if is_strategy_test():
        print("[✓] Strategy Tester Mode detected")
    else:
        print("[✓] Live Mode detected")
    
    # Run the pipeline
    run_pipeline()

# --- MAIN EXECUTION ---
if __name__ == '__main__':
    system_check_and_start()
