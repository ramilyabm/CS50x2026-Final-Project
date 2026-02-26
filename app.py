import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np # Needed for the 'Jitter' math
import sqlite3
import os
import google.generativeai as genai

# 1. PAGE SETUP
st.set_page_config(page_title="AI Transformation: 10-Year Review", layout="wide")

st.markdown("""
    <div style="display: flex; justify-content: flex-end; padding: 10px;">
        <a href="https://www.linkedin.com/in/ramilyabakiyeva/" target="_blank" style="text-decoration: none; color: #0077B5; font-weight: 700; font-size: 0.9rem; border: 1px solid #0077B5; padding: 5px 15px; border-radius: 20px;">
            LinkedIn Profile
        </a>
    </div>
""", unsafe_allow_html=True)

# GRADIENT BACKGROUND
page_bg_img = """
<style>
[data-testid="stAppViewContainer"] {
    background: linear-gradient(to bottom, #ffffff 0%, #f7f9fc 100%);
}
[data-testid="stSidebar"] {
    background: #f8f9fa; /* Very light gray to separate it slightly */
}
</style>
"""
st.markdown(page_bg_img, unsafe_allow_html=True)


# 2. LOAD & CLEAN DATA
@st.cache_data
def load_and_clean_all():
    # 1. Connect to the database created by data_setup.py
    conn = sqlite3.connect('ai_strategy.db')

    # 2. Read from SQL tables
    macro = pd.read_sql('SELECT * FROM macro', conn)
    roi = pd.read_sql('SELECT * FROM roi', conn)
    sector = pd.read_sql('SELECT * FROM sector', conn)
    parameters = pd.read_sql('SELECT * FROM parameters', conn)
    usecase = pd.read_sql('SELECT * FROM usecase', conn)
    objections = pd.read_sql('SELECT * FROM objections', conn)
    internet = pd.read_sql('SELECT * FROM internet', conn)

    conn.close()

    # -- UPDATED DATA CLEANING HELPER --
    def clean_numeric(df, columns):
        for col in columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(r'[\$,%]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce')
        return df

    # Apply cleaning using the new SQL column names, they have underscores now
    macro = clean_numeric(macro, ['Total_AI_Spending_($B)', 'Enterprise_Adoption', 'High-Performer_EBIT_Impact_(%)'])
    roi = clean_numeric(roi, ['Impact_Score'])
    sector = clean_numeric(sector, ['Median_ROI'])

    # We clean parameters
    if 'Numeric' in parameters.columns:
        parameters['Numeric'] = parameters['Numeric'].astype(str).str.replace(r'[^\d.]', '', regex=True)
        parameters['Numeric'] = pd.to_numeric(parameters['Numeric'], errors='coerce')
        parameters = parameters.dropna(subset=['Numeric'])

    return macro, roi, sector, parameters, usecase, objections, internet

# Loading data
df_macro, df_roi, df_sector, df_parameters, df_usecase, df_objections, df_internet = load_and_clean_all()

