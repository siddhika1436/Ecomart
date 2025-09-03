import streamlit as st
import pandas as pd
import os
from app.session_state import get_session
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json

def get_daily_admin_stats():
    """Get today's admin statistics"""
    try:
        stats_file = "data/daily_admin_stats.json"
        if os.path.exists(stats_file):
            with open(stats_file, 'r') as f:
                stats = json.load(f)
            
            today = datetime.now().strftime("%Y-%m-%d")
            return stats.get(today, {
                'products_disposed': 0,
                'total_carbon_reduced': 0,
                'total_points_issued': 0,
                'total_weight_processed': 0,
                'materials_breakdown': {},
                'categories_breakdown': {}
            })
        return {
            'products_disposed': 0,
            'total_carbon_reduced': 0,
            'total_points_issued': 0,
            'total_weight_processed': 0,
            'materials_breakdown': {},
            'categories_breakdown': {}
        }
    except Exception as e:
        print(f"Error loading daily stats: {e}")
        return {}

def show_admin_dashboard():
    session = get_session()
    st.title(f"🛠️ Admin Dashboard - Welcome {session.username}")
    
    # Get today's statistics
    today_stats = get_daily_admin_stats()
    
    # Today's Statistics Row
    st.subheader("📅 Today's Activity")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📦 Products Disposed Today", 
                 today_stats.get('products_disposed', 0),
                 help="Products disposed today")
    
    with col2:
        st.metric("🌍 Carbon Reduced Today", 
                 f"{today_stats.get('total_carbon_reduced', 0):.2f} kg CO₂",
                 help="Carbon footprint reduced today")
    
    with col3:
        st.metric("⭐ Points Issued Today", 
                 f"{today_stats.get('total_points_issued', 0):,}",
                 help="Green points issued today")
    
    with col4:
        st.metric("⚖️ Weight Processed Today", 
                 f"{today_stats.get('total_weight_processed', 0):.2f} kg",
                 help="Total weight processed today")
    
    st.divider()
    
    # Overall System Statistics
    st.subheader("📊 Overall System Statistics")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        product_count = get_product_count()
        st.metric("📊 Total Products", f"{product_count:,}", help="Products in database")
    
    with col2:
        user_count = get_user_count()
        st.metric("👥 Registered Users", user_count, help="Total registered users")
    
    with col3:
        total_carbon = get_total_carbon_saved()
        st.metric("🌍 Total Carbon Saved", f"{total_carbon:.2f} kg CO₂", help="All-time carbon footprint reduced")
    
    with col4:
        total_points = get_total_points_issued()
        st.metric("⭐ Total Points Issued", f"{total_points:,}", help="All-time green points issued")
    
    st.divider()
    
    # Enhanced admin actions
    st.subheader("📋 Admin Control Panel")
    
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Live Analytics", "👥 User Management", "🔧 System Settings", "🌱 Environmental Impact"])
    
    with tab1:
        show_live_analytics(today_stats)
    
    with tab2:
        show_enhanced_user_management()
    
    with tab3:
        show_enhanced_system_settings()
    
    with tab4:
        show_environmental_impact()

def show_live_analytics(today_stats):
    """Show real-time analytics including today's activity"""
    st.write("### 📊 Today's Disposal Analytics")
    
    if today_stats.get('products_disposed', 0) > 0:
        # Today's material breakdown
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Today's Materials Processed**")
            materials = today_stats.get('materials_breakdown', {})
            if materials:
                fig = px.pie(values=list(materials.values()), 
                           names=[mat.title() for mat in materials.keys()],
                           title="Material Distribution Today")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No materials data for today")
        
        with col2:
            st.write("**Today's Categories Processed**")
            categories = today_stats.get('categories_breakdown', {})
            if categories:
                fig = px.bar(x=list(categories.keys()), 
                           y=list(categories.values()),
                           title="Category Distribution Today")
                fig.update_layout(xaxis_title="Category", yaxis_title="Count")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No categories data for today")
        
        # Today's impact summary
        st.write("### 🌱 Today's Environmental Impact")
        impact_col1, impact_col2, impact_col3 = st.columns(3)
        
        with impact_col1:
            carbon_today = today_stats.get('total_carbon_reduced', 0)
            car_miles = carbon_today * 2.31
            st.success(f"**🚗 Car Miles Avoided:** {car_miles:.1f} miles")
        
        with impact_col2:
            trees_equivalent = carbon_today / 21.77
            st.success(f"**🌳 Trees Planted Equivalent:** {trees_equivalent:.2f} trees")
        
        with impact_col3:
            energy_saved = carbon_today * 1.2
            st.success(f"**⚡ Energy Equivalent:** {energy_saved:.1f} kWh")
    else:
        st.info("No disposal activity recorded today yet.")
    
    st.divider()
    
    # Historical analytics
    show_historical_analytics()
    
    # User activity analytics
    st.subheader("👥 User Activity Analytics")
    show_user_activity_analytics()

