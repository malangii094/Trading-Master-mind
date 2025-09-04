import streamlit as st
import pandas as pd
import json
import requests
from pathlib import Path

# ---------------- FILES ----------------
PAID_USERS_FILE = Path("paid_users.json")
PENDING_PAYMENTS_FILE = Path("payments_pending.csv")

if not PAID_USERS_FILE.exists():
    PAID_USERS_FILE.write_text("[]")
if not PENDING_PAYMENTS_FILE.exists():
    pd.DataFrame(columns=["Name","Phone","TXID"]).to_csv(PENDING_PAYMENTS_FILE,index=False)

# ---------------- DATA FUNCTIONS ----------------
def load_paid_users():
    with open(PAID_USERS_FILE,"r") as f:
        return json.load(f)

def save_paid_users(users):
    with open(PAID_USERS_FILE,"w") as f:
        json.dump(users,f,indent=4)

def load_pending_payments():
    return pd.read_csv(PENDING_PAYMENTS_FILE)

def save_pending_payments(df):
    df.to_csv(PENDING_PAYMENTS_FILE,index=False)

# ---------------- STREAMLIT APP ----------------
st.set_page_config(page_title="Premium Trading App", layout="wide")
mode = st.sidebar.radio("Select Mode", ["User","Admin"])

# ---------------- USER MODE ----------------
if mode=="User":
    st.title("💰 Premium Trading User Access")
    st.subheader("Submit Payment / Check Access")
    with st.form("payment_form"):
        name = st.text_input("Name").strip()
        phone = st.text_input("Phone").strip()
        txid = st.text_input("Transaction ID").strip()
        submit = st.form_submit_button("Submit Payment")

    paid_users = load_paid_users()
    paid_phones = [u['Phone'] for u in paid_users]

    if submit:
        if not name or not phone or not txid:
            st.error("❌ All fields are required")
        elif phone in paid_phones:
            st.success("✅ You are already verified! You can view trading data below.")
        else:
            pending_df = load_pending_payments()
            new_row = pd.DataFrame([{"Name":name,"Phone":phone,"TXID":txid}])
            pending_df = pd.concat([pending_df,new_row],ignore_index=True)
            save_pending_payments(pending_df)
            st.info("💳 Payment submitted! Waiting for admin verification.")

    st.markdown("---")
    st.subheader("📊 Binance 24hr Ticker Data")

    if phone in paid_phones:
        try:
            response = requests.get("https://api.binance.com/api/v3/ticker/24hr",timeout=10)
            data = response.json()
            df = pd.DataFrame(data)[["symbol","priceChangePercent","lastPrice","volume"]]
            df.columns = ["Symbol","Change (%)","Last Price","Volume"]
            search_symbol = st.text_input("Search Symbol (e.g., BTCUSDT)")
            if search_symbol:
                df = df[df["Symbol"].str.contains(search_symbol.upper())]
            st.dataframe(df,use_container_width=True)
        except:
            st.error("❌ Failed to fetch Binance data. Try again later.")
    else:
        st.warning("⚠️ Verify your payment to view trading data.")

# ---------------- ADMIN MODE ----------------
else:
    st.title("🛠 Admin Panel")
    admin_password = "Irfanh@iderq123"  # Change this password

    password = st.text_input("Enter admin password", type="password")
    if password == admin_password:
        st.success("🔑 Admin logged in!")
        pending_df = load_pending_payments()
        st.subheader("🕒 Pending Payments")
        st.dataframe(pending_df,use_container_width=True)

        st.subheader("✅ Verify Users")
        selected_indices = st.multiselect("Select rows to verify", pending_df.index)
        if st.button("Verify Selected Users"):
            if selected_indices:
                verified_users = load_paid_users()
                for i in selected_indices:
                    user = pending_df.loc[i].to_dict()
                    verified_users.append(user)
                save_paid_users(verified_users)
                pending_df = pending_df.drop(selected_indices)
                save_pending_payments(pending_df)
                st.success("🎉 Selected users verified!")
            else:
                st.warning("⚠️ No users selected.")
    elif password:
        st.warning("❌ Enter correct admin password.")
