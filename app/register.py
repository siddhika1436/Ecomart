import streamlit as st
from utils.db import register_user

def show_register():
    st.title("📝 User Registration")
    
    with st.form("register_form"):
        username = st.text_input("Username", placeholder="Choose a username")
        password = st.text_input("Password", type="password", placeholder="Create a password")
        confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
        role = st.selectbox("Role", ["user", "admin"], index=0)
        submitted = st.form_submit_button("Register")
        
        if submitted:
            if not username or not password or not confirm_password:
                st.error("Please fill in all fields")
                return
            
            if password != confirm_password:
                st.error("Passwords do not match")
                return
            
            if len(password) < 6:
                st.error("Password must be at least 6 characters long")
                return
            
            if register_user(username, password, role):
                st.success("Registration successful! Please login.")
            else:
                st.error("Username already exists. Please choose a different username.")
