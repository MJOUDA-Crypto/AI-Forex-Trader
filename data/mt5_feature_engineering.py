# -*- coding: utf-8 -*-
import os
import pandas as pd
import numpy as np
import pyarrow.parquet as pq
import pyarrow as pa
from datetime import datetime
import MetaTrader5 as mt5

# --- CONFIG ---
BASE_PATH = r"C:\AI-Forex-Trader\data"
OUTPUT_PARQUET = os.path.join(BASE_PATH, "M15_EURUSD.parquet")
SYMBOL = "EURUSD"
TIMEFRAME = mt5.TIMEFRAME_M15
BARS = 20000  # Fetch as much as available (MT5 limit: ~100K)

# --- INIT ---
os.makedirs(BASE_PATH, exist_ok=True)
if not mt5.initialize():
    raise RuntimeError("MT5 initialize() failed. Ensure terminal is open.")

# --- FETCH ---
rates = mt5.copy_rates_from_pos(SYMBOL, TIMEFRAME, 0, BARS)
mt5.shutdown()

if rates is None or len(rates) == 0:
    raise ValueError("No data returned from MT5. Check symbol and connection.")

# --- STRUCTURE ---
df = pd.DataFrame(rates)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.set_index('time', inplace=True)

# --- ADDITIONAL FIELDS ---
df['returns'] = df['close'].pct_change()
df['sma_20'] = df['close'].rolling(window=20).mean()
df['sma_50'] = df['close'].rolling(window=50).mean()

# --- TRUE RSI ---
change = df['close'].diff()
gain = change.clip(lower=0).rolling(14).mean()
loss = -change.clip(upper=0).rolling(14).mean()
rs = gain / loss
df['rsi_14'] = 100 - (100 / (1 + rs))

# --- TRUE ATR ---
df['tr'] = df[['high', 'low', 'close']].apply(lambda row: max(row['high'] - row['low'], abs(row['high'] - row['close']), abs(row['low'] - row['close'])), axis=1)
df['atr_14'] = df['tr'].rolling(14).mean()

# --- VOLATILITY & STRUCTURE ---
df['volatility_20'] = df['returns'].rolling(window=20).std()
df['range'] = df['high'] - df['low']
df['range_avg'] = df['range'].rolling(20).mean()
df['body_size'] = abs(df['close'] - df['open'])
df['upper_wick'] = df['high'] - df[['open', 'close']].max(axis=1)
df['lower_wick'] = df[['open', 'close']].min(axis=1) - df['low']

# --- REGIME/MOMENTUM ---
df['momentum'] = df['close'] - df['close'].shift(10)
df['trend_strength'] = df['sma_20'] - df['sma_50']

# --- TIME AWARENESS ---
df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek

# --- FUTURE LABELS ---
df['future_return_3'] = df['close'].shift(-3) / df['close'] - 1
df['future_return_10'] = df['close'].shift(-10) / df['close'] - 1
df['future_direction'] = (df['future_return_10'] > 0).astype(int)

# --- CLEAN & SAVE ---
df.dropna(inplace=True)
table = pa.Table.from_pandas(df)
pq.write_table(table, OUTPUT_PARQUET)

print(f"[✓] Saved real M15 data: {OUTPUT_PARQUET} | Rows: {df.shape[0]}, Columns: {df.shape[1]}")