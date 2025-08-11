# app/models/model_manager.py

import os
from typing import Dict
from .model_loader import ModelLoader

MODEL_DIR = "./models"

class ModelManager:
    def __init__(self):
        self.loaded_models: Dict[str, object] = {}

    def load_model(self, model_name: str):
        model_path = os.path.join(MODEL_DIR, model_name)
        if model_name in self.loaded_models:
            return self.loaded_models[model_name]
        loader = ModelLoader(model_path)
        model = loader.get_model()
        self.loaded_models[model_name] = model
        return model

    def unload_model(self, model_name: str):
        if model_name in self.loaded_models:
            del self.loaded_models[model_name]

    def get_loaded_models(self):
        return list(self.loaded_models.keys())
