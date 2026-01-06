"""
NarrativeGuard - Interactive Web Interface
Streamlit app for exploring competition results
"""

import streamlit as st
import pandas as pd
from pathlib import Path

# Page config
st.set_page_config(
    page_title="NarrativeGuard - Evidence Explorer",
    page_icon="🧠",
    layout="wide"
)

# Title
st.title("🧠 NarrativeGuard - Evidence Explorer")
st.subheader("Systems Reasoning with NLP and Generative AI")

# Load results
@st.cache_data
def load_results():
    return pd.read_csv('results.csv')

try:
    df = load_results()
    
    # Create two columns
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.header("📊 Prediction Results")
        
        # Display results table
        st.dataframe(
            df[['story_id', 'prediction', 'rationale']],
            use_container_width=True,
            height=400
        )
        
        # Statistics
        st.subheader("📈 Statistics")
        total = len(df)
        consistent = (df['prediction'] == 1).sum()
        inconsistent = (df['prediction'] == 0).sum()
        
        stat_col1, stat_col2, stat_col3 = st.columns(3)
        stat_col1.metric("Total", total)
        stat_col2.metric("Consistent", consistent)
        stat_col3.metric("Inconsistent", inconsistent)
    
    with col2:
        st.header("🔍 Evidence Dossier Viewer")
        
        # Story selector
        story_id = st.selectbox(
            "Select Story ID to Inspect",
            df['story_id'].tolist()
        )
        
        # Get selected story
        story = df[df['story_id'] == story_id].iloc[0]
        
        # Display prediction
        prediction_text = "Consistent" if story['prediction'] == 1 else "Inconsistent"
        prediction_color = "green" if story['prediction'] == 1 else "red"
        
        st.markdown(f"**Prediction:** :{prediction_color}[{story['prediction']} - {prediction_text}]")
        
        # Display rationale
        st.subheader("📝 Rationale")
        st.text_area(
            "Detailed Reasoning",
            story['rationale'],
            height=300,
            disabled=True
        )
        
        # View Raw JSON option
        with st.expander("👁️ View Raw JSON"):
            st.json({
                "story_id": int(story['story_id']),
                "prediction": int(story['prediction']),
                "rationale": story['rationale']
            })
    
    # Footer
    st.markdown("---")
    st.markdown("**NarrativeGuard** | Kharagpur Data Science Hackathon 2026 - Track A")
    
except FileNotFoundError:
    st.error("❌ results.csv not found! Please run the system first.")
    st.info("Run: `python run.py` to generate results")
except Exception as e:
    st.error(f"❌ Error loading results: {e}")
