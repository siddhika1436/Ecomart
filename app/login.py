import streamlit as st
from utils.db import authenticate_user
from app.session_state import get_session

def show_login():
    st.title("🔐 Login to RVM System")
    
    with st.form("login_form"):
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            if not username or not password:
                st.error("Please fill in all fields")
                return
            
            user = authenticate_user(username, password)
            if user:
                session = get_session()
                session.logged_in = True
                session.username = username
                session.role = user['role']
                st.success(f"Welcome {username}!")
                st.rerun()
            else:
                st.error("Invalid username or password")
