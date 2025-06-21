# -*- coding: utf-8 -*-
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

# Initialize MetaTrader 5
if not mt5.initialize():
    raise RuntimeError("MT5 initialization failed")

# Define symbol and timeframe
symbol = "EURUSD"
timeframe = mt5.TIMEFRAME_M5
num_bars = 5000

# Request bars
rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, num_bars)
mt5.shutdown()

# Convert to DataFrame
df = pd.DataFrame(rates)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.rename(columns={'tick_volume': 'volume'}, inplace=True)

# Save to CSV
output_path = "C:/AI-Forex-Trader/data/raw/EURUSD_raw.csv"
df.to_csv(output_path, index=False)
print(f"✅ EURUSD data saved to: {output_path}")
