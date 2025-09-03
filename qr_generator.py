import pandas as pd
import qrcode
import os
from PIL import Image
import json

def generate_qr_codes_from_dataset():
    """Generate QR codes from your zero_print_dataset.csv"""
    try:
        # Load your dataset
        df = pd.read_csv("data/zero_print_dataset.csv")
        print(f"✅ Loaded dataset with {len(df)} products")
        
        # Create QR codes directory
        os.makedirs("qr_codes", exist_ok=True)
        
        # Generate QR codes for each product
        generated_codes = []
        
        for index, row in df.iterrows():
            # Create QR data string matching your parser format
            qr_data = (
                f"ID:{row['product_id']},"
                f"Cat:{row['category']},"
                f"Name:{row['product_name']},"
                f"Mat:{row['material_type']},"
                f"Wt:{row['package_weight']}g,"
                f"Carbon:{row['carbon_footprint']},"
                f"Recycle:{row['recyclability_score']},"
                f"Points:{row['green_points']},"
                f"Reuse:{row.get('reuse_instructions', 'Clean and recycle properly')}"
            )
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            # Create QR code image
            qr_image = qr.make_image(fill_color="black", back_color="white")
            
            # Save QR code
            filename = f"qr_codes/{row['product_id']}_qr.png"
            qr_image.save(filename)
            
            generated_codes.append({
                'product_id': row['product_id'],
                'product_name': row['product_name'],
                'qr_data': qr_data,
                'qr_file': filename
            })
            
            print(f"Generated QR for {row['product_id']}: {row['product_name']}")
        
        # Save QR code mapping
        with open("qr_codes/qr_mapping.json", 'w') as f:
            json.dump(generated_codes, f, indent=2)
        
        print(f"✅ Generated {len(generated_codes)} QR codes successfully!")
        print("📁 QR codes saved in: qr_codes/ directory")
        print("📄 QR mapping saved in: qr_codes/qr_mapping.json")
        
        return generated_codes
        
    except FileNotFoundError:
        print("❌ Dataset file 'data/zero_print_dataset.csv' not found!")
        return []
    except Exception as e:
        print(f"❌ Error generating QR codes: {e}")
        return []

def create_sample_qr_for_testing():
    """Create a few sample QR codes for immediate testing"""
    sample_products = [
        {
            'product_id': 'P1000',
            'category': 'Produce',
            'product_name': 'Seasonal Fruits Small',
            'material_type': 'plastic',
            'package_weight': 193.7,
            'carbon_footprint': 0.232,
            'recyclability_score': 0.7,
            'green_points': 18,
            'reuse_instructions': 'Clean thoroughly and recycle in plastic bin'
        },
        {
            'product_id': 'P1001',
            'category': 'Beverage',
            'product_name': 'Water Bottle Large',
            'material_type': 'plastic',
            'package_weight': 665.7,
            'carbon_footprint': 1.331,
            'recyclability_score': 0.8,
            'green_points': 58,
            'reuse_instructions': 'Clean thoroughly and recycle in plastic bin'
        },
        {
            'product_id': 'P1002',
            'category': 'Meat',
            'product_name': 'Quality Beef Large',
            'material_type': 'plastic',
            'package_weight': 617.8,
            'carbon_footprint': 1.544,
            'recyclability_score': 0.6,
            'green_points': 94,
            'reuse_instructions': 'Clean thoroughly and recycle in plastic bin'
        }
    ]
    
    os.makedirs("sample_qr_codes", exist_ok=True)
    
    for product in sample_products:
        # Create QR data string
        qr_data = (
            f"ID:{product['product_id']},"
            f"Cat:{product['category']},"
            f"Name:{product['product_name']},"
            f"Mat:{product['material_type']},"
            f"Wt:{product['package_weight']}g,"
            f"Carbon:{product['carbon_footprint']},"
            f"Recycle:{product['recyclability_score']},"
            f"Points:{product['green_points']},"
            f"Reuse:{product['reuse_instructions']}"
        )
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        # Create QR code image
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Save QR code
        filename = f"sample_qr_codes/{product['product_id']}_sample_qr.png"
        qr_image.save(filename)
        
        print(f"Created sample QR: {filename}")
        print(f"QR Data: {qr_data}")
        print("---")
    
    print("✅ Sample QR codes created in: sample_qr_codes/ directory")

if __name__ == "__main__":
    print("🔄 Starting QR code generation...")
    
    # First try to generate from your actual dataset
    codes = generate_qr_codes_from_dataset()
    
    # If that fails, create sample QR codes for testing
    if not codes:
        print("📝 Creating sample QR codes for testing...")
        create_sample_qr_for_testing()
