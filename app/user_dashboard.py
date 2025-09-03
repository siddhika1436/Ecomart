import streamlit as st
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
import cv2
import os
from app.session_state import get_session
from data.predict import predict_carbon_footprint, predict_sustainability_score
from utils.green_points import (calculate_green_points, calculate_enhanced_rewards, 
                                save_user_points, get_user_points, get_user_stats)
import json
from datetime import datetime
import pandas as pd

# Try to import pyzbar, provide fallback if not available
try:
    from pyzbar.pyzbar import decode
    PYZBAR_AVAILABLE = True
except ImportError:
    PYZBAR_AVAILABLE = False

def verify_dataset_connection():
    """Verify that your dataset is properly loaded and accessible"""
    try:
        if os.path.exists("data/zero_print_dataset.csv"):
            df = pd.read_csv("data/zero_print_dataset.csv")
            st.success(f"✅ Dataset loaded: {len(df)} products found")
            
            # Show sample of your actual data
            st.write("**Sample from your dataset:**")
            sample_cols = ['product_id', 'product_name', 'category', 'material_type', 'package_weight']
            available_cols = [col for col in sample_cols if col in df.columns]
            if len(available_cols) > 0:
                st.dataframe(df[available_cols].head(3), use_container_width=True)
            
            return df
        else:
            st.error("❌ Dataset file not found: data/zero_print_dataset.csv")
            return None
    except Exception as e:
        st.error(f"Dataset loading error: {e}")
        return None

