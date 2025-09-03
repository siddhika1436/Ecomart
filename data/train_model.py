import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import joblib
import os
import numpy as np

def train_sustainability_model():
    # Load dataset with new structure
    data_path = "data/zero_print_dataset.csv"
    try:
        df = pd.read_csv(data_path)
        print(f"✅ Dataset loaded successfully with {len(df)} records")
    except FileNotFoundError:
        print("❌ Dataset file not found. Please ensure the dataset is available.")
        return

    # Check required columns for new dataset structure
    required_columns = ['package_weight', 'material_type', 'carbon_footprint', 'recyclability_score']
    missing_columns = [col for col in required_columns if col not in df.columns]
    
    if missing_columns:
        print(f"❌ Missing required columns in dataset: {missing_columns}")
        print(f"Available columns: {list(df.columns)}")
        return

    # Clean data
    df.dropna(subset=required_columns, inplace=True)
    print(f"✅ Dataset cleaned. {len(df)} records remaining after removing null values.")
    
    # Create material encoding for better predictions
    material_mapping = {
        'plastic': 2.5, 
        'glass': 1.5, 
        'metal': 3.0, 
        'paper': 1.0, 
        'cardboard': 1.2
    }
    df['material_factor'] = df['material_type'].map(material_mapping).fillna(2.0)

    # Prepare features for carbon footprint prediction
    X_carbon = df[['package_weight', 'material_factor', 'recyclability_score']]
    y_carbon = df['carbon_footprint']
    
    # Train carbon footprint model
    X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
        X_carbon, y_carbon, test_size=0.2, random_state=42
    )

    carbon_model = RandomForestRegressor(n_estimators=100, random_state=42)
    carbon_model.fit(X_train_c, y_train_c)
    
    # Evaluate carbon model
    y_pred_c = carbon_model.predict(X_test_c)
    carbon_r2 = r2_score(y_test_c, y_pred_c)
    carbon_mse = mean_squared_error(y_test_c, y_pred_c)
    
    print(f"✅ Carbon Footprint Model:")
    print(f"   R² score: {carbon_r2:.4f}")
    print(f"   MSE: {carbon_mse:.4f}")

    # Create sustainability score if not present (for demonstration)
    if 'sustainability_score' not in df.columns:
        # Calculate sustainability score based on available data
        df['sustainability_score'] = (
            df['recyclability_score'] * 0.4 + 
            (1 - df['carbon_footprint'] / df['carbon_footprint'].max()) * 0.3 + 
            (1 - df['package_weight'] / df['package_weight'].max()) * 0.3
        ).clip(0, 1)
        print("✅ Generated sustainability scores based on available data")

    # Prepare features for sustainability score prediction
    X_sustain = df[['package_weight', 'material_factor', 'carbon_footprint', 'recyclability_score']]
    y_sustain = df['sustainability_score']
    
    # Train sustainability model
    X_train_s, X_test_s, y_train_s, y_test_s = train_test_split(
        X_sustain, y_sustain, test_size=0.2, random_state=42
    )

    sustainability_model = RandomForestRegressor(n_estimators=100, random_state=42)
    sustainability_model.fit(X_train_s, y_train_s)
    
    # Evaluate sustainability model
    y_pred_s = sustainability_model.predict(X_test_s)
    sustain_r2 = r2_score(y_test_s, y_pred_s)
    sustain_mse = mean_squared_error(y_test_s, y_pred_s)
    
    print(f"✅ Sustainability Score Model:")
    print(f"   R² score: {sustain_r2:.4f}")
    print(f"   MSE: {sustain_mse:.4f}")

    # Save models
    os.makedirs("data", exist_ok=True)
    
    # Save main sustainability model (combines both predictions)
    combined_model = {
        'carbon_model': carbon_model,
        'sustainability_model': sustainability_model,
        'material_mapping': material_mapping,
        'feature_names': list(X_carbon.columns)
    }
    
    joblib.dump(combined_model, "data/sustainability_model.pkl")
    
    # Also save individual models
    joblib.dump(carbon_model, "data/carbon_model.pkl")
    joblib.dump(sustainability_model, "data/sustainability_score_model.pkl")
    
    print("✅ All models trained and saved successfully!")
    
    # Print feature importance
    print("\n📊 Feature Importance (Carbon Footprint Model):")
    for feature, importance in zip(X_carbon.columns, carbon_model.feature_importances_):
        print(f"   {feature}: {importance:.4f}")
    
    print("\n📊 Feature Importance (Sustainability Model):")
    for feature, importance in zip(X_sustain.columns, sustainability_model.feature_importances_):
        print(f"   {feature}: {importance:.4f}")

if __name__ == "__main__":
    train_sustainability_model()
