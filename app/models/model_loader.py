# app/models/model_loader.py

import os
import torch
import logging
from ultralytics import YOLO

# === Patch torch.load for PyTorch 2.6+ ===
orig_torch_load = torch.load

def torch_wrapper(*args, **kwargs):
    logging.warning("[unsafe-patch] Forced torch.load(weights_only=False)")
    kwargs['weights_only'] = False
    return orig_torch_load(*args, **kwargs)

torch.load = torch_wrapper
# =========================================

class ModelLoader:
    def __init__(self, model_path):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model not found at: {model_path}")
        self.model = YOLO(model_path)

    def get_model(self):
        return self.model
