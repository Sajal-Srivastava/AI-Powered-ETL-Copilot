"""Authentication utilities for the Streamlit frontend."""
from __future__ import annotations

import streamlit as st


def check_authentication() -> bool:
    """Return True if user has a valid session token."""
    return bool(st.session_state.get("token"))


def login_page() -> None:
    """Render the login / register page."""
    st.markdown("""
    <style>
    .stApp { background: linear-gradient(135deg,#0a0f1e 0%,#1e1b4b 100%); }
    h1,h2,h3 { color:#c7d2fe !important; }
    p,span,label { color:#94a3b8; }
    .stButton>button { background:linear-gradient(135deg,#6366f1,#4f46e5); color:white!important; border:none; border-radius:8px; font-weight:600; padding:0.6rem 1rem; transition:all 0.2s; }
    .stButton>button:hover { opacity:0.85; transform:translateY(-1px); box-shadow:0 4px 15px rgba(99,102,241,.4); }
    .stTextInput input { background:#1e293b!important; color:#e2e8f0!important; border:1px solid #334155!important; border-radius:8px!important; }
    .stTabs [data-baseweb="tab-list"] { background:#1e293b; border-radius:8px; }
    .stTabs [aria-selected="true"] { background:#4f46e5!important; color:white!important; }
    .login-card { max-width:460px; margin:0 auto; }
    .cred-box { background:#1e293b; border:1px solid #4338ca; border-radius:10px; padding:1rem 1.2rem; margin-top:0.5rem; }
    </style>
    """, unsafe_allow_html=True)

    # Centered layout
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.markdown("""
        <div style="text-align:center; padding:2rem 0 1rem 0;">
          <div style="font-size:3.5rem">⚡</div>
          <h1 style="font-size:1.8rem; margin:0.3rem 0;">AI-Powered ETL Copilot</h1>
          <p style="color:#6366f1; font-size:1rem; margin-top:0.3rem;">
            Enterprise-grade AI data engineering
          </p>
        </div>
        """, unsafe_allow_html=True)

        tab_login, tab_register = st.tabs(["🔐  Sign In", "📝  Create Account"])

        with tab_login:
            st.markdown("<br>", unsafe_allow_html=True)
            username = st.text_input("Username or Email", key="login_username", placeholder="admin")
            password = st.text_input("Password", type="password", key="login_password", placeholder="••••••••••")
            st.markdown("<br>", unsafe_allow_html=True)

            if st.button("Sign In →", use_container_width=True, key="login_btn"):
                if not username or not password:
                    st.error("Please enter your username and password.")
                else:
                    client = st.session_state.api_client
                    with st.spinner("Authenticating…"):
                        result = client.login(username, password)
                    if result and "access_token" in result:
                        st.session_state["token"] = result["access_token"]
                        st.session_state["refresh_token"] = result.get("refresh_token")
                        me = client.get_me()
                        if me:
                            st.session_state["username"] = me.get("username", username)
                            st.session_state["user_role"] = me.get("role", "analyst")
                            st.session_state["user_id"] = me.get("id")
                        st.success("Welcome back!")
                        st.rerun()
                    else:
                        st.error("Invalid credentials. Please try again.")

        with tab_register:
            st.markdown("<br>", unsafe_allow_html=True)
            reg_username = st.text_input("Username", key="reg_username", placeholder="john_doe",
                help="Letters, numbers, _ and - only. No spaces.")
            reg_email    = st.text_input("Email", key="reg_email", placeholder="you@company.com")
            reg_password = st.text_input("Password", type="password", key="reg_password", placeholder="Min 8 chars, 1 uppercase, 1 digit",
                help="Example: MyPass1!")
            reg_fullname = st.text_input("Full Name (optional)", key="reg_fullname", placeholder="John Doe")
            st.markdown("<br>", unsafe_allow_html=True)

            if st.button("Create Account →", use_container_width=True, key="reg_btn"):
                if not all([reg_username, reg_email, reg_password]):
                    st.error("Username, email, and password are required.")
                else:
                    import re
                    if not re.match(r"^[a-zA-Z0-9_\-]+$", reg_username):
                        st.error("Username: letters, numbers, _ and - only (no spaces or dots).")
                    else:
                        client = st.session_state.api_client
                        result = client.register(reg_username, reg_email, reg_password)
                        if result and "id" in result:
                            st.success("Account created! Switch to Sign In to log in.")
                        elif result is None:
                            st.error("Registration failed — see the error above for details.")

        # ── Demo credentials ──────────────────────────────────
        st.markdown("""
        <div class="cred-box">
          <p style="color:#818cf8; font-weight:600; margin:0 0 0.5rem 0;">🎯 Demo Accounts (click to fill)</p>
        </div>
        """, unsafe_allow_html=True)

        dc1, dc2 = st.columns(2)
        with dc1:
            if st.button("⚡ Admin\nadmin / AdminPass123!", use_container_width=True, key="demo_admin"):
                st.session_state["login_username"] = "admin"
                st.session_state["login_password"] = "AdminPass123!"
                st.rerun()
        with dc2:
            if st.button("🔧 Engineer\nengineer / EngineerPass123!", use_container_width=True, key="demo_eng"):
                st.session_state["login_username"] = "engineer"
                st.session_state["login_password"] = "EngineerPass123!"
                st.rerun()


    tab_login, tab_register = st.tabs(["🔐 Login", "📝 Register"])

    with tab_login:
        st.subheader("Sign In")
        username = st.text_input("Username or Email", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login", use_container_width=True, key="login_btn"):
            if not username or not password:
                st.error("Please enter username/email and password.")
                return
            client = st.session_state.api_client
            result = client.login(username, password)
            if result and "access_token" in result:
                st.session_state["token"] = result["access_token"]
                st.session_state["refresh_token"] = result.get("refresh_token")
                me = client.get_me()
                if me:
                    st.session_state["username"] = me.get("username", username)
                    st.session_state["user_role"] = me.get("role", "analyst")
                    st.session_state["user_id"] = me.get("id")
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid credentials. Please try again.")

    with tab_register:
        st.subheader("Create Account")
        reg_username = st.text_input(
            "Username",
            key="reg_username",
            help="Letters, numbers, underscores and hyphens only (e.g. john_doe)",
        )
        reg_email = st.text_input("Email", key="reg_email")
        reg_password = st.text_input(
            "Password",
            type="password",
            key="reg_password",
            help="Min 8 chars, must include uppercase letter and digit (e.g. MyPass1!)",
        )
        reg_fullname = st.text_input("Full Name (optional)", key="reg_fullname")

        if st.button("Register", use_container_width=True, key="reg_btn"):
            if not all([reg_username, reg_email, reg_password]):
                st.error("Username, email, and password are required.")
                return
            import re
            if not re.match(r"^[a-zA-Z0-9_\-]+$", reg_username):
                st.error("Username may only contain letters, numbers, underscores ( _ ) and hyphens ( - ). No spaces or dots.")
                return
            client = st.session_state.api_client
            result = client.register(reg_username, reg_email, reg_password)
            if result and "id" in result:
                st.success("Account created! Please login.")
            else:
                if result is None:
                    st.error("Registration failed — check the error above for details.")

    # Demo credentials notice
    st.markdown("---")
    st.info("**Demo credentials:** `admin` / `AdminPass123!`  |  Engineer: `engineer` / `EngineerPass123!`")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⚡ Fill Admin credentials", use_container_width=True):
            st.session_state["login_username"] = "admin"
            st.session_state["login_password"] = "AdminPass123!"
            st.rerun()
    with col2:
        if st.button("🔧 Fill Engineer credentials", use_container_width=True):
            st.session_state["login_username"] = "engineer"
            st.session_state["login_password"] = "EngineerPass123!"
            st.rerun()
