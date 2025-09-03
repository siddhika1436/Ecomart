import json
import os
from datetime import datetime
from data.predict import predict_carbon_footprint, predict_sustainability_score

def calculate_green_points(weight, material, carbon_footprint=None, recyclability_score=None, sustainability_score=None):
    """
    Enhanced formula for calculating green points based on new dataset attributes:
    Base Points = Weight (kg) × Material Factor × 10
    Carbon Bonus = Carbon Footprint Reduction × 100
    Recyclability Bonus = Recyclability Score × 50
    Sustainability Bonus = Sustainability Score × 75
    Final Points = (Base + Bonuses) × Difficulty Multiplier
    """
    
    # Material difficulty factors (higher = more points for harder to recycle materials)
    material_factors = {
        'plastic': 3.0,    # Harder to recycle, more points
        'metal': 2.5,      # Moderate difficulty
        'glass': 2.0,      # Easier to recycle
        'paper': 1.5,      # Easiest to recycle
        'cardboard': 1.8   # Similar to paper but bulkier
    }
    
    # Weight-based difficulty multiplier
    weight_kg = weight / 1000
    if weight_kg < 0.1:
        difficulty_multiplier = 1.3  # Small items get bonus (harder to handle)
    elif weight_kg < 0.5:
        difficulty_multiplier = 1.0
    elif weight_kg < 1.0:
        difficulty_multiplier = 0.9
    else:
        difficulty_multiplier = 0.8  # Large items are easier to handle per unit weight
    
    # Calculate components
    material_factor = material_factors.get(material.lower(), 2.0)
    base_points = weight_kg * material_factor * 15  # Increased base multiplier
    
    # Get predictions if not provided
    if carbon_footprint is None:
        carbon_footprint = predict_carbon_footprint(weight, material, recyclability_score)
    
    if sustainability_score is None:
        sustainability_score = predict_sustainability_score(weight, material, carbon_footprint, recyclability_score)
    
    # Calculate bonus points
    carbon_bonus = float(carbon_footprint) * 100 if carbon_footprint else 0
    recyclability_bonus = float(recyclability_score) * 50 if recyclability_score else 25
    sustainability_bonus = float(sustainability_score) * 75 if sustainability_score else 35
    
    # Total calculation
    total_points = int((base_points + carbon_bonus + recyclability_bonus + sustainability_bonus) * difficulty_multiplier)
    
    # Minimum points for any recycling action
    return max(10, total_points)

def calculate_enhanced_rewards(total_points):
    """
    Enhanced voucher system with more tiers and better rewards
    """
    voucher_tiers = [
        {'name': '☕ Coffee Voucher', 'value': 15, 'points_required': 75, 'category': 'food'},
        {'name': '🧃 Beverage Voucher', 'value': 25, 'points_required': 150, 'category': 'food'},
        {'name': '🍕 Food Voucher', 'value': 50, 'points_required': 300, 'category': 'food'},
        {'name': '🛒 Shopping Voucher', 'value': 100, 'points_required': 600, 'category': 'shopping'},
        {'name': '🎬 Entertainment Voucher', 'value': 150, 'points_required': 900, 'category': 'entertainment'},
        {'name': '📱 Electronics Voucher', 'value': 200, 'points_required': 1200, 'category': 'electronics'},
        {'name': '🌱 Eco-Products Voucher', 'value': 250, 'points_required': 1500, 'category': 'eco'},
        {'name': '💎 Premium Voucher', 'value': 500, 'points_required': 3000, 'category': 'premium'},
    ]
    
    available_vouchers = []
    for voucher in voucher_tiers:
        if total_points >= voucher['points_required']:
            quantity = total_points // voucher['points_required']
            if quantity > 0:
                voucher_copy = voucher.copy()
                voucher_copy['quantity'] = quantity
                available_vouchers.append(voucher_copy)
    
    return available_vouchers

def save_user_points(username, points_earned, transaction_data):
    """Save user points and enhanced transaction history"""
    os.makedirs("data", exist_ok=True)
    file_path = "data/user_points.json"
    
    # Load existing data
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
    except:
        data = {}
    
    # Initialize user data if not exists
    if username not in data:
        data[username] = {
            'total_points': 0,
            'recycling_history': [],
            'total_carbon_saved': 0.0,
            'total_weight_recycled': 0.0,
            'sustainability_impact': 0.0
        }
    
    # Add points and update totals
    data[username]['total_points'] += points_earned
    data[username]['total_carbon_saved'] += transaction_data.get('carbon_footprint', 0)
    data[username]['total_weight_recycled'] += transaction_data.get('weight', 0) / 1000  # Convert to kg
    data[username]['sustainability_impact'] += transaction_data.get('sustainability_score', 0)
    data[username]['recycling_history'].append(transaction_data)
    
    # Keep only last 50 transactions to avoid file bloat
    if len(data[username]['recycling_history']) > 50:
        data[username]['recycling_history'] = data[username]['recycling_history'][-50:]
    
    # Save updated data
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

def get_user_points(username):
    """Get user's current total points"""
    try:
        with open("data/user_points.json", 'r') as f:
            data = json.load(f)
            return data.get(username, {}).get('total_points', 0)
    except:
        return 0

def get_user_stats(username):
    """Get comprehensive user statistics"""
    try:
        with open("data/user_points.json", 'r') as f:
            data = json.load(f)
            user_data = data.get(username, {})
            return {
                'total_points': user_data.get('total_points', 0),
                'total_carbon_saved': user_data.get('total_carbon_saved', 0.0),
                'total_weight_recycled': user_data.get('total_weight_recycled', 0.0),
                'sustainability_impact': user_data.get('sustainability_impact', 0.0),
                'items_recycled': len(user_data.get('recycling_history', [])),
                'recycling_history': user_data.get('recycling_history', [])
            }
    except:
        return {
            'total_points': 0,
            'total_carbon_saved': 0.0,
            'total_weight_recycled': 0.0,
            'sustainability_impact': 0.0,
            'items_recycled': 0,
            'recycling_history': []
        }

# Legacy functions for backward compatibility
def calculate_vouchers(total_points):
    """Legacy function - now uses enhanced rewards"""
    return calculate_enhanced_rewards(total_points)
