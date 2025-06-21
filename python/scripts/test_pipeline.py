import pandas as pd
import onnxruntime as ort
from sklearn.metrics import accuracy_score, confusion_matrix
import numpy as np
import os
import sys

# ==== CONFIGURATION ====
FEATURE_FILE = 'data/features/EURUSD_features.csv'  # path to features
MODEL_FILE = 'models/EURUSD_model.onnx'             # path to ONNX model
TARGET_COLUMN = 'label'                            # column name of labels

def log(msg):
    print(f"[TEST PIPELINE] {msg}")

def load_data():
    log("Loading feature file...")
    if not os.path.exists(FEATURE_FILE):
        raise FileNotFoundError(f"Missing features file: {FEATURE_FILE}")
    df = pd.read_csv(FEATURE_FILE)

    # Drop non-numeric columns (e.g., datetime, string columns)
    df = df.select_dtypes(include=[np.number])

    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Target column '{TARGET_COLUMN}' not found in data")
    
    X = df.drop(columns=[TARGET_COLUMN])  # Exclude the target column from features
    y = df[TARGET_COLUMN].values
    log(f"Loaded {len(df)} samples with {X.shape[1]} features")
    return X, y

def load_model():
    log("Loading ONNX model...")
    if not os.path.exists(MODEL_FILE):
        raise FileNotFoundError(f"Missing ONNX model: {MODEL_FILE}")
    session = ort.InferenceSession(MODEL_FILE)
    input_name = session.get_inputs()[0].name
    log(f"Model input name: {input_name}")
    return session, input_name

def run_inference(session, input_name, X):
    log("Running inference...")
    X = np.array(X, dtype=np.float32)  # Ensure it's a NumPy array with dtype float32
    preds = session.run(None, {input_name: X})[0]  # Run inference on the model
    pred_labels = np.argmax(preds, axis=1) if preds.ndim > 1 else np.round(preds).astype(int)
    log(f"Predicted {len(pred_labels)} labels")
    return pred_labels

def main():
    try:
        # Load the data and model
        X, y = load_data()
        session, input_name = load_model()

        # Run inference
        preds = run_inference(session, input_name, X)

        # Calculate metrics
        log("Calculating metrics...")
        acc = accuracy_score(y, preds)
        cm = confusion_matrix(y, preds)

        # Output metrics
        log(f"Accuracy: {acc:.4f}")
        log("Confusion Matrix:")
        print(cm)

        log("✅ Test completed successfully.")
    except Exception as e:
        log("❌ ERROR during test pipeline")
        log(str(e))
        sys.exit(1)

if __name__ == '__main__':
    main()
