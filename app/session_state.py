import streamlit as st

def get_session():
    """Initialize and return session state"""
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.username = None
        st.session_state.role = None
    return st.session_state

def clear_session():
    """Clear all session data"""
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None