def preprocess_image_for_qr(image):
    """Enhanced image preprocessing for better QR code detection"""
    try:
        # Convert PIL Image to numpy array
        img_array = np.array(image)
        
        # Handle different image formats
        if len(img_array.shape) == 4:  # RGBA
            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2RGB)
        
        # Convert to grayscale
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Apply multiple preprocessing techniques
        processed_images = []
        
        # 1. Original grayscale
        processed_images.append(("Original Grayscale", gray))
        
        # 2. Enhanced contrast with CLAHE
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        processed_images.append(("CLAHE Enhanced", enhanced))
        
        # 3. Gaussian blur + threshold
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        _, thresh1 = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        processed_images.append(("Gaussian Blur + Otsu", thresh1))
        
        # 4. Bilateral filter (noise reduction while preserving edges)
        bilateral = cv2.bilateralFilter(gray, 9, 75, 75)
        processed_images.append(("Bilateral Filtered", bilateral))
        
        # 5. Adaptive threshold - Gaussian
        adaptive_gauss = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                             cv2.THRESH_BINARY, 11, 2)
        processed_images.append(("Adaptive Gaussian", adaptive_gauss))
        
        # 6. Adaptive threshold - Mean
        adaptive_mean = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, 
                                            cv2.THRESH_BINARY, 11, 2)
        processed_images.append(("Adaptive Mean", adaptive_mean))
        
        # 7. Median filter for noise reduction
        median_filtered = cv2.medianBlur(gray, 5)
        processed_images.append(("Median Filtered", median_filtered))
        
        # 8. Morphological operations
        kernel = np.ones((3,3), np.uint8)
        morph_close = cv2.morphologyEx(thresh1, cv2.MORPH_CLOSE, kernel)
        processed_images.append(("Morphological Close", morph_close))
        
        # 9. Different resolutions
        height, width = gray.shape
        
        # Upscale small images
        if width < 300 or height < 300:
            scale = 2.0
            new_width = int(width * scale)
            new_height = int(height * scale)
            upscaled = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            processed_images.append(("Upscaled 2x", upscaled))
        
        # Downscale large images
        if width > 1000:
            scale = 800.0 / width
            new_width = int(width * scale)
            new_height = int(height * scale)
            downscaled = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_AREA)
            processed_images.append(("Downscaled", downscaled))
        
        # 10. Inverted images (in case QR is white on black)
        inverted = cv2.bitwise_not(gray)
        processed_images.append(("Inverted", inverted))
        
        _, inverted_thresh = cv2.threshold(inverted, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        processed_images.append(("Inverted + Otsu", inverted_thresh))
        
        return processed_images
        
    except Exception as e:
        st.error(f"Error in image preprocessing: {e}")
        return [("Original", np.array(image.convert('L')))]

def extract_data_from_qr(img):
    """Enhanced QR code extraction with multiple preprocessing attempts"""
    if not PYZBAR_AVAILABLE:
        st.error("❌ pyzbar not available. Please install: `pip install pyzbar`")
        return None
    
    try:
        # Get preprocessed images
        processed_images = preprocess_image_for_qr(img)
        
        results = []
        
        # Try each preprocessed version
        for name, processed_img in processed_images:
            try:
                decoded_objs = decode(processed_img)
                if decoded_objs:
                    qr_data = decoded_objs[0].data.decode('utf-8')
                    results.append((name, qr_data, decoded_objs[0]))
                    st.success(f"✅ QR Code detected using: {name}")
                    break  # Stop at first successful detection
            except Exception as e:
                continue
        
        if results:
            return results[0][1]  # Return the QR data
        
        # If all methods fail, show diagnostic info
        st.warning("⚠️ QR code detection failed with all preprocessing methods")
        
        # Show preprocessing results for debugging
        with st.expander("🔍 Debugging: View Preprocessing Results"):
            cols = st.columns(2)
            for i, (name, processed_img) in enumerate(processed_images[:4]):  # Show first 4
                with cols[i % 2]:
                    st.write(f"**{name}**")
                    st.image(processed_img, width=200)
        
        return None
        
    except Exception as e:
        st.error(f"QR code reading error: {e}")
        return None

def alternative_qr_detection(image):
    """Alternative QR detection using OpenCV"""
    try:
        # Convert PIL to OpenCV format
        img_array = np.array(image)
        
        # Try OpenCV QR detector (if available)
        try:
            # Create QR code detector
            qr_detector = cv2.QRCodeDetector()
            
            # Convert to grayscale
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array
            
            # Detect and decode
            retval, decoded_info, points, straight_qrcode = qr_detector.detectAndDecodeMulti(gray)
            
            if retval and decoded_info:
                for info in decoded_info:
                    if info:  # If decoded info is not empty
                        st.success("✅ QR Code detected using OpenCV detector!")
                        return info
        
        except Exception as opencv_error:
            st.info("OpenCV QR detector not available or failed")
        
        return None
        
    except Exception as e:
        st.error(f"Alternative QR detection error: {e}")
        return None

def parse_qr_data(qr_text):
    """Parse QR code and extract product information matching your dataset structure"""
    try:
        st.write(f"**Parsing QR Data:** {qr_text[:100]}...")  # Debug info
        
        if "ID:" in qr_text:
            # New format matching your dataset
            parts = {}
            
            # Split by comma but handle commas in text fields
            current_key = None
            current_value = ""
            
            for part in qr_text.split(','):
                if ':' in part and any(key in part for key in ['ID:', 'Cat:', 'Name:', 'Mat:', 'Wt:', 'Carbon:', 'Recycle:', 'Points:', 'Reuse:']):
                    # This is a new key-value pair
                    if current_key:
                        parts[current_key] = current_value
                    
                    key, value = part.split(':', 1)
                    current_key = key.strip()
                    current_value = value.strip()
                else:
                    # This is a continuation of the previous value
                    current_value += "," + part.strip()
            
            # Don't forget the last key-value pair
            if current_key:
                parts[current_key] = current_value
            
            # Extract data with better error handling
            product_id = parts.get('ID', 'Unknown')
            name = parts.get('Name', 'Unknown Product')
            category = parts.get('Cat', 'Unknown')
            weight_str = parts.get('Wt', '0g')
            
            # Parse weight - handle different formats
            weight = 0
            try:
                weight = float(weight_str.replace('g', '').replace('kg', '').strip())
                if 'kg' in weight_str:
                    weight = weight * 1000  # Convert kg to grams
            except:
                weight = 0
            
            material = parts.get('Mat', '').strip().lower()
            
            # Parse numeric values safely
            try:
                carbon_footprint = float(parts.get('Carbon', 0))
            except:
                carbon_footprint = None
            
            try:
                recyclability_score = float(parts.get('Recycle', 0))
            except:
                recyclability_score = None
            
            try:
                dataset_points = int(float(parts.get('Points', 0)))
            except:
                dataset_points = 0
            
            reuse_instructions = parts.get('Reuse', 'Clean and recycle properly')
            
            st.success("✅ QR code parsed successfully!")
            st.write(f"**Extracted Data:** Product ID: {product_id}, Name: {name}")
            
            return {
                'product_id': product_id,
                'name': name,
                'category': category,
                'weight': weight,
                'material': material,
                'carbon_footprint': carbon_footprint,
                'recyclability_score': recyclability_score,
                'dataset_points': dataset_points,
                'reuse_instructions': reuse_instructions
            }
        
        else:
            st.error("❌ QR code format not recognized")
            st.write(f"Expected format starting with 'ID:' but got: {qr_text[:50]}...")
            return None
            
    except Exception as e:
        st.error(f"QR data parsing error: {e}")
        st.write(f"Raw QR data: {qr_text}")
        return None

def search_product_in_dataset(search_term):
    """Search for products in the dataset"""
    try:
        df = pd.read_csv("data/zero_print_dataset.csv")
        
        # Search in product names and IDs
        filtered_df = df[
            df['product_name'].str.contains(search_term, case=False, na=False) |
            df['product_id'].str.contains(search_term, case=False, na=False)
        ]
        
        return filtered_df
    except Exception as e:
        st.error(f"Error searching dataset: {e}")
        return pd.DataFrame()

def display_qr_contents(qr_text, product_data):
    """Display raw QR contents and parsed product information"""
    st.subheader("📄 QR Code Contents")
    
    # Show raw QR text
    with st.expander("🔍 Raw QR Code Data"):
        st.code(qr_text)
    
    # Show parsed product details
    st.subheader("📦 Parsed Product Information")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info(f"**🆔 Product ID:** {product_data['product_id']}")
        st.info(f"**🏷️ Product Name:** {product_data['name']}")
        st.info(f"**📂 Category:** {product_data['category']}")
    
    with col2:
        st.info(f"**⚖️ Weight:** {product_data['weight']}g")
        st.info(f"**🧪 Material:** {product_data['material'].title()}")
        if product_data.get('dataset_points'):
            st.info(f"**📊 Dataset Points:** {product_data['dataset_points']}")
    
    with col3:
        if product_data['carbon_footprint']:
            st.success(f"**🌍 Carbon Footprint:** {product_data['carbon_footprint']:.3f} kg CO₂")
        if product_data['recyclability_score']:
            st.success(f"**♻️ Recyclability:** {product_data['recyclability_score']:.1%}")
        st.info(f"**🔄 Instructions:** {product_data['reuse_instructions']}")

def process_disposal_and_update(product_data, username):
    """Process disposal and update all scores/points/vouchers"""
    st.subheader("⚡ Processing Disposal...")
    
    # Create a progress bar for user experience
    progress = st.progress(0)
    status = st.empty()
    
    # Step 1: Calculate sustainability metrics
    status.text("🔮 Analyzing sustainability metrics...")
    progress.progress(20)
    
    # Get or predict values
    carbon_footprint = product_data.get('carbon_footprint')
    if carbon_footprint is None:
        carbon_footprint = predict_carbon_footprint(
            product_data['weight'], 
            product_data['material'], 
            product_data.get('recyclability_score')
        )
        st.info("🔮 Carbon footprint predicted using AI model")
    
    recyclability_score = product_data.get('recyclability_score')
    
    sustainability_score = predict_sustainability_score(
        product_data['weight'],
        product_data['material'],
        carbon_footprint,
        recyclability_score
    )
    
    progress.progress(40)
    status.text("⭐ Calculating green points...")
    
    # Step 2: Calculate green points using enhanced formula
    green_points = calculate_green_points(
        weight=product_data['weight'],
        material=product_data['material'],
        carbon_footprint=carbon_footprint,
        recyclability_score=recyclability_score,
        sustainability_score=sustainability_score
    )
    
    progress.progress(60)
    status.text("📊 Getting user statistics...")
    
    # Step 3: Get current user stats
    user_stats = get_user_stats(username)
    new_total_points = user_stats['total_points'] + green_points
    new_carbon_saved = user_stats['total_carbon_saved'] + carbon_footprint
    new_items_recycled = user_stats['items_recycled'] + 1
    new_weight_recycled = user_stats['total_weight_recycled'] + (product_data['weight']/1000)
    
    progress.progress(80)
    status.text("🎁 Calculating available vouchers...")
    
    # Step 4: Calculate vouchers
    available_vouchers = calculate_enhanced_rewards(new_total_points)
    
    progress.progress(100)
    status.text("✅ Processing complete!")
    
    # Clear progress indicators
    progress.empty()
    status.empty()
    
    # Step 5: Display comprehensive results
    st.subheader("🎉 Disposal Processed Successfully!")
    
    # Display updated metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            label="🌍 Carbon Reduction",
            value=f"{carbon_footprint:.3f} kg CO₂",
            help="Carbon footprint reduced by proper disposal"
        )
    
    with col2:
        if recyclability_score:
            st.metric(
                label="♻️ Recyclability",
                value=f"{recyclability_score:.1%}",
                help="How recyclable this material is"
            )
    
    with col3:
        st.metric(
            label="🌱 Sustainability",
            value=f"{sustainability_score:.1%}",
            help="Overall sustainability score"
        )
    
    with col4:
        st.metric(
            label="⭐ Points Earned",
            value=f"+{green_points}",
            help="Green points earned for this action"
        )
    
    with col5:
        st.metric(
            label="🎯 New Total Points",
            value=f"{new_total_points}",
            delta=f"+{green_points}",
            help="Your cumulative green points"
        )
    
    # Display updated user statistics
    st.subheader("📈 Your Updated Environmental Impact")
    impact_col1, impact_col2, impact_col3, impact_col4 = st.columns(4)
    
    with impact_col1:
        st.metric("🌍 Total CO₂ Saved", f"{new_carbon_saved:.2f} kg", 
                 delta=f"+{carbon_footprint:.3f}")
    
    with impact_col2:
        st.metric("📦 Items Recycled", f"{new_items_recycled}", delta="+1")
    
    with impact_col3:
        st.metric("⚖️ Total Weight", f"{new_weight_recycled:.2f} kg", 
                 delta=f"+{product_data['weight']/1000:.3f}")
    
    with impact_col4:
        # Calculate user's sustainability level
        if new_items_recycled > 0:
            avg_sustainability = (user_stats['sustainability_impact'] + sustainability_score) / new_items_recycled
            level = "🥇 Eco Champion" if avg_sustainability > 0.8 else "🥈 Green Hero" if avg_sustainability > 0.6 else "🥉 Earth Friend"
            st.metric("🏆 Your Level", level)
    
    # Display available vouchers
    if available_vouchers:
        st.subheader("🎁 Your Available Rewards")
        
        # Show vouchers in a nice layout
        voucher_cols = st.columns(min(3, len(available_vouchers)))
        for i, voucher in enumerate(available_vouchers[:3]):  # Show top 3 vouchers
            with voucher_cols[i]:
                st.success(f"**{voucher['name']}**\n\n"
                          f"💰 Value: ₹{voucher['value']}\n\n"
                          f"🎯 Required: {voucher['points_required']} pts\n\n"
                          f"📦 Available: {voucher['quantity']}")
        
        # Show remaining vouchers in expandable section
        if len(available_vouchers) > 3:
            with st.expander(f"🎁 View All {len(available_vouchers)} Available Rewards"):
                for voucher in available_vouchers[3:]:
                    st.write(f"**{voucher['name']}** - ₹{voucher['value']} ({voucher['points_required']} pts) - Qty: {voucher['quantity']}")
    
    # Step 6: Save transaction data
    transaction_data = {
        'product_id': product_data.get('product_id', 'Unknown'),
        'product_name': product_data['name'],
        'category': product_data['category'],
        'weight': product_data['weight'],
        'material': product_data['material'],
        'carbon_footprint': carbon_footprint,
        'recyclability_score': recyclability_score,
        'sustainability_score': sustainability_score,
        'green_points': green_points,
        'timestamp': datetime.now().isoformat()
    }
    
    save_user_points(username, green_points, transaction_data)
    
    # Update daily admin stats
    update_daily_admin_stats(product_data, carbon_footprint, green_points)
    
    st.success("✅ All data has been updated! Check the admin dashboard for system-wide statistics.")
    st.balloons()  # Celebration effect
    
    return green_points, available_vouchers, sustainability_score

