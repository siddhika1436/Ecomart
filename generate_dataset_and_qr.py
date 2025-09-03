import pandas as pd
import random
from datetime import datetime, timedelta
import os
import qrcode
import zipfile

# Create directories
output_dir = "data"
qr_dir = "qr_codes"
os.makedirs(output_dir, exist_ok=True)
os.makedirs(qr_dir, exist_ok=True)

# Sample categories and materials
categories = ['Dairy', 'Personal Care', 'Household', 'Beverages']
materials = ['plastic', 'glass', 'paper', 'metal']

# Sample product names by category
product_names = {
    'Dairy': ['Milk Bottle', 'Yogurt Cup', 'Cheese Container', 'Butter Tub'],
    'Personal Care': ['Shampoo Bottle', 'Soap Dispenser', 'Toothpaste Tube', 'Lotion Bottle'],
    'Household': ['Detergent Box', 'Cleaner Spray', 'Tissue Box', 'Trash Bags'],
    'Beverages': ['Water Bottle', 'Juice Carton', 'Soda Can', 'Energy Drink']
}

# Create dataset
data = []
for i in range(1000):
    category = random.choice(categories)
    weight = round(random.uniform(50, 1000), 2)
    carbon = round(weight * 0.0125, 2)
    expiry = datetime.today() + timedelta(days=random.randint(30, 730))
    material = random.choice(materials)
    product_name = random.choice(product_names[category])
    
    product = {
        'product_id': i + 1,
        'product_name': f"{product_name}_{i+1}",
        'category': category,
        'package_weight': weight,
        'material_type': material,
        'expiry_date': expiry.date(),
        'origin': 'India',
        'reuse_instructions': 'Clean & return',
        'carbon_credit': carbon
    }
    data.append(product)

# Save CSV
df = pd.DataFrame(data)
df.to_csv(os.path.join(output_dir, "zero_print_dataset.csv"), index=False)

# Generate QR codes with detailed format that matches parsing
for row in data:
    # Format: "Name:Product_1, Cat:Dairy, Wt:250.5g, Mat:plastic, Exp:2025-12-31, Reuse:Clean & return"
    qr_text = (
        f"Name:{row['product_name']}, "
        f"Cat:{row['category']}, "
        f"Wt:{row['package_weight']}g, "
        f"Mat:{row['material_type']}, "
        f"Exp:{row['expiry_date']}, "
        f"Reuse:{row['reuse_instructions']}"
    )
    qr = qrcode.make(qr_text)
    qr.save(os.path.join(qr_dir, f"{row['product_id']}.png"))

# Zip QR codes
with zipfile.ZipFile("qr_codes.zip", 'w') as zipf:
    for file in os.listdir(qr_dir):
        zipf.write(os.path.join(qr_dir, file), arcname=file)

print("✅ Dataset and QR codes generated successfully with detailed product information.")