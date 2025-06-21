# -*- coding: utf-8 -*-
import pandas as pd
import xgboost as xgb
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from skl2onnx import convert_sklearn, update_registered_converter
from skl2onnx.common.data_types import FloatTensorType
from skl2onnx.common.shape_calculator import calculate_linear_classifier_output_shapes
from onnxmltools.convert.xgboost.operator_converters.XGBoost import convert_xgboost

# Register converter
update_registered_converter(
    xgb.XGBClassifier, 'XGBoostXGBClassifier',
    calculate_linear_classifier_output_shapes,
    convert_xgboost,
    options={'nocl':[True,False], 'zipmap':[True,False]}
)

# Paths
INPUT = r"C:\AI-Forex-Trader\data\features\EURUSD_features.csv"
XGB_OUT = r"C:\AI-Forex-Trader\models\EURUSD_model.xgb"
ONNX_OUT = r"C:\AI-Forex-Trader\models\EURUSD_model.onnx"

# Load data & label
df = pd.read_csv(INPUT)
df['label'] = (df['close'].shift(-1) > df['close']).astype(int)
df.dropna(inplace=True)

# Features X, target y
features = [c for c in df.columns if c not in ['time','label']]
X = df[features].astype('float32')
y = df['label']

# Pipeline & model
pipeline = Pipeline([
    ('scaler', StandardScaler()),
    ('xgb', xgb.XGBClassifier(
        n_estimators=50, max_depth=3,
        objective='binary:logistic', eval_metric='logloss',
        base_score=0.5
    ))
])
pipeline.fit(X, y)
print(f"? Trained on {len(X)} rows")

# Save XGB model
pipeline.named_steps['xgb'].get_booster().save_model(XGB_OUT)
print(f"? Saved XGB model to {XGB_OUT}")

# Export ONNX
initial_type = [('input', FloatTensorType([None, X.shape[1]]))]
onnx_model = convert_sklearn(pipeline, initial_types=initial_type, target_opset={'': 12, 'ai.onnx.ml': 3})
with open(ONNX_OUT, 'wb') as f:
    f.write(onnx_model.SerializeToString())
print(f"? Saved ONNX model to {ONNX_OUT}")