def update_daily_admin_stats(product_data, carbon_footprint, green_points):
    """Update daily statistics for admin dashboard"""
    try:
        stats_file = "data/daily_admin_stats.json"
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Load existing stats
        if os.path.exists(stats_file):
            with open(stats_file, 'r') as f:
                stats = json.load(f)
        else:
            stats = {}
        
        # Initialize today's stats if not exists
        if today not in stats:
            stats[today] = {
                'products_disposed': 0,
                'total_carbon_reduced': 0,
                'total_points_issued': 0,
                'total_weight_processed': 0,
                'materials_breakdown': {},
                'categories_breakdown': {}
            }
        
        # Update today's stats
        today_stats = stats[today]
        today_stats['products_disposed'] += 1
        today_stats['total_carbon_reduced'] += carbon_footprint
        today_stats['total_points_issued'] += green_points
        today_stats['total_weight_processed'] += product_data['weight'] / 1000  # Convert to kg
        
        # Update material breakdown
        material = product_data['material']
        if material not in today_stats['materials_breakdown']:
            today_stats['materials_breakdown'][material] = 0
        today_stats['materials_breakdown'][material] += 1
        
        # Update category breakdown
        category = product_data['category']
        if category not in today_stats['categories_breakdown']:
            today_stats['categories_breakdown'][category] = 0
        today_stats['categories_breakdown'][category] += 1
        
        # Save updated stats
        os.makedirs("data", exist_ok=True)
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
            
    except Exception as e:
        print(f"Error updating admin stats: {e}")

