import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# --- PREMISUM UI/UX CONFIGURATION ---
st.set_page_config(page_title="Interior Projects | Attendance Verifier", layout="wide", page_icon="🏗️")

# Custom CSS for Professional Look
st.markdown("""
    <style>
    .main { background-color: #1a1a1a; color: #ffffff; }
    .stMetric { background-color: #262626; padding: 20px; border-radius: 15px; border-left: 5px solid #D4AF37; box-shadow: 0 4px 15px rgba(0,0,0,0.3); }
    .stButton>button { background: linear-gradient(45deg, #D4AF37, #B8962E); color: black; border: none; font-weight: bold; border-radius: 8px; width: 100%; transition: 0.3s; }
    .stButton>button:hover { transform: scale(1.02); box-shadow: 0 0 15px #D4AF37; }
    h1, h2, h3 { color: #D4AF37 !important; font-family: 'Segoe UI', sans-serif; }
    .stDataFrame { border: 1px solid #D4AF37; border-radius: 10px; overflow: hidden; }
    </style>
""", unsafe_allow_html=True)

# --- ADVANCED HAJRI ENGINE (BASED ON YOUR NOTES) ---
def calculate_hajri_logic(row):
    try:
        # Columns from your sheet
        in_t = str(row['A. InTime']).strip()[:5]
        out_t = str(row['A.OutTime']).strip()[:5]
        name = str(row.get('Employee Name', '')).lower()
        
        # Staff/Kitchen Exception Rule
        if any(keyword in name for keyword in ['cook', 'kitchen', 'cleaning', 'staff']):
            return 1.0, "Fixed (Staff/Kitchen)"

        # Handle Missing Punches (like 14-Sep in your sheet)
        if in_t in ['00:00', 'nan', ''] or out_t in ['00:00', 'nan', '']:
            return 0.0, "❌ Missing Punch"

        fmt = '%H:%M'
        t_in = datetime.strptime(in_t, fmt)
        t_out = datetime.strptime(out_t, fmt)
        if t_out < t_in: t_out += timedelta(days=1)
        out_h = t_out.hour if t_out.day == t_in.day else t_out.hour + 24

        # Rules as per Handwritten Notes
        if 7 <= t_in.hour <= 10: # Morning Shift
            if 13 <= out_h < 15: return 0.5, "Half Day (0.5 P)" #
            elif 17 <= out_h < 18.5: return 1.0, "Full Day (1.0 P)" #
            elif 19 <= out_h < 21: return 1.5, "OT (1.5 P)" #
            elif 21.5 <= out_h < 23.5: return 2.0, "Double (2.0 P)" #
            elif 25 <= out_h < 27: return 3.0, "Triple (3.0 P)" #
            elif out_h >= 28: return 4.0, "Marathon (4.0 P)" #
        
        # Night Shift Only Rule
        elif 17 <= t_in.hour <= 19: 
            if 29 <= out_h <= 30.5: return 2.0, "Full Night (2.0 P)" #
            elif 25 <= out_h <= 26.5: return 1.0, "Half Night (1.0 P)" #

        return 1.0, "Standard"
    except: return 0.0, "Format Error"

# --- MAIN INTERFACE ---
st.title("🏗️ Interior Projects: Attendance Verifier")
st.write("Professional Labour Hajri Management System")

with st.sidebar:
    st.header("🏢 Project Setup")
    project = st.text_input("Site Name", "Mumbai Elite Site")
    st.markdown("---")
    st.info("The system automatically applies 0.5P to 4.0P rules based on your site notes.")

file = st.file_uploader("Upload Daily Biometric Export (Excel/CSV)", type=['xlsx', 'csv'])

if file:
    df = pd.read_excel(file) if 'xlsx' in file.name else pd.read_csv(file)
    df.columns = df.columns.str.strip()
    
    # Run Engine
    results = df.apply(calculate_hajri_logic, axis=1, result_type='expand')
    df['Hajri_P'] = results[0]
    df['Status_Remark'] = results[1]

    # Display Metrics
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Labours", len(df))
    c2.metric("Total Hajri Units (P)", f"{df['Hajri_P'].sum()}")
    c3.metric("Action Required", len(df[df['Hajri_P']==0]), delta_color="inverse")

    st.subheader("📋 Verified Attendance Sheet")
    st.write("Review the calculations below. You can manually edit the 'Hajri_P' column if needed.")
    
    # Highlight Errors in Table
    edited_df = st.data_editor(df, use_container_width=True)

    st.markdown("---")
    st.download_button("📥 Download Final Verified Report", edited_df.to_csv(index=False), f"{project}_Report.csv")