def show_historical_analytics():
    """Show historical analytics from daily stats"""
    try:
        stats_file = "data/daily_admin_stats.json"
        if os.path.exists(stats_file):
            with open(stats_file, 'r') as f:
                all_stats = json.load(f)
            
            if all_stats:
                st.write("### 📈 Historical Trends")
                
                # Prepare data for charts
                dates = []
                products_disposed = []
                carbon_reduced = []
                points_issued = []
                
                for date, stats in all_stats.items():
                    dates.append(pd.to_datetime(date))
                    products_disposed.append(stats.get('products_disposed', 0))
                    carbon_reduced.append(stats.get('total_carbon_reduced', 0))
                    points_issued.append(stats.get('total_points_issued', 0))
                
                if dates:
                    # Create historical charts
                    hist_col1, hist_col2 = st.columns(2)
                    
                    with hist_col1:
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(x=dates, y=products_disposed, 
                                               mode='lines+markers', name='Products Disposed'))
                        fig.update_layout(title="Daily Products Disposed", 
                                        xaxis_title="Date", yaxis_title="Products")
                        st.plotly_chart(fig, use_container_width=True)
                    
                    with hist_col2:
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(x=dates, y=carbon_reduced, 
                                               mode='lines+markers', name='Carbon Reduced'))
                        fig.update_layout(title="Daily Carbon Footprint Reduced", 
                                        xaxis_title="Date", yaxis_title="kg CO₂")
                        st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading historical analytics: {e}")

def get_product_count():
    """Get total number of products in dataset"""
    try:
        if os.path.exists("data/zero_print_dataset.csv"):
            df = pd.read_csv("data/zero_print_dataset.csv")
            return len(df)
        return 0
    except:
        return 0

def get_user_count():
    """Get total number of registered users"""
    try:
        with open("data/users.json", 'r') as f:
            data = json.load(f)
            return len(data.get("users", []))
    except:
        return 0

def get_total_carbon_saved():
    """Calculate total carbon footprint saved by all users"""
    try:
        with open("data/user_points.json", 'r') as f:
            data = json.load(f)
            total = 0
            for user_data in data.values():
                total += user_data.get('total_carbon_saved', 0)
            return total
    except:
        return 0

def get_total_points_issued():
    """Calculate total points issued to all users"""
    try:
        with open("data/user_points.json", 'r') as f:
            data = json.load(f)
            total = 0
            for user_data in data.values():
                total += user_data.get('total_points', 0)
            return total
    except:
        return 0