def show_user_dashboard():
    session = get_session()
    st.title(f"♻️ Welcome, {session.username}!")
    st.subheader("🌱 Smart Recycling with AI-Powered Sustainability Analysis")
    
    # Display enhanced user stats in sidebar
    user_stats = get_user_stats(session.username)
    with st.sidebar:
        st.header("🏆 Your Impact Dashboard")
        st.metric("🎯 Green Points", user_stats['total_points'])
        st.metric("🌍 CO₂ Saved", f"{user_stats['total_carbon_saved']:.2f} kg")
        st.metric("📦 Items Recycled", user_stats['items_recycled'])
        st.metric("⚖️ Weight Recycled", f"{user_stats['total_weight_recycled']:.2f} kg")
        
        # Sustainability level
        if user_stats['items_recycled'] > 0:
            avg_sustainability = user_stats['sustainability_impact'] / user_stats['items_recycled']
            level = "🥇 Eco Champion" if avg_sustainability > 0.8 else "🥈 Green Hero" if avg_sustainability > 0.6 else "🥉 Earth Friend"
            st.success(f"**Level:** {level}")
        
        # Quick action button
        st.divider()
        if st.button("🔄 Refresh Stats", use_container_width=True):
            st.rerun()
    
    # Main dashboard tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📷 Scan & Dispose", "📊 Analytics", "🎁 Rewards", "📚 History"])
    
    with tab1:
        st.header("📷 Enhanced QR Code Scanner")
        
        # Verify dataset connection first
        st.write("### 📊 Dataset Connection Status")
        dataset = verify_dataset_connection()
        st.divider()
        
        # Sample data for testing (using your new dataset format)
        sample_products = [
            "ID:P1000,Cat:Produce,Name:Seasonal Fruits Small,Mat:plastic,Wt:193.7g,Carbon:0.232,Recycle:0.7,Points:18,Reuse:Clean thoroughly and recycle in plastic bin",
            "ID:P1001,Cat:Beverage,Name:Water Bottle Large,Mat:plastic,Wt:665.7g,Carbon:1.331,Recycle:0.8,Points:58,Reuse:Clean thoroughly and recycle in plastic bin",
            "ID:P1002,Cat:Meat,Name:Quality Beef Large,Mat:plastic,Wt:617.8g,Carbon:1.544,Recycle:0.6,Points:94,Reuse:Clean thoroughly and recycle in plastic bin"
        ]
        
        # Input method selection
        input_method = st.radio("Choose scanning method:", ["📷 Upload QR Image", "🔍 Search Dataset", "🔧 Manual Input", "🧪 Test Sample"])
        
        if input_method == "📷 Upload QR Image":
            st.write("### 📤 Upload QR Code Image")
            
            # Tips for better QR detection
            with st.expander("💡 Tips for Better QR Code Detection"):
                st.markdown("""
                **For best results:**
                - Ensure good lighting when taking the photo
                - Keep the QR code straight (not tilted)
                - Make sure the entire QR code is visible
                - Avoid shadows or reflections
                - Use high resolution images when possible
                - Keep the camera steady to avoid blur
                - Generate QR codes from your dataset using the QR generator script
                """)
            
            uploaded_file = st.file_uploader("Upload QR Code Image", 
                                           type=['png', 'jpg', 'jpeg', 'bmp', 'tiff'],
                                           help="Supported formats: PNG, JPG, JPEG, BMP, TIFF")
            
            if uploaded_file:
                if not PYZBAR_AVAILABLE:
                    st.error("❌ pyzbar not available. Please install: `pip install pyzbar`")
                    st.code("pip install pyzbar")
                else:
                    # Display uploaded image
                    image = Image.open(uploaded_file)
                    
                    col1, col2 = st.columns([1, 2])
                    
                    with col1:
                        st.image(image, caption="📱 Uploaded QR Code", width=300)
                        
                        # Show image properties
                        st.info(f"**Image Size:** {image.size[0]} x {image.size[1]}")
                        st.info(f"**Image Mode:** {image.mode}")
                    
                    with col2:
                        st.write("### 🔍 QR Detection Process")
                        
                        # Primary detection attempt
                        qr_data = extract_data_from_qr(image)
                        
                        # If primary fails, try alternative method
                        if not qr_data:
                            st.write("Trying alternative detection method...")
                            qr_data = alternative_qr_detection(image)
                        
                        if qr_data:
                            st.success("✅ QR Code Successfully Read!")
                            
                            # Parse product data
                            product_data = parse_qr_data(qr_data)
                            if product_data:
                                # Display QR contents and product info
                                display_qr_contents(qr_data, product_data)
                                
                                # Big disposal button
                                st.divider()
                                if st.button("♻️ **DISPOSE PRODUCT**", type="primary", use_container_width=True):
                                    process_disposal_and_update(product_data, session.username)
                            else:
                                st.error("❌ Could not parse QR code data")
                                st.write("Raw QR Data:", qr_data)
                        else:
                            st.error("❌ No QR code found in image")
                            
                            # Provide troubleshooting
                            st.write("### 🛠️ Troubleshooting")
                            st.info("""
                            **If QR detection failed, try:**
                            1. Use QR codes generated from your dataset (see QR generator script)
                            2. Use a clearer, higher resolution image
                            3. Ensure the QR code fills most of the image
                            4. Check that lighting is adequate
                            5. Make sure the QR code isn't damaged or distorted
                            6. Try using 'Search Dataset' or 'Manual Input' options
                            """)
                            
                            # Manual input as fallback
                            st.write("### 📝 Manual Input as Alternative")
                            qr_manual = st.text_area("Paste QR Code Data Here:", 
                                                    placeholder="If you can read the QR code data manually, paste it here...\nFormat: ID:P1000,Cat:Produce,Name:Product Name,Mat:plastic,Wt:100g,Carbon:0.5,Recycle:0.8,Points:20,Reuse:Instructions")
                            
                            if qr_manual and st.button("📝 Process Manual QR Data"):
                                product_data = parse_qr_data(qr_manual)
                                if product_data:
                                    display_qr_contents(qr_manual, product_data)
                                    if st.button("♻️ **PROCESS DISPOSAL**", type="primary", key="manual_disposal"):
                                        process_disposal_and_update(product_data, session.username)
        
        elif input_method == "🔍 Search Dataset":
            st.write("### 🔍 Search Products in Dataset")
            
            if dataset is not None and len(dataset) > 0:
                search_term = st.text_input("🔍 Search products:", 
                                          placeholder="Enter product name or ID...",
                                          help="Search through your actual dataset")
                
                if search_term:
                    filtered_df = search_product_in_dataset(search_term)
                    
                    if not filtered_df.empty:
                        st.write(f"Found {len(filtered_df)} products:")
                        
                        for idx, row in filtered_df.head(10).iterrows():  # Show max 10 results
                            with st.expander(f"📦 {row['product_name']} ({row['product_id']})"):
                                
                                # Create product data from dataset row
                                product_data = {
                                    'product_id': row['product_id'],
                                    'name': row['product_name'],
                                    'category': row['category'],
                                    'weight': row['package_weight'],
                                    'material': row['material_type'],
                                    'carbon_footprint': row.get('carbon_footprint'),
                                    'recyclability_score': row.get('recyclability_score'),
                                    'dataset_points': row.get('green_points', 0),
                                    'reuse_instructions': row.get('reuse_instructions', 'Clean and recycle properly')
                                }
                                
                                # Create fake QR data for display
                                fake_qr = (f"ID:{row['product_id']},"
                                         f"Cat:{row['category']},"
                                         f"Name:{row['product_name']},"
                                         f"Mat:{row['material_type']},"
                                         f"Wt:{row['package_weight']}g,"
                                         f"Carbon:{row.get('carbon_footprint', 0)},"
                                         f"Recycle:{row.get('recyclability_score', 0)},"
                                         f"Points:{row.get('green_points', 0)},"
                                         f"Reuse:{row.get('reuse_instructions', 'Clean and recycle properly')}")
                                
                                display_qr_contents(fake_qr, product_data)
                                
                                if st.button(f"♻️ Dispose {row['product_name']}", key=f"dispose_{idx}"):
                                    process_disposal_and_update(product_data, session.username)
                    else:
                        st.info("No products found matching your search.")
            else:
                st.error("Dataset not available. Please ensure your dataset file exists.")
        
        elif input_method == "🔧 Manual Input":
            st.write("### 📝 Manual Product Entry")
            with st.form("manual_input_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    product_name = st.text_input("Product Name", "Custom Product")
                    weight = st.number_input("Weight (grams)", min_value=1.0, value=100.0)
                    material = st.selectbox("Material", ["plastic", "glass", "metal", "paper", "cardboard"])
                
                with col2:
                    category = st.text_input("Category", "Custom")
                    carbon_footprint = st.number_input("Carbon Footprint (kg CO₂)", min_value=0.0, value=0.0, step=0.001)
                    recyclability_score = st.slider("Recyclability Score", 0.0, 1.0, 0.7, step=0.1)
                
                submitted = st.form_submit_button("♻️ **DISPOSE PRODUCT**", type="primary")
                
                if submitted:
                    product_data = {
                        'product_id': 'MANUAL',
                        'name': product_name,
                        'category': category,
                        'weight': weight,
                        'material': material,
                        'carbon_footprint': carbon_footprint if carbon_footprint > 0 else None,
                        'recyclability_score': recyclability_score,
                        'dataset_points': 0,
                        'reuse_instructions': 'Follow local recycling guidelines'
                    }
                    
                    # Create fake QR data for display
                    fake_qr = f"ID:MANUAL,Cat:{category},Name:{product_name},Mat:{material},Wt:{weight}g,Carbon:{carbon_footprint},Recycle:{recyclability_score}"
                    
                    display_qr_contents(fake_qr, product_data)
                    process_disposal_and_update(product_data, session.username)
        
        elif input_method == "🧪 Test Sample":
            st.write("### 🧪 Test with Sample Products")
            selected_sample = st.selectbox("Select Sample Product:", [
                "P1000 - Seasonal Fruits Small (plastic, 193.7g)",
                "P1001 - Water Bottle Large (plastic, 665.7g)", 
                "P1002 - Quality Beef Large (plastic, 617.8g)"
            ])
            
            sample_index = int(selected_sample[1:5]) - 1000  # Convert P1000 -> 0, P1001 -> 1, etc.
            
            if st.button("🧪 **TEST DISPOSAL**", type="primary", use_container_width=True):
                qr_data = sample_products[sample_index]
                product_data = parse_qr_data(qr_data)
                
                if product_data:
                    display_qr_contents(qr_data, product_data)
                    process_disposal_and_update(product_data, session.username)
    
    with tab2:
        st.header("📊 Your Recycling Analytics")
        
        if user_stats['items_recycled'] > 0:
            # Recent activity chart
            history = user_stats['recycling_history']
            if history:
                df_history = pd.DataFrame(history)
                df_history['date'] = pd.to_datetime(df_history['timestamp']).dt.date
                
                # Daily recycling activity
                daily_counts = df_history.groupby('date').size()
                st.subheader("📈 Daily Recycling Activity")
                st.line_chart(daily_counts)
                
                # Material breakdown
                st.subheader("🧪 Materials Recycled")
                material_counts = df_history['material'].value_counts()
                st.bar_chart(material_counts)
                
                # Carbon impact over time
                st.subheader("🌍 Carbon Impact Timeline")
                carbon_timeline = df_history.groupby('date')['carbon_footprint'].sum()
                st.area_chart(carbon_timeline)
        else:
            st.info("Start recycling to see your analytics here!")
    
    with tab3:
        st.header("🎁 Available Rewards")
        
        current_points = user_stats['total_points']
        available_vouchers = calculate_enhanced_rewards(current_points)
        
        if available_vouchers:
            st.success(f"🎯 You have {current_points} points available!")
            
            for voucher in available_vouchers:
                col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                
                with col1:
                    st.write(f"**{voucher['name']}**")
                with col2:
                    st.write(f"₹{voucher['value']}")
                with col3:
                    st.write(f"{voucher['points_required']} pts")
                with col4:
                    if st.button(f"Redeem", key=f"redeem_{voucher['name']}"):
                        st.success(f"Redeemed {voucher['name']}! (Feature in development)")
        else:
            st.info("Keep recycling to earn reward points!")
            
            # Show next reward target
            next_reward_points = 75  # Coffee voucher
            points_needed = next_reward_points - current_points
            if points_needed > 0:
                st.write(f"**Next reward in {points_needed} points!** ☕")
                progress = current_points / next_reward_points
                st.progress(min(progress, 1.0))
    
    with tab4:
        st.header("📚 Recycling History")
        
        history = user_stats['recycling_history']
        if history:
            # Convert to DataFrame for better display
            df_history = pd.DataFrame(history)
            df_history['timestamp'] = pd.to_datetime(df_history['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
            
            # Display recent transactions
            st.subheader("Recent Transactions")
            display_columns = ['timestamp', 'product_name', 'category', 'material', 'weight', 
                             'carbon_footprint', 'recyclability_score', 'green_points']
            available_columns = [col for col in display_columns if col in df_history.columns]
            st.dataframe(df_history[available_columns].sort_values('timestamp', ascending=False), 
                        use_container_width=True)
            
            # Summary stats
            st.subheader("📊 Summary Statistics")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Most Recycled Material", df_history['material'].mode()[0].title())
            with col2:
                st.metric("Avg Points per Item", f"{df_history['green_points'].mean():.0f}")
            with col3:
                st.metric("Best Single Contribution", f"{df_history['green_points'].max()} pts")
            with col4:
                st.metric("Total Transactions", len(df_history))
        else:
            st.info("No recycling history yet. Start scanning products to see your history here!")
