import streamlit as st
import sys
import os

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.session_state import get_session, clear_session
from app.login import show_login
from app.register import show_register
from app.user_dashboard import show_user_dashboard
from app.admin_dashboard import show_admin_dashboard

# Page configuration
st.set_page_config(
    page_title="♻️ RVM System - Smart Recycling",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main application function"""
    session = get_session()
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        padding: 1rem 0;
        background: linear-gradient(90deg, #1e88e5 0%, #43a047 100%);
        color: white;
        border-radius: 10px;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-container {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #43a047;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown('<div class="main-header"><h2>♻️ RVM System</h2><p>Smart Recycling Platform</p></div>', 
                   unsafe_allow_html=True)
        
        st.divider()
        
        if not session.logged_in:
            st.info("🔐 Please login or register to continue")
            page = st.radio("📋 Navigation", ["🔐 Login", "📝 Register"], 
                           index=0, key="nav_radio")
            
            # Show some system info
            st.divider()
            st.markdown("### 🌱 About RVM System")
            st.markdown("""
            - **♻️ Smart Recycling**: AI-powered sustainability analysis
            - **🎯 Green Points**: Earn rewards for recycling
            - **🌍 Carbon Tracking**: Monitor your environmental impact
            - **📊 Analytics**: Track your recycling progress
            """)
            
        else:
            # User is logged in
            st.success(f"👋 Welcome, **{session.username}**!")
            st.info(f"**Role:** {session.role.title()}")
            
            # Quick stats for logged-in users
            if session.role == "user":
                try:
                    from utils.green_points import get_user_stats
                    user_stats = get_user_stats(session.username)
                    
                    st.markdown("### 🏆 Quick Stats")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("🎯 Points", user_stats['total_points'])
                        st.metric("📦 Items", user_stats['items_recycled'])
                    with col2:
                        st.metric("🌍 CO₂ Saved", f"{user_stats['total_carbon_saved']:.1f}kg")
                        st.metric("⚖️ Weight", f"{user_stats['total_weight_recycled']:.1f}kg")
                        
                except Exception as e:
                    st.info("Stats will appear after your first recycling activity.")
            
            st.divider()
            
            # Logout button
            if st.button("🚪 Logout", use_container_width=True, type="secondary"):
                clear_session()
                st.success("Logged out successfully!")
                st.rerun()
    
    # Main content area
    if not session.logged_in:
        # Authentication pages
        if page == "🔐 Login":
            show_login()
        elif page == "📝 Register":
            show_register()
    else:
        # Dashboard pages
        try:
            if session.role == "admin":
                show_admin_dashboard()
            else:
                show_user_dashboard()
        except Exception as e:
            st.error(f"Error loading dashboard: {e}")
            st.info("Please try logging out and logging back in.")
            
            if st.button("🔄 Reset Session"):
                clear_session()
                st.rerun()

if __name__ == "__main__":
    main()