def show_user_activity_analytics():
    """Show analytics about user recycling activities"""
    try:
        with open("data/user_points.json", 'r') as f:
            data = json.load(f)
        
        if not data:
            st.info("No user activity data available yet.")
            return
        
        # Prepare data for visualization
        user_stats = []
        all_transactions = []
        
        for username, user_data in data.items():
            user_stats.append({
                'Username': username,
                'Total Points': user_data.get('total_points', 0),
                'Items Recycled': len(user_data.get('recycling_history', [])),
                'Carbon Saved (kg)': user_data.get('total_carbon_saved', 0),
                'Weight Recycled (kg)': user_data.get('total_weight_recycled', 0)
            })
            
            # Collect all transactions
            for transaction in user_data.get('recycling_history', []):
                transaction['username'] = username
                all_transactions.append(transaction)
        
        if user_stats:
            user_df = pd.DataFrame(user_stats)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Top Users by Points**")
                top_users = user_df.nlargest(5, 'Total Points')
                fig = px.bar(top_users, x='Username', y='Total Points')
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.write("**Top Users by Carbon Saved**")
                top_carbon_users = user_df.nlargest(5, 'Carbon Saved (kg)')
                fig = px.bar(top_carbon_users, x='Username', y='Carbon Saved (kg)')
                st.plotly_chart(fig, use_container_width=True)
            
            st.write("**User Statistics Table**")
            st.dataframe(user_df, use_container_width=True)
        
        # Transaction timeline
        if all_transactions:
            st.write("**Recent Recycling Activity Timeline**")
            trans_df = pd.DataFrame(all_transactions[-50:])  # Last 50 transactions
            if 'timestamp' in trans_df.columns:
                trans_df['date'] = pd.to_datetime(trans_df['timestamp']).dt.date
                daily_activity = trans_df.groupby('date').size().reset_index(name='transactions')
                fig = px.line(daily_activity, x='date', y='transactions')
                fig.update_layout(xaxis_title="Date", yaxis_title="Number of Transactions")
                st.plotly_chart(fig, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading user activity data: {e}")

def show_enhanced_user_management():
    """Show enhanced user management interface"""
    try:
        with open("data/users.json", 'r') as f:
            data = json.load(f)
            users = data.get("users", [])
        
        if users:
            # Create enhanced user display with activity data
            user_display = []
            
            # Load user activity data
            try:
                with open("data/user_points.json", 'r') as f:
                    activity_data = json.load(f)
            except:
                activity_data = {}
            
            for user in users:
                username = user["username"]
                user_activity = activity_data.get(username, {})
                
                user_display.append({
                    "Username": username,
                    "Role": user["role"],
                    "Total Points": user_activity.get('total_points', 0),
                    "Items Recycled": len(user_activity.get('recycling_history', [])),
                    "Carbon Saved (kg)": round(user_activity.get('total_carbon_saved', 0), 3),
                    "Last Activity": user_activity.get('recycling_history', [{}])[-1].get('timestamp', 'Never')[:10] if user_activity.get('recycling_history') else 'Never'
                })
            
            df = pd.DataFrame(user_display)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No users registered yet.")
    
    except Exception as e:
        st.error(f"Unable to load user data: {e}")

def show_enhanced_system_settings():
    """Show enhanced system settings"""
    st.subheader("🔧 System Status & Settings")
    
    # Model status
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**AI Model Status**")
        
        # Check for sustainability model
        if os.path.exists("data/sustainability_model.pkl"):
            st.success("✅ Sustainability AI model is loaded")
        else:
            st.warning("⚠️ Sustainability AI model not found")
            if st.button("Train Sustainability Model"):
                st.info("Training sustainability model... (This would trigger model training)")
        
        # Check for individual models
        if os.path.exists("data/carbon_model.pkl"):
            st.success("✅ Carbon prediction model available")
        else:
            st.warning("⚠️ Carbon prediction model not found")
    
    with col2:
        st.write("**Data Status**")
        
        if os.path.exists("data/users.json"):
            st.success("✅ User database is available")
        else:
            st.warning("⚠️ User database not found")
        
        if os.path.exists("data/zero_print_dataset.csv"):
            st.success("✅ Product dataset is available")
            try:
                df = pd.read_csv("data/zero_print_dataset.csv")
                st.info(f"📊 Dataset contains {len(df)} products")
            except:
                pass
        else:
            st.warning("⚠️ Product dataset not found")
        
        if os.path.exists("data/user_points.json"):
            st.success("✅ User points database is available")
        else:
            st.info("ℹ️ User points database will be created automatically")

def show_environmental_impact():
    """Show comprehensive environmental impact analysis"""
    st.subheader("🌱 Environmental Impact Dashboard")
    
    # Load data for insights
    try:
        with open("data/user_points.json", 'r') as f:
            user_data = json.load(f)
        
        if user_data:
            # Calculate system-wide metrics
            total_carbon_saved = sum(data.get('total_carbon_saved', 0) for data in user_data.values())
            total_weight_recycled = sum(data.get('total_weight_recycled', 0) for data in user_data.values())
            total_items = sum(len(data.get('recycling_history', [])) for data in user_data.values())
            
            # Display key environmental metrics
            env_col1, env_col2, env_col3, env_col4 = st.columns(4)
            
            with env_col1:
                st.metric("🌍 Total CO₂ Prevented", f"{total_carbon_saved:.2f} kg")
                
            with env_col2:
                st.metric("⚖️ Waste Diverted", f"{total_weight_recycled:.2f} kg")
                
            with env_col3:
                st.metric("📦 Items Processed", f"{total_items:,}")
                
            with env_col4:
                if total_items > 0:
                    avg_carbon_per_item = total_carbon_saved / total_items
                    st.metric("🎯 Avg Impact/Item", f"{avg_carbon_per_item:.3f} kg CO₂")
            
            # Environmental equivalencies
            st.subheader("🌿 Environmental Impact Equivalencies")
            
            equiv_col1, equiv_col2 = st.columns(2)
            
            with equiv_col1:
                # Car miles equivalent
                car_miles = total_carbon_saved * 2.31
                st.success(f"**🚗 Equivalent to avoiding:** {car_miles:.1f} miles of car travel")
                
                # Tree planting equivalent
                trees = total_carbon_saved / 21.77
                st.success(f"**🌳 Equivalent to planting:** {trees:.1f} trees")
            
            with equiv_col2:
                # Energy equivalent
                kwh_saved = total_carbon_saved * 1.2
                st.success(f"**⚡ Energy equivalent:** {kwh_saved:.1f} kWh saved")
                
                # Landfill diversion
                st.success(f"**🗑️ Waste diverted from landfill:** {total_weight_recycled:.2f} kg")
            
        else:
            st.info("No environmental impact data available yet.")
            
    except Exception as e:
        st.error(f"Error loading environmental impact data: {e}")