# For Playbook databased functions:
def save_to_playbook(role, script):
    conn = sqlite3.connect('ai_strategy.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO saved_vault (role, script) VALUES (?, ?)", (role, script))
    conn.commit()
    conn.close()

def get_playbook():
    conn = sqlite3.connect('ai_strategy.db')
    df = pd.read_sql('SELECT * FROM saved_vault', conn)
    conn.close()
    return df

def delete_from_playbook(entry_id):
    conn = sqlite3.connect('ai_strategy.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saved_vault WHERE id = ?", (int(entry_id),))
    conn.commit()
    conn.close()

def update_playbook(entry_id, new_script):
    conn = sqlite3.connect('ai_strategy.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE saved_vault SET script = ? WHERE id = ?", (new_script, int(entry_id)))
    conn.commit()
    conn.close()

# Top navigation filters

st.markdown("""
    <style>
    /* Global Theme */
    :root {
        --st-accent-color: transparent !important;
        --st-primary-color: #1E3A8A !important;
    }

    /* Hiding popup value */
    [data-baseweb="popover"], [data-baseweb="tooltip"], div[data-testid="stThumbValue"] {
        display: none !important;
        visibility: hidden !important;
        opacity: 0 !important;
        background-color: transparent !important;
        color: transparent !important;
    }
    /* Branding and text */
    .author-text {
        text-align: center; color: #64748B; font-size: 0.85rem;
        text-transform: uppercase; letter-spacing: 0.15em;
        margin-bottom: 5px; font-family: 'Helvetica Neue', sans-serif;
    }
    .title-text {
        font-family: 'Helvetica Neue', sans-serif; font-weight: 800;
        color: #1E3A8A; text-align: center; font-size: 3rem;
        margin-top: 0px; margin-bottom: 5px;
    }
    .subtitle-text {
        font-family: 'Arial', sans-serif; color: #475569;
        text-align: center; font-size: 1.1rem; margin-bottom: 30px;
    }

    /* Timeline ruler */
    div.stSlider > div[data-baseweb="slider"] > div > div {
        /* Creating vertical ticks: 11 years (2016-2026) = 10 intervals of 10% */
        background-image: linear-gradient(to right, #CBD5E1 2px, transparent 2px) !important;
        background-size: 10% 100% !important;
        background-color: #F1F5F9 !important;
        height: 12px !important;
        border-radius: 6px !important;
        border: 1px solid #E2E8F0 !important;
    }

    /* Active selection, the blue progress bar */
    div.stSlider > div[data-baseweb="slider"] > div > div > div > div {
        background-color: #1E3A8A !important;
    }

    /* Cleans white circles */
    div.stSlider [role="slider"] {
        background-color: #FFFFFF !important;
        border: 3px solid #1E3A8A !important;
        box-shadow: 0 3px 6px rgba(0,0,0,0.15) !important;
        height: 24px !important;
        width: 24px !important;
        z-index: 10 !important;
    }

    /* Remove focus rings */
    div.stSlider [role="slider"]:focus {
        outline: none !important;
        box-shadow: 0 0 0 6px rgba(30, 58, 138, 0.2) !important;
    }

    /* Invisible bubble */
    /* Instead of 'display: none', we make everything transparent */
    div[data-testid="stThumbValue"],
    div[data-testid="stThumbValue"] > div,
    div.stSlider div[data-baseweb="tooltip"] {
        background-color: transparent !important;
        color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        font-size: 0px !important;
        line-height: 0 !important;
    }

    /* 6. HIDE DEFAULT TICKS (The numbers at the bottom) */
    div[data-testid="stSliderTickBar"] { display: none !important; }
    </style>

    <div class="author-text">Prepared by Ramilya Bakiyeva — CS50x 2026 Final Project</div>
    <h1 class="title-text">AI Transformation: 10-Year Review</h1>
    <p class="subtitle-text">Interactive Strategic Analysis: From <b>Experimental AI</b> to <b>Agentic Scale</b></p>
    """, unsafe_allow_html=True)

# The pleasant slider GLOBAL
with st.container():
    min_year = int(df_macro['Year'].min())
    max_year = int(df_macro['Year'].max())

    # Clean Layout: Spacer | Slider | Spacer
    col_spacer_L, col_slider, col_spacer_R = st.columns([1, 6, 1])

    with col_slider:
        selected_range = st.slider(
            "Select Strategic Timeline:",
            min_year, max_year, (min_year, max_year),
            step=1,
            label_visibility="collapsed"
        )

        # Big Bold Text Below to confirm selection
        st.markdown(f"""
        <div style='text-align: center; color: #1E3A8A; font-size: 1.2rem; font-weight: bold; margin-top: 5px;'>
            Period: {selected_range[0]} — {selected_range[1]}
        </div>
        """, unsafe_allow_html=True)

# --- GLOBAL FILTER LOGIC ---
current_years = list(range(selected_range[0], selected_range[1] + 1))

if not current_years:
    st.error("Please select at least one year.")
    st.stop()

# --- GLOBAL DATA FILTER ---
# Current years in all tabs
current_years = list(range(selected_range[0], selected_range[1] + 1))

# --- CUSTOM CSS FOR BUTTON-STYLE TABS ---
st.markdown("""
<style>
    /* 1. MAKE TABS FULL WIDTH */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
        width: 100%;
    }

    /* 2. TAB BUTTONS */
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #F1F5F9;
        border-radius: 4px 4px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
        color: #64748B;
        flex-grow: 1;
        text-align: center;
    }

    .stTabs [data-baseweb="tab"]:hover {
        background-color: #E2E8F0;
        color: #1E3A8A;
    }

    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF;
        border-top: 3px solid #1E3A8A;
        color: #1E3A8A;
        font-weight: bold;
    }

    /* 3. METRIC VALUE (THE NUMBERS/TEXT) - ADAPTIVE SIZE */
    [data-testid="stMetricValue"] {
        font-size: 1.15rem !important; /* Smaller to fit "Multi-Agent..." */
        font-weight: 700 !important;  /* Bold */
        color: #1E3A8A;               /* Dark Blue */
        display: flex;
        justify-content: center;      /* Center the text/number */
        align-items: center;
        text-align: center;
        word-wrap: break-word;        /* Wrap if really long */
    }

    /* 4. METRIC LABEL (THE HEADERS) - BIGGER & CENTERED */
    [data-testid="stMetricLabel"] {
        font-size: 1.1rem !important; /* Increased from default */
        font-weight: 600;             /* Semi-bold */
        color: #475569;               /* Slate Gray */
        display: flex;
        justify-content: center;      /* Center the header */
        width: 100%;
    }

    /* 5. METRIC DELTA (The small +% number) */
    [data-testid="stMetricDelta"] {
        justify-content: center;      /* Center the small green/red arrow */
        font-weight: bold;
    }

    /* 6. LIGHT BLUE METRIC CARDS */
    [data-testid="stMetric"] {
        background-color: #EFF6FF;
        border: 1px solid #DBEAFE;
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        min-height: 110px;         /* Uniform height */
    }
</style>
""", unsafe_allow_html=True)


# --- CONNECTED METRICS (Top Row) ---
# Logic: We display the metrics for the latest year selected in the filter
if current_years:
    target_year = max(current_years)
else:
    target_year = 2026 # Fallback if list is somehow empty

# Get the data row for that specific year
metric_row = df_macro[df_macro['Year'] == target_year].iloc[0]

col1, col2, col3 = st.columns(3)

with col1:
    spend = metric_row['Total_AI_Spending_($B)']
    st.metric(
        label=f"Global AI Spend ({target_year})",
        value=f"${spend}B",
        delta="Annual Investment"
    )

with col2:
    # Converting decimal to percentage
    adopt = int(metric_row['Enterprise_Adoption'] * 100)
    st.metric(
        label=f"Enterprise Adoption ({target_year})",
        value=f"{adopt}%",
        delta="Market Penetration"
    )

with col3:
    ebit = round(metric_row['High-Performer_EBIT_Impact_(%)'] * 100, 1)
    st.metric(
        label=f"Peak EBIT Impact ({target_year})",
        value=f"{ebit}%",
        delta="Efficiency Gain"
    )

st.markdown("---")

# --- VISUALIZATIONS ---

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Macro Trends", "Sector Maturity", "Company Proof Points", "Model Intelligence", "AI Velocity", "Sales Enablement"])

with tab1:
    st.subheader("The Efficiency Gap: Investment vs. Return")

    # 1. FILTER DATA
    filtered_macro = df_macro[df_macro['Year'].isin(current_years)].copy()

    if not filtered_macro.empty:
        # --- SECTION A: THE "HEADLINE" METRICS (The "So What?") ---
        # We calculate the growth between the first and last selected year
        start_row = filtered_macro.iloc[0]
        end_row = filtered_macro.iloc[-1]

        # Calculate Delta
        spend_growth = end_row['Total_AI_Spending_($B)'] - start_row['Total_AI_Spending_($B)']
        ebit_growth = (end_row['High-Performer_EBIT_Impact_(%)'] - start_row['High-Performer_EBIT_Impact_(%)']) * 100

        # Display as Metric Cards
        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric("Global AI Spend Growth", f"+${spend_growth:.1f}B", delta_color="inverse") # Spending going up is "cost"
        col_m2.metric("EBIT Margin Expansion", f"+{ebit_growth:.1f}%", delta_color="normal")   # Profit going up is "good"
        col_m3.metric("Current Tech Era", end_row['AI_Productivity_Frontier'])

        st.markdown("---")

        # --- NEW SECTION B: THE NARRATIVE ---
        latest_data = filtered_macro.iloc[-1]

        st.markdown(f"""
            <div style="background-color: #F0FDF4; border-left: 5px solid #16A34A; padding: 20px; border-radius: 8px; margin-bottom: 25px;">
                <p style="color: #166534; font-weight: 800; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 12px;">
                    Strategic Insight: The Value Shift
                </p>
                <ul style="margin: 0; padding-left: 20px; color: #14532D; font-size: 1.05rem; line-height: 1.7;">
                    <li style="margin-bottom: 8px;">
                        <b>In {latest_data['Year']}:</b> The dominant tech is <b>{latest_data['AI_Productivity_Frontier']}</b>.
                    </li>
                    <li style="margin-bottom: 8px;">
                        <b>The Shift:</b> {latest_data['Breakthrough_Explanation_in_Simple_Terms']}
                    </li>
                    <li>
                        <b>Business Impact:</b> {latest_data.get('Reliable Tech Context', 'High ROI deployments.')}
                    </li>
                </ul>
            </div>
        """, unsafe_allow_html=True)


        # --- SECTION B: THE VISUAL STORY ---
        fig_macro = go.Figure()

        # Trace 1: Spend (The Cost) - Grey Bars
        fig_macro.add_trace(go.Bar(
            x=filtered_macro['Year'],
            y=filtered_macro['Total_AI_Spending_($B)'],
            name="Global Spend ($B)",
            marker_color='#CFD8DC', # Light Blue-Grey (Subtle)
            opacity=0.6,
            hovertemplate="<b>Year: %{x}</b><br>Spend: $%{y}B<extra></extra>"
        ))

        # Trace 2: EBIT Impact (The Value) - Green Line
        # We multiply by 100 to show as percentage points
        fig_macro.add_trace(go.Scatter(
            x=filtered_macro['Year'],
            y=filtered_macro['High-Performer_EBIT_Impact_(%)'] * 100,
            name="EBIT Impact (%)",
            mode='lines+markers+text',
            text=[f"{val*100:.1f}%" for val in filtered_macro['High-Performer_EBIT_Impact_(%)']], # Show % on the line
            textposition="top center",
            yaxis="y2",
            line=dict(color='#00C853', width=4), # Bright Green
            marker=dict(size=12, color='#1B5E20', line=dict(width=2, color='white'))
        ))

        # Annotations: The "Eras" of AI
        fig_macro.add_vrect(
            x0=2015.5, x1=2022.5,
            fillcolor="#FFEBEE", opacity=0.5, layer="below", line_width=0,
            annotation_text="<b>Experimental Era</b><br>(High Cost, Low ROI)", annotation_position="top left"
        )

        fig_macro.add_vrect(
            x0=2022.5, x1=2026.5,
            fillcolor="#E8F5E9", opacity=0.5, layer="below", line_width=0,
            annotation_text="<b>Value Era</b><br>(Agentic Scale)", annotation_position="top right"
        )

        # Layout Improvements
        fig_macro.update_layout(
            title="The divergence: Value (Green) is finally outpacing Cost (Grey)",
            xaxis=dict(tickmode='array', tickvals=current_years),
            yaxis=dict(title="Global Spend ($B)", showgrid=False),
            yaxis2=dict(overlaying="y", side="right", title="EBIT Margin Impact (%)", showgrid=False, ticksuffix="%"),
            legend=dict(orientation="h", y=-0.2, x=0.5, xanchor="center"),
            hovermode="x unified",
            height=500
        )

        st.plotly_chart(fig_macro, use_container_width=True)

    else:
        st.warning("No data available for the selected timeline.")


with tab2:
    st.subheader("Sector Maturity: From Prediction to Autonomy")

    # 1. DATA PREP & CLEANING
    df_sector_clean = df_sector.copy()
    df_sector_clean.columns = df_sector_clean.columns.str.strip()

    # Force numeric
    df_sector_clean['Median_ROI'] = pd.to_numeric(df_sector_clean['Median_ROI'], errors='coerce')

    # Standardization: Ensure we are working with 0-100 scale for visual logic
    if df_sector_clean['Median_ROI'].max() <= 1.0:
        df_sector_clean['ROI_Val'] = df_sector_clean['Median_ROI'] * 100
    else:
        df_sector_clean['ROI_Val'] = df_sector_clean['Median_ROI']

    avg_roi = df_sector_clean['ROI_Val'].mean()
    best_sector = df_sector_clean.loc[df_sector_clean['ROI_Val'].idxmax()]

    # --- SECTION A: STRATEGIC INSIGHT BOX ---
    st.markdown(f"""
        <div style="background-color: #F0FDF4; border-left: 5px solid #16A34A; padding: 20px; border-radius: 8px; margin-bottom: 25px;">
            <p style="color: #166534; font-weight: 800; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 12px;">
                Strategic Insight: The Autonomy Premium
            </p>
            <ul style="margin: 0; padding-left: 20px; color: #14532D; font-size: 1.05rem; line-height: 1.7;">
                <li style="margin-bottom: 8px;">
                    <b>Performance Leader:</b> The <b>{best_sector['Industry']}</b> sector is outperforming the market with a <b>{best_sector['ROI_Val']:.0f}% ROI</b>.
                </li>
                <li style="margin-bottom: 8px;">
                    <b>Market Benchmark:</b> The average cross-sector ROI stands at <b>{avg_roi:.0f}%</b>, creating a clear gap between leaders and laggards.
                </li>
                <li>
                    <b>The "So What":</b> The value shift is driven by <b>Autonomy</b>—moving from AI that identifies problems to Agentic workflows that fix them.
                </li>
            </ul>
        </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns([1.5, 2.5]) # Give the table more width for the new columns

    with col_a:
        st.markdown("##### ROI Performance by Industry")

        fig_sector = px.bar(
            df_sector_clean.sort_values('ROI_Val'),
            x='ROI_Val', y='Industry', orientation='h',
            color='ROI_Val',
            color_continuous_scale='Teal',
            height=480,
            custom_data=['Industry', 'ROI_Val', 'Agentic_AI_(2024-26)']
        )

        # Red Reference Line for Average
        fig_sector.add_vline(x=avg_roi, line_width=2, line_dash="dash", line_color="#DC2626",
                             annotation_text="Avg", annotation_position="bottom right")

        fig_sector.update_traces(
            texttemplate='%{x:.1f}%', textposition='outside',
            hovertemplate="<b>%{customdata[0]}</b><br>ROI: %{customdata[1]:.1f}%<br>Next: %{customdata[2]}<extra></extra>",
            hoverlabel=dict(bgcolor="white", font_size=13, bordercolor="#1E3A8A")
        )

        fig_sector.update_layout(
            xaxis_title="Median ROI (%)", yaxis_title=None,
            coloraxis_showscale=False, margin=dict(l=0, r=0, t=10, b=0),
            xaxis=dict(range=[0, df_sector_clean['ROI_Val'].max() + 10])
        )
        st.plotly_chart(fig_sector, use_container_width=True)

    with col_b:
        df_display = df_sector_clean.sort_values('ROI_Val', ascending=False).reset_index(drop=True)
        # This removes all "extra rows" at the bottom.
        row_height = 35
        header_height = 40
        dynamic_height = (len(df_display) * row_height) + header_height + 5

        st.dataframe(
            df_display[['Industry', 'ROI_Val', 'Legacy_AI_(2016-21)', 'Agentic_AI_(2024-26)', 'Trend']],
            column_config={
                "Industry": st.column_config.TextColumn("Sector", width="small"),
                "ROI_Val": st.column_config.ProgressColumn(
                    "ROI",
                    format="%d%%",
                    min_value=0,
                    max_value=50,
                    width="small"
                ),
                "Legacy_AI_(2016-21)": st.column_config.TextColumn("Legacy Era (2016-2021)", width="medium"),
                "Agentic_AI_(2024-26)": st.column_config.TextColumn("Agentic Frontier (2024-26)", width="medium"),
                "Trend": st.column_config.TextColumn("Trend", width="small"),
            },
            hide_index=True,
            use_container_width=True,
            height=dynamic_height
        )


with tab3:
    st.subheader("The AI Value Wave: From Prediction to Agency")

    # 1. GLOBAL FILTER
    filtered_roi = df_roi[df_roi['Year'].isin(current_years)].copy()


    if not filtered_roi.empty:
        # AI-assisted: np.random.uniform jitter technique suggested by AI to prevent bubble overlap on scatter plot
        # Jitter
        noise = np.random.uniform(-0.15, 0.15, size=len(filtered_roi))
        filtered_roi['Year_Jitter'] = filtered_roi['Year'] + noise

        # 2. COLOR PALETTES (Dark for Dot, Light for Tooltip)
        category_colors = {
            'Infrastructure': '#636EFA',  # Deep Blue
            'Predictive': '#AB63FA',      # Deep Purple
            'Agentic': '#00CC96'          # Deep Green
        }

        # Pastel versions for the tooltip background
        tooltip_colors = {
            'Infrastructure': '#E8EAF6',  # Very Light Indigo
            'Predictive': '#F3E5F5',      # Very Light Purple
            'Agentic': '#E0F2F1'          # Very Light Teal
        }

        # 3. BUILD CHART
        fig_bubble = px.scatter(
            filtered_roi,
            x="Year_Jitter",
            y="Impact_Score",
            size="Impact_Score",
            color="AI_Category",
            color_discrete_map=category_colors,
            # CRITICAL: We pass all the text fields we need for the fancy tooltip here
            # custom_data order: [0]=Company, [1]=Sector, [2]=Value, [3]=Logic, [4]=Category
            custom_data=['Company', 'Sector', 'Quantitative_Value', 'Score_Logic', 'AI_Category'],
            title=f"Corporate Impact Scores (Showing {len(filtered_roi)} Companies)",
        )

        # 4. THE "COMPELLING" TOOLTIP LOGIC
        # We iterate through each category trace to give it a specific background color
        for trace in fig_bubble.data:
            # trace.name is the Category
            if trace.name in tooltip_colors:
                # Set the background color of the box
                trace.hoverlabel.bgcolor = tooltip_colors[trace.name]
                # Set the border color to match the dot
                trace.hoverlabel.bordercolor = category_colors[trace.name]
                # Make sure the text is dark (since bg is light)
                trace.hoverlabel.font = dict(color='#1A237E', size=13, family="Arial")

                # HTML TEMPLATE for the "Compelling" look
                trace.hovertemplate = (
                    "<b>%{customdata[0]}</b> <span style='color:gray'>(%{customdata[1]})</span><br>" # Header: Company (Sector)
                    "--------------------------------------------------<br>"
                    "<b>Value:</b> %{customdata[2]}<br>" # The "Hero" Metric
                    "<i>%{customdata[3]}</i><br>" # The Logic
                    "<extra></extra>" # Hides the messy 'trace name' on the side
                )

        # Final polish
        fig_bubble.update_traces(marker=dict(line=dict(width=1, color='DarkSlateGrey'), opacity=0.9))
        fig_bubble.update_layout(
            xaxis=dict(title="Year", tickmode='linear', tickvals=current_years),
            yaxis=dict(title="Impact Score (1-10)", range=[0, 11]),
            legend_title_text="Tech Category",
            hovermode="closest" # Ensures popup appears exactly on the bubble
        )

        st.plotly_chart(fig_bubble, use_container_width=True)

        st.markdown("---")

        st.markdown("##### 2. Detailed Evidence: The Proof in the P&L")

        # 1. DATA PREP & HEIGHT CALCULATION
        # Clean the data and ensure columns exist
        df_evidence = filtered_roi[['Company', 'Sector', 'Quantitative_Value', 'AI_Category', 'Impact_Score', 'Score_Logic']].copy()
        df_evidence.columns = df_evidence.columns.str.strip()

        # AI-assisted: Dynamic height calculation formula for st.dataframe
        # (row_count * 35 + 45) derived with AI help
        row_count = len(df_evidence)
        dynamic_height = (row_count * 35) + 45 if row_count > 0 else 100

        # --- 3. THE BEAUTIFIED DATAFRAME ---
        st.dataframe(
            df_evidence,
            column_config={
                "Company": st.column_config.TextColumn("Entity", width="small"),
                "Sector": st.column_config.TextColumn("Sector", width="small"),
                "Quantitative_Value": st.column_config.TextColumn("Financial Result", width="medium"),
                "AI_Category": st.column_config.TextColumn("AI Category", width="small"),
                "Impact_Score": st.column_config.ProgressColumn(
                    "Impact Score",
                    help="A scale of 1-10 based on P&L impact",
                    format="%d",
                    min_value=0,
                    max_value=10,
                    width="small"
                ),
                "Score_Logic": st.column_config.TextColumn("Strategic Logic", width="large"),
            },
            hide_index=True,
            use_container_width=True,
            height=dynamic_height
        )

    else:
        st.warning("No company data available for the selected years.")

with tab4:
    st.subheader("The Scale of Intelligence: Why Spend is Skyrocketing")

    # --- 1. DATA PREP ---
    df_parameters.columns = df_parameters.columns.str.strip()
    filtered_params = df_parameters[df_parameters['Year'].isin(current_years)].copy()

    # Cleaning for MMLU and Context
    filtered_params['MMLU_Clean'] = pd.to_numeric(filtered_params['MMLU_Score'], errors='coerce')
    if filtered_params['MMLU_Clean'].max() <= 1.0:
        filtered_params['MMLU_Clean'] = filtered_params['MMLU_Clean'] * 100

    filtered_params['Context_Clean'] = pd.to_numeric(
        filtered_params['Context_Window'].astype(str).str.replace(',', '').str.replace('N/A', '0'),
        errors='coerce'
    )

    # --- SECTION A: THE PHYSICAL SCALE ---
    st.markdown("#### 1. The Physical Scale: Model Parameters")

    # INSIGHT BOX
    st.markdown("""
        <div style="background-color: #F0F9FF; border-left: 5px solid #1E3A8A; padding: 20px; border-radius: 8px; margin-bottom: 25px;">
            <p style="color: #1E3A8A; font-weight: 800; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px;">
                Strategic Insight: The Scaling Law
            </p>
            <p style="color: #334155; font-size: 1.05rem; line-height: 1.6;">
                AI capability follows a predictable <b>Scaling Law</b>: for every 10x increase in compute and parameters, we see a linear jump in reasoning ability.
                This chart tracks the transition from millions to <b>trillions</b> of connections, defining the "Physical" size of the AI brain.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # SCATTER PLOT
    fig_params = px.scatter(
        filtered_params.dropna(subset=['Numeric']),
        x="Year", y="Numeric", color="Developer",
        log_y=True, height=450,
        custom_data=['Model_Name', 'Developer', 'Number_of_Parameters']
    )

    fig_params.update_traces(
        marker=dict(size=16, line=dict(width=1.5, color='white'), opacity=0.85),
        hovertemplate="""
            <b>%{customdata[0]}</b><br>
            Developer: %{customdata[1]}<br>
            Total Size: %{customdata[2]}<br>
            <extra></extra>
        """,
        hoverlabel=dict(
            bgcolor="white",
            font_size=14,
            font_family="Inter, sans-serif",
            bordercolor="#1E3A8A"
        )
    )

    fig_params.update_layout(yaxis_title="Parameters (Exponential Scale)", xaxis_title=None, hovermode="closest")
    st.plotly_chart(fig_params, use_container_width=True)

    st.markdown("---")

    # --- SECTION B: THE INTELLIGENCE FRONTIER ---
    st.markdown("#### 2. The Intelligence Frontier: IQ & Working Memory")

    # DIVIDED INSIGHT TABLES: Two Beautiful Boxes
    col_ins1, col_ins2 = st.columns(2)
    with col_ins1:
        st.markdown("""
            <div style="background-color: #F8FAFC; border-top: 5px solid #1E3A8A; padding: 18px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); height: 100%;">
                <h5 style="color: #1E3A8A; margin-top: 0;">REASONING (MMLU)</h5>
                <p style="color: #475569; font-size: 0.95rem;">
                    Measures general IQ across 57 subjects. The shift from <b>36%</b> (GPT-2) to <b>86%+</b> (GPT-4) signifies the transition from word prediction to human-level logic.
                </p>
            </div>
        """, unsafe_allow_html=True)
    with col_ins2:
        st.markdown("""
            <div style="background-color: #F8FAFC; border-top: 5px solid #DC2626; padding: 18px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); height: 100%;">
                <h5 style="color: #DC2626; margin-top: 0;">MEMORY (CONTEXT WINDOW)</h5>
                <p style="color: #475569; font-size: 0.95rem;">
                    The "Desk Space" of AI. 128k+ tokens allow the model to "read" and reason across thousands of pages of your data in a single prompt.
                </p>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("####") # Spacer

    # DUAL-AXIS CHART
    fig_iq = go.Figure()

    # MMLU IQ (Bars)
    fig_iq.add_trace(go.Bar(
        x=filtered_params['Model_Name'],
        y=filtered_params['MMLU_Clean'],
        name="MMLU IQ Score",
        marker_color='#1E3A8A', opacity=0.75,
        customdata=filtered_params[['Number_of_Parameters', 'Developer']].values,
        hovertemplate="""
            <b>%{x}</b><br>
            IQ Score: %{y:.1f}%<br>
            Developer: %{customdata[1]}<br>
            Size: %{customdata[0]}<br>
            <extra></extra>"""
    ))

    # Context Window (Line)
    fig_iq.add_trace(go.Scatter(
        x=filtered_params['Model_Name'],
        y=filtered_params['Context_Clean'],
        name="Context Window (Memory)",
        yaxis="y2", mode="lines+markers",
        line=dict(color='#DC2626', width=4),
        marker=dict(size=12, symbol="diamond", line=dict(width=2, color="white")),
        customdata=filtered_params[['Number_of_Parameters', 'Developer']].values,
        hovertemplate="""
            <b>%{x}</b><br>
            Memory: %{y:,.0f} tokens<br>
            Model Size: %{customdata[0]}<br>
            <extra></extra>"""
    ))

    fig_iq.update_layout(
        yaxis=dict(title="MMLU Score (%)", range=[0, 100], gridcolor='#F1F5F9'),
        yaxis2=dict(title="Context tokens (Log Scale)", overlaying="y", side="right", type="log"),
        legend=dict(orientation="h", y=-0.25, x=0.5, xanchor="center"),
        height=550, margin=dict(l=0, r=0, t=20, b=0),
        hoverlabel=dict(bgcolor="white", font_size=13, font_family="Arial")
    )
    st.plotly_chart(fig_iq, use_container_width=True)

with tab5:
    st.subheader("The Velocity Matrix: Benchmarking the AI Era")

    # --- 1. DATA PREP ---
    df_int = df_internet.copy()
    df_int.columns = df_int.columns.str.strip()

    def get_raw_val(metric_name, col_name):
        return df_int.loc[df_int['Metric'] == metric_name, col_name].values[0]

    def to_float(val):
        try:
            return float(str(val).replace(',', '').replace('$', '').replace('%', '').strip())
        except: return 0.0

    # --- 2. STRATEGIC COMPARATIVE NARRATIVE ---
    st.markdown(f"""
        <div style="background-color: #F8FAFC; border-left: 5px solid #0F172A; padding: 25px; border-radius: 8px; margin-bottom: 20px;">
            <p style="color: #0F172A; font-weight: 800; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 10px;">
                Strategic Comparative: Three Eras of Disruption
            </p>
            <p style="color: #334155; font-size: 1.1rem; line-height: 1.6; margin: 0;">
                We compare these eras to track the <b>Evolution of Leverage</b>: how humanity moved from building the physical rails of connectivity (Internet) to scaling utility (SaaS), and finally to the <b>Automation of Reasoning (AI)</b>.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # --- 3. FOUNDATIONAL SHIFT RIBBON ---
    st.markdown(f"""
        <div style="background-color: #0F172A; padding: 20px; border-radius: 8px; margin-bottom: 30px; display: flex; justify-content: space-around; text-align: center;">
            <div style="flex: 1; border-right: 1px solid #334155;">
                <p style="color: #94A3B8; font-size: 0.7rem; text-transform: uppercase; margin-bottom: 5px;">Cycle Focus</p>
                <p style="color: #FFFFFF; font-size: 0.9rem; font-weight: 700;">{get_raw_val('Cycle Focus', 'Internet_Val')} → {get_raw_val('Cycle Focus', 'SaaS_Val')} → {get_raw_val('Cycle Focus', 'AI_Val')}</p>
            </div>
            <div style="flex: 1;">
                <p style="color: #94A3B8; font-size: 0.7rem; text-transform: uppercase; margin-bottom: 5px;">Infrastructure Base</p>
                <p style="color: #38BDF8; font-size: 0.9rem; font-weight: 700;">Fiber/Telecom → Public Cloud → GPU/Compute</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # --- 4. THE VISUAL BENCHMARK GRID (4 GRAPHS) ---
    metrics_to_graph = ['Time to 100M Users', 'Peak Infra Spend', 'Rev per Employee', 'Startup Entry Cost']

    col_left, col_right = st.columns(2)

    for i, m_name in enumerate(metrics_to_graph):
        target_col = col_left if i % 2 == 0 else col_right
        row = df_int[df_int['Metric'] == m_name].iloc[0]

        with target_col:
            # Data Prep with Year Mapping for Hover
            era_data = pd.DataFrame({
                'Era': ['Internet', 'SaaS', 'AI Era'],
                'Value': [to_float(row['Internet_Val']), to_float(row['SaaS_Val']), to_float(row['AI_Val'])],
                'Display': [row['Internet_Val'], row['SaaS_Val'], row['AI_Val']],
                'Year': [row['Internet_Year'], row['SaaS_Year'], row['AI_Year']]
            })

            fig = px.bar(
                era_data, x='Era', y='Value', text='Display',
                color='Era', color_discrete_map={'Internet': '#94A3B8', 'SaaS': '#1E3A8A', 'AI Era': '#38BDF8'},
                title=f"<b>{m_name} ({row['Unit']})</b>"
            )

            # HOVER TEXT: Pulls Era and Year dynamically
            fig.update_traces(
                textposition='outside',
                customdata=era_data['Year'],
                hovertemplate="<b>%{x} Era</b><br>Benchmark Year: %{customdata}<br>Value: %{text}<extra></extra>"
            )

            fig.update_layout(showlegend=False, height=320, margin=dict(l=10, r=10, t=50, b=10), yaxis_visible=False)
            st.plotly_chart(fig, use_container_width=True)

            # --- DYNAMIC SUMMARY TEXT BOXES ---
            if m_name == 'Time to 100M Users':
                summary = "<b>Velocity:</b> Adoption is 40x faster. Value spreads instantly as distribution friction has vanished."
            elif m_name == 'Peak Infra Spend':
                summary = "<b>Conviction:</b> AI CapEx is nearly 15x larger than Cloud peaks, signaling massive global structural shifts."
            elif m_name == 'Rev per Employee':
                summary = "<b>Leverage:</b> AI is a Force Multiplier. It decouples revenue growth from headcount expansion."
            elif m_name == 'Startup Entry Cost':
                summary = "<b>Access:</b> Entry costs collapsed by 99.9%. Innovation is now democratized and hyper-affordable."

            st.markdown(f"""
                <div style="background-color: #F1F5F9; padding: 12px; border-radius: 6px; margin-top: -10px; margin-bottom: 20px; border-left: 3px solid #1E3A8A;">
                    <p style="font-size: 0.8rem; color: #1E293B; margin-bottom: 5px;">{summary}</p>
                    <p style="font-size: 0.7rem; color: #64748B; margin: 0;"><b>Source:</b> {row['Full_Source_Citations']}</p>
                </div>
            """, unsafe_allow_html=True)

    # --- 5. THE FACT SHEET (NO REPEAT HEADERS) ---
    st.markdown("##### Strategic Comparison Matrix")

    # Setting column headers to None removes the second (Streamlit) header row
    st.dataframe(
        df_int[['Metric', 'Internet_Val', 'SaaS_Val', 'AI_Val', 'Unit']],
        column_config={
            "Metric": st.column_config.TextColumn("Metric", width="medium"),
            "Internet_Val": st.column_config.TextColumn("Internet Era", width="medium"),
            "SaaS_Val": st.column_config.TextColumn("SaaS Era", width="medium"),
            "AI_Val": st.column_config.TextColumn("AI Era", width="medium"),
            "Unit": st.column_config.TextColumn("Unit", width="medium"),
        },
        hide_index=True,
        use_container_width=True,
        height=(len(df_int) * 36) + 40
    )

with tab6:
    st.subheader("1. Strategic Implementation: The Reality Check")

    # --- 1. CSS: DARK SELECTION TILES ---
    st.markdown("""
    <style>
        /* Container for wrapping tiles */
        div[data-testid="stRadio"] > div[role="radiogroup"] {
            gap: 12px;
            display: flex;
            flex-direction: row;
            flex-wrap: wrap;
        }
        /* Hide default circles */
        div[data-testid="stRadio"] > div[role="radiogroup"] > label > div:first-child {
            display: none;
        }
        /* Unselected State */
        div[data-testid="stRadio"] > div[role="radiogroup"] > label {
            background-color: #F1F5F9 !important;
            border: 1px solid #E2E8F0 !important;
            padding: 10px 20px !important;
            border-radius: 6px !important;
            color: #475569 !important;
            transition: all 0.2s ease !important;
        }
        /* Hover State */
        div[data-testid="stRadio"] > div[role="radiogroup"] > label:hover {
            border-color: #1E3A8A !important;
            background-color: #E2E8F0 !important;
        }
        /* Selected State - Dark Navy */
        div[data-testid="stRadio"] > div[role="radiogroup"] > label[data-checked="true"] {
            background-color: #0F172A !important;
            border-color: #0F172A !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15) !important;
        }
    </style>
    """, unsafe_allow_html=True)

    # --- 2. DATA CHECK & SELECTION ---
    if 'df_usecase' in locals() and not df_usecase.empty:
        all_industries = sorted(df_usecase['Industry'].unique().tolist())
        selected_industry = st.radio("Select Industry:", options=all_industries, horizontal=True, label_visibility="collapsed")

        # --- 3. DYNAMIC "CURRENT FOCUS" HEADER ---
        st.markdown(f"""
            <div style="margin-top: 25px; margin-bottom: 5px; display: flex; align-items: baseline;">
                <span style="color: #64748B; font-size: 0.85rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.12em;">
                    Industry Context:
                </span>
                <span style="color: #0F172A; font-size: 1.4rem; font-weight: 800; margin-left: 10px; font-family: 'Helvetica Neue', sans-serif;">
                    {selected_industry}
                </span>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # --- 4. DATA FILTERING (Fixes the NameError) ---
        industry_data = df_usecase[df_usecase['Industry'] == selected_industry].copy()

        # --- 5. CARD RENDERING FUNCTION ---
        def render_executive_card(row, is_success=True):
            accent = "#16A34A" if is_success else "#DC2626"
            label = "VALIDATED SUCCESS" if is_success else "CRITICAL RISK"
            bg = "#F8FAFC"

            raw_name = str(row.get('Use_Case', 'N/A'))
            clean_name = raw_name.replace("Best Case:", "").replace("Worst Case:", "").strip()

            st.markdown(f"""
            <div style="background-color: {bg}; border-left: 6px solid {accent}; padding: 22px; border-radius: 4px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.05);">
                <div style="color: #1E3A8A; font-size: 1.3rem; font-weight: 800; margin-bottom: 12px; line-height: 1.2;">
                    {clean_name.upper()}
                </div>
                <div style="color: #334155; font-size: 1.05rem; line-height: 1.6; margin-bottom: 15px;">
                    {row.get('The_"Why"_(Technical/Business_Reason)', 'N/A')}
                </div>
                <div style="border-top: 1px solid #E2E8F0; padding-top: 12px; display: flex; flex-direction: column; gap: 4px;">
                    <div style="font-size: 0.85rem; color: #475569;">
                        <b>STACK:</b> <span style="font-family: monospace; background: #F1F5F9; padding: 2px 6px; border-radius: 3px;">{row.get('Model/Tech_Stack', 'N/A')}</span>
                    </div>
                    <div style="font-size: 0.75rem; color: #94A3B8; font-style: italic;">
                        Source: {row.get('Citation', 'N/A')} ({row.get('Year', 'N/A')})
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)


        # --- NEW: LARGE HEADERS ---
        header_col1, header_col2 = st.columns(2)
        with header_col1:
            st.markdown("<h2 style='color: #16A34A; font-size: 2rem; font-weight: 900; margin-bottom: 10px;'>VALIDATED SUCCESS</h2>", unsafe_allow_html=True)
        with header_col2:
            st.markdown("<h2 style='color: #DC2626; font-size: 2rem; font-weight: 900; margin-bottom: 10px;'>CRITICAL RISK</h2>", unsafe_allow_html=True)

        # --- 6. DISPLAY COLUMNS ---
        col_best, col_worst = st.columns(2)

        with col_best:
            best_cases = industry_data[industry_data['Verdict'].astype(str).str.lower().str.contains("best|success", regex=True)]
            if not best_cases.empty:
                for _, row in best_cases.iterrows():
                    render_executive_card(row, is_success=True)
            else:
                st.info(f"Gathering success stories for {selected_industry}...")

        with col_worst:
            worst_cases = industry_data[industry_data['Verdict'].astype(str).str.lower().str.contains("worst|fail", regex=True)]
            if not worst_cases.empty:
                for _, row in worst_cases.iterrows():
                    render_executive_card(row, is_success=False)
            else:
                st.info(f"Monitoring risk profiles for {selected_industry}...")

    st.markdown("---")

    # --- SECTION 2: THE DEFENSE (OBJECTIONS) ---
    st.markdown("### 2. The Objection Vault")
    st.write("Select a **Department**, then pick a **Stakeholder** to view the verified sales script.")

    if 'df_objections' in locals() and not df_objections.empty:

        # 1. PERSONA HIERARCHY
        persona_map = {
            "Risk & Legal": ["CISO", "Legal Counsel", "Compliance", "Security", "EU Counsel"],
            "Executive Leadership": ["CEO", "CFO", "Board Member", "Head of Sales"],
            "Engineering & Product": ["CTO", "VP of Engineering", "Data Engineer", "Product Manager"],
            "Operations & Support": ["Operations", "Support Manager"]
        }

        # 2. STEP 1:(Horizontal Row)
        st.markdown("<p style='color: #64748B; font-weight: 700; font-size: 0.8rem; margin-bottom: -10px;'>STEP 1: SELECT DEPARTMENT</p>", unsafe_allow_html=True)
        selected_group = st.radio(
            "Department:",
            options=list(persona_map.keys()),
            horizontal=True,
            label_visibility="collapsed",
            key="vault_group"
        )

        st.markdown("<hr style='margin: 15px 0; border: 0; border-top: 1px solid #E2E8F0;'>", unsafe_allow_html=True)

        # 3. STEP 2: STAKEHOLDER ROLE (Filtered Horizontal Row)
        potential_roles = persona_map[selected_group]
        valid_roles = [r for r in potential_roles if r in df_objections['Customer_Role'].unique()]

        if not valid_roles:
            valid_roles = df_objections['Customer_Role'].unique()

        st.markdown("<p style='color: #64748B; font-weight: 700; font-size: 0.8rem; margin-bottom: -10px;'>STEP 2: SELECT STAKEHOLDER ROLE</p>", unsafe_allow_html=True)
        selected_role = st.radio(
            "Select Role:",
            options=valid_roles,
            horizontal=True,
            label_visibility="collapsed",
            key="vault_role"
        )

        # Extract specific data
        role_data = df_objections[df_objections['Customer_Role'] == selected_role].iloc[0]

        # FIX 1: Remove double-double quotes from all text fields
        role_data = role_data.apply(lambda x: str(x).replace('"', '').strip())

        # 4. THE BATTLE CARD (The Hero Content)
        st.markdown(f"""
            <div style="margin-top: 30px; margin-bottom: 20px;">
                <h2 style="color: #0F172A; font-size: 1.8rem; font-weight: 900; border-left: 8px solid #1E3A8A; padding-left: 15px; line-height: 1.2;">
                    DEPARTMENT: {selected_group.upper()} <br>
                    STAKEHOLDER: {selected_role.upper()}
                </h2>
                <p style="color: #64748B; font-size: 1.1rem; font-weight: 500; margin-top: 10px;">
                    Primary Concern: <span style="color: #DC2626; font-weight: 700;">{role_data['The_Obstacle']}</span>
                </p>
                <div style="color: #991B1B; font-size: 0.75rem; font-style: italic; border-top: 1px solid #FEE2E2; padding-top: 10px;">
                    Source: {role_data['Refined_Source']}
                    </div>
            </div>
        """, unsafe_allow_html=True)

        # 5. OBJECTION VS RESPONSE (High-Impact Columns)
        obj_col, resp_col = st.columns(2)

        with obj_col:
            st.markdown("<h2 style='color: #DC2626; font-size: 1.8rem; font-weight: 900;'>THE OBJECTION</h2>", unsafe_allow_html=True)
            st.markdown(f"""
                <div style="background-color: #FEF2F2; border: 1px solid #FEE2E2; padding: 20px; border-radius: 8px; min-height: 220px; display: flex; flex-direction: column; justify-content: space-between;">
                    <p style="color: #7F1D1D; font-size: 1.4rem; font-weight: 500;">
                        {role_data['The_Sales_Objection']}
                    </p>
                </div>
            """, unsafe_allow_html=True)

        with resp_col:
            st.markdown("<h2 style='color: #16A34A; font-size: 1.8rem; font-weight: 900;'>THE WINNING SCRIPT</h2>", unsafe_allow_html=True)

            # (Your existing HTML block for the winning script is here)
            script_text = role_data['The_Winning_Response_(Solution)'] # UPDATE THIS NAME IF NEEDED

            st.markdown(f"""
                <div style="background-color: #F0FDF4; border: 1px solid #DCFCE7; padding: 20px; border-radius: 8px; min-height: 220px; display: flex; flex-direction: column; justify-content: space-between;">
                    <p style="color: #14532D; font-size: 1.4rem; font-weight: 500;">
                        {script_text}
                    </p>
                </div>
            """, unsafe_allow_html=True)

            # --- NEW SAVE BUTTON (CREATE) ---
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Save to My Playbook", key=f"save_{selected_role}", use_container_width=True):
                save_to_playbook(selected_role, script_text)
                st.success(f"Added {selected_role} script to Playbook!")
                st.rerun() # Instantly refreshes so the sidebar updates

    API_KEY = st.secrets["GEMINI_KEY"]
    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-flash-latest')

    st.markdown("---")
    st.markdown("### 3. AI Pitch Refiner")
    st.write("Encountered a unique scenario? Generate a custom, high-converting rebuttal on the fly.")

    # AI-assisted: Used ChatGPT to architect the st.session_state pattern
    # for preserving Gemini API responses across Streamlit's reruns
    # 1. Initialize Session State (Memory) for the AI Response
    if "ai_response" not in st.session_state:
        st.session_state.ai_response = None
    if "last_concern" not in st.session_state:
        st.session_state.last_concern = ""

    with st.container(border=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            user_concern = st.text_input("Enter the specific customer objection or concern:", placeholder="e.g., 'We don't have the budget until Q4'")
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            generate_btn = st.button("Generate Rebuttal", type="primary", use_container_width=True)

        # AI-assisted: Prompt engineering structure (validate → ROI pivot → CTA) was refined with ChatGPT guidance
        # 2. When the user clicks Generate, fetch from Gemini and save to memory
        if generate_btn and user_concern:
            with st.spinner('Analyzing objection and drafting response...'):
                try:
                    prompt = f"""
                    You are an elite Sales Engineer at a top tech firm.
                    A customer just raised this objection: "{user_concern}"
                    Provide a 3-sentence rebuttal script that:
                    1. Validates their concern.
                    2. Pivots to the ROI value of AI.
                    3. Ends with a call-to-action or a discovery question.
                    Keep it professional and persuasive.
                    """
                    response = model.generate_content(prompt)

                    # Store the result in session_state instead of a temporary variable
                    st.session_state.ai_response = response.text
                    st.session_state.last_concern = user_concern
                except Exception as e:
                    st.error(f"AI Service currently unavailable: {e}")

        # 3. If there is an AI response in memory, display it and show the Save button
        if st.session_state.ai_response:
            st.markdown(f"""
                <div style="background-color: #F8FAFC; border-left: 5px solid #8B5CF6; padding: 20px; border-radius: 8px; margin-top: 10px;">
                    <p style="color: #6D28D9; font-weight: 800; font-size: 0.9rem; text-transform: uppercase; margin-bottom: 5px;">AI-Optimized Script</p>
                    <p style="color: #334155; font-size: 1.1rem; line-height: 1.6;">{st.session_state.ai_response}</p>
                </div>
            """, unsafe_allow_html=True)

            # 4. Save to database button
            if st.button("Save this AI Script to Playbook", key="save_ai_script"):
                save_to_playbook(f"Custom: {st.session_state.last_concern[:20]}...", st.session_state.ai_response)
                st.session_state.ai_response = None # Clear memory after saving to reset the UI
                st.rerun() # Refresh the page to show it in Section 4

    # --- SECTION 3: MY SAVED PLAYBOOK ---
    st.markdown("---")
    st.markdown("### 4. My Saved Playbook")
    st.write("Your customized repository of validated objection handling scripts.")

    # Read from database
    playbook_df = get_playbook()

    if playbook_df.empty:
        st.info("No scripts saved yet. Click 'Save to My Playbook' on any script above to start building your repository.")
    else:
        # SEARCH BAR IMPLEMENTATION
        search_query = st.text_input("Search your playbook by role or keyword...", placeholder="e.g., CISO, budget, security")

        # Filter the dataframe if a search query exists
        if search_query:
            # Case-insensitive search across both the role and the script text
            mask = playbook_df['role'].str.contains(search_query, case=False, na=False) | playbook_df['script'].str.contains(search_query, case=False, na=False)
            playbook_df = playbook_df[mask]

        if playbook_df.empty:
            st.warning("No scripts match your search.")
        else:
            # THE GRID LAYOUT
            cols = st.columns(2)

            for index, row in playbook_df.iterrows():
                col = cols[index % 2]

                with col:
                    st.markdown(f"""
                    <div style="background-color: #FFFFFF; border: 1px solid #E2E8F0; padding: 15px; border-radius: 8px; margin-bottom: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); min-height: 180px;">
                        <div style="color: #1E3A8A; font-weight: 800; font-size: 1rem; margin-bottom: 8px;">
                            {row['role'].upper()}
                        </div>
                        <div style="color: #475569; font-size: 0.95rem; line-height: 1.5; margin-bottom: 15px;">
                            {row['script']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Action Buttons Container (Edit and Delete)
                    btn_col1, btn_col2 = st.columns(2)

                    with btn_col1:
                        with st.expander("Edit", expanded=False):
                            with st.form(key=f"edit_form_{row['id']}"):
                                updated_text = st.text_area("Update your script:", value=row['script'], height=150)
                                submit_edit = st.form_submit_button("Save Changes", type="primary")

                                if submit_edit:
                                    update_playbook(row['id'], updated_text)
                                    st.rerun()

                    with btn_col2:
                        # DELETE IMPLEMENTATION
                        if st.button("Remove", key=f"del_{row['id']}", use_container_width=True):
                            delete_from_playbook(row['id'])
                            st.rerun()
