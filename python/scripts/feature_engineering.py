# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
import ta

# 📂 Load raw data
df = pd.read_csv("C:/AI-Forex-Trader/data/raw/EURUSD_raw.csv")

# 🧮 Add return features
df['return'] = df['close'].pct_change()
df['high_low_spread'] = df['high'] - df['low']
df['open_close_spread'] = df['open'] - df['close']
df['volatility'] = df['return'].rolling(window=10).std()

# 📈 Add technical indicators
df['ema_5'] = ta.trend.ema_indicator(df['close'], window=5).fillna(method='bfill')
df['ema_12'] = ta.trend.ema_indicator(df['close'], window=12).fillna(method='bfill')
df['ema_50'] = ta.trend.ema_indicator(df['close'], window=50).fillna(method='bfill')
df['rsi'] = ta.momentum.rsi(df['close'], window=14).fillna(method='bfill')
df['atr'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=14).fillna(method='bfill')

# 🧹 Clean missing values
print(f"Before drop: {len(df)} rows")
df.dropna(inplace=True)
print(f"After drop: {len(df)} rows")

# 🎯 Define target
df['label'] = (df['close'].shift(-1) > df['close']).astype(int)

# 💾 Save features
df.to_csv("C:/AI-Forex-Trader/data/features/EURUSD_features.csv", index=False)
print("✅ Features saved to C:/AI-Forex-Trader/data/features/EURUSD_features.csv")
