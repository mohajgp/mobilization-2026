import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# Page config
st.set_page_config(
    page_title="KNCCI Mobilization Reports",
    page_icon="📊",
    layout="wide"
)

# Google Sheet ID from your URL
SHEET_ID = "1MXvfy6vnvCeZP0ybS5tnBWdXygAOxDxczEiH77du28o"
SHEET_GID = "1056434942"

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_data():
    """Load data from Google Sheets"""
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={SHEET_GID}"
    df = pd.read_csv(url)
    
    # Rename first column to 'Timestamp' if it's the date column
    if df.columns[0] in ['w', 'Timestamp', '']:
        df.rename(columns={df.columns[0]: 'Timestamp'}, inplace=True)
    
    # Convert timestamp
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
    
    return df

def deduplicate(df, phone_col, id_col):
    """Remove duplicates based on Phone + ID"""
    return df.drop_duplicates(subset=[phone_col, id_col], keep='first')

# Main app
st.title("📊 KNCCI Jiinue Growth Programme")
st.subheader("Mobilization Statistics Dashboard")

# Load data
try:
    with st.spinner("Loading data from Google Sheets..."):
        df = load_data()
    
    # Identify columns
    cols = df.columns.tolist()
    timestamp_col = 'Timestamp'
    county_col = [c for c in cols if 'county' in c.lower()][0] if any('county' in c.lower() for c in cols) else cols[1]
    phone_col = [c for c in cols if 'phone' in c.lower()][0] if any('phone' in c.lower() for c in cols) else cols[3]
    id_col = [c for c in cols if 'id number' in c.lower() or 'verified id' in c.lower()][0] if any('id number' in c.lower() or 'verified id' in c.lower() for c in cols) else cols[4]
    gender_col = [c for c in cols if 'gender' in c.lower()][0] if any('gender' in c.lower() for c in cols) else None
    
    # Deduplicate
    df_clean = deduplicate(df, phone_col, id_col)
    
    st.success(f"✅ Loaded {len(df):,} records | After deduplication: {len(df_clean):,}")
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    
    # Date range filter
    min_date = df_clean[timestamp_col].min().date()
    max_date = df_clean[timestamp_col].max().date()
    
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
        mask = (df_clean[timestamp_col].dt.date >= start_date) & (df_clean[timestamp_col].dt.date <= end_date)
        df_filtered = df_clean[mask]
    else:
        df_filtered = df_clean
    
    # County filter
    counties = ['All'] + sorted(df_clean[county_col].dropna().unique().tolist())
    selected_county = st.sidebar.selectbox("County", counties)
    
    if selected_county != 'All':
        df_filtered = df_filtered[df_filtered[county_col] == selected_county]
    
    # Summary metrics
    st.markdown("---")
    st.subheader("📈 Summary")
    
    col1, col2, col3, col4 = st.columns(4)
    
    total = len(df_filtered)
    if gender_col:
        male = df_filtered[df_filtered[gender_col].str.lower().str.strip() == 'male'].shape[0]
        female = df_filtered[df_filtered[gender_col].str.lower().str.strip() == 'female'].shape[0]
        other = total - male - female
    else:
        male = female = other = 0
    
    col1.metric("Total", f"{total:,}")
    col2.metric("Female", f"{female:,}")
    col3.metric("Male", f"{male:,}")
    col4.metric("Other", f"{other:,}")
    
    # Monthly breakdown
    st.markdown("---")
    st.subheader("📅 Monthly Breakdown")
    
    df_filtered['Month'] = df_filtered[timestamp_col].dt.to_period('M')
    monthly = df_filtered.groupby('Month').size().reset_index(name='Count')
    monthly['Month'] = monthly['Month'].astype(str)
    
    st.bar_chart(monthly.set_index('Month'))
    st.dataframe(monthly, use_container_width=True)
    
    # County breakdown
    st.markdown("---")
    st.subheader("🗺️ County Breakdown")
    
    county_stats = df_filtered.groupby(county_col).agg(
        Total=(county_col, 'count'),
    ).reset_index().sort_values('Total', ascending=False)
    
    if gender_col:
        county_gender = df_filtered.groupby([county_col, gender_col]).size().unstack(fill_value=0)
        if 'Female' in county_gender.columns:
            county_stats['Female'] = county_stats[county_col].map(county_gender.get('Female', pd.Series()))
        if 'Male' in county_gender.columns:
            county_stats['Male'] = county_stats[county_col].map(county_gender.get('Male', pd.Series()))
    
    st.dataframe(county_stats, use_container_width=True, height=400)
    
    # Gender breakdown
    if gender_col:
        st.markdown("---")
        st.subheader("👥 Gender Breakdown")
        
        gender_stats = df_filtered[gender_col].value_counts().reset_index()
        gender_stats.columns = ['Gender', 'Count']
        
        col1, col2 = st.columns(2)
        with col1:
            st.dataframe(gender_stats, use_container_width=True)
        with col2:
            st.bar_chart(gender_stats.set_index('Gender'))

except Exception as e:
    st.error(f"Error loading data: {str(e)}")
    st.info("Make sure the Google Sheet is publicly accessible (Anyone with link can view)")
