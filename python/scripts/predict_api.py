from fastapi import FastAPI
import onnxruntime as ort
import numpy as np
from pydantic import BaseModel
import json

# Initialize the FastAPI app
app = FastAPI()

# Load the ONNX model
MODEL_FILE = 'models/EURUSD_model.onnx'  # Your ONNX model path
session = ort.InferenceSession(MODEL_FILE)
input_name = session.get_inputs()[0].name

# Define input data structure
class Features(BaseModel):
    features: list

@app.post("/predict")
async def predict(features: Features):
    try:
        # Convert features to a numpy array
        input_data = np.array(features.features, dtype=np.float32)
        
        # Run the model
        preds = session.run(None, {input_name: input_data})[0]
        pred_labels = np.argmax(preds, axis=1) if preds.ndim > 1 else np.round(preds).astype(int)
        
        # Return prediction result
        return {"prediction": pred_labels.tolist()}
    
    except Exception as e:
        return {"error": str(e)}

# To run the server: uvicorn predict_api:app --reload
