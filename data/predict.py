import joblib
import os
import numpy as np
import pandas as pd

class SustainabilityPredictor:
    def __init__(self):
        self.model = None
        self.material_factor = {
            "plastic": {"carbon_multiplier": 2.5, "recyclability": 0.7, "sustainability": 0.6},
            "glass": {"carbon_multiplier": 1.5, "recyclability": 0.9, "sustainability": 0.8},
            "metal": {"carbon_multiplier": 3.0, "recyclability": 0.8, "sustainability": 0.7},
            "paper": {"carbon_multiplier": 1.0, "recyclability": 0.9, "sustainability": 0.9},
            "cardboard": {"carbon_multiplier": 1.2, "recyclability": 0.8, "sustainability": 0.85},
        }
        self.load_model()
    
    def load_model(self):
        model_path = "data/sustainability_model.pkl"
        try:
            self.model = joblib.load(model_path)
            print("✅ Sustainability model loaded successfully")
        except FileNotFoundError:
            print("❌ Model file not found. Using mathematical calculations.")
            self.model = None
    
    def predict_carbon_footprint(self, weight, material, recyclability_score=None):
        """Predict carbon footprint reduction after disposal"""
        try:
            material = material.lower()
            material_data = self.material_factor.get(material, self.material_factor["plastic"])
            
            if self.model is None:
                # Mathematical calculation based on weight and material
                base_carbon = (weight / 1000) * material_data["carbon_multiplier"] * 0.8
                
                # Factor in recyclability if available
                if recyclability_score:
                    reduction_factor = float(recyclability_score) * 1.2
                    carbon_reduced = base_carbon * reduction_factor
                else:
                    carbon_reduced = base_carbon * material_data["recyclability"]
                
                return max(0.1, carbon_reduced)
            else:
                # Use trained model if available
                recyclability = recyclability_score if recyclability_score else material_data["recyclability"]
                carbon_multiplier = material_data["carbon_multiplier"]
                
                X = np.array([[float(weight), carbon_multiplier, float(recyclability)]])
                prediction = self.model.predict(X)
                return max(0.1, prediction[0])
                
        except Exception as e:
            print(f"❌ Carbon footprint prediction error: {e}")
            return (weight / 1000) * 0.5  # Fallback calculation
    
    def predict_sustainability_score(self, weight, material, carbon_footprint=None, recyclability_score=None):
        """Predict overall sustainability score (0-1 scale)"""
        try:
            material = material.lower()
            material_data = self.material_factor.get(material, self.material_factor["plastic"])
            
            # Base sustainability from material
            base_score = material_data["sustainability"]
            
            # Weight factor (lighter packaging generally better)
            weight_factor = max(0.5, 1 - (weight / 2000))  # Normalize for typical package weights
            
            # Recyclability factor
            recyclability_factor = float(recyclability_score) if recyclability_score else material_data["recyclability"]
            
            # Carbon footprint factor (lower is better)
            if carbon_footprint:
                carbon_factor = max(0.3, 1 - (float(carbon_footprint) / 5))  # Normalize for typical carbon values
            else:
                carbon_factor = 0.7
            
            # Combined sustainability score
            sustainability_score = (
                base_score * 0.3 + 
                weight_factor * 0.2 + 
                recyclability_factor * 0.3 + 
                carbon_factor * 0.2
            )
            
            return min(1.0, max(0.1, sustainability_score))
            
        except Exception as e:
            print(f"❌ Sustainability score prediction error: {e}")
            return 0.5  # Fallback score

# Global predictor instance
predictor = SustainabilityPredictor()

def predict_carbon_footprint(weight, material, recyclability_score=None):
    """Predict carbon footprint reduction after proper disposal"""
    return predictor.predict_carbon_footprint(weight, material, recyclability_score)

def predict_sustainability_score(weight, material, carbon_footprint=None, recyclability_score=None):
    """Predict overall sustainability score for the product"""
    return predictor.predict_sustainability_score(weight, material, carbon_footprint, recyclability_score)

# Legacy function for backward compatibility
def predict_carbon_credit(weight, material):
    """Legacy function - now returns carbon footprint reduction"""
    return predict_carbon_footprint(weight, material)
