"""Streamlit web UI for My_Whisper with hotkey configuration - WCAG compliant."""
import streamlit as st
import sys
from pathlib import Path
from datetime import datetime, timedelta
import uuid
import json
import pandas as pd
import io
import subprocess
import os
import tempfile

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import APP_NAME, APP_VERSION, DesignTokens
from src.db.models import init_db, get_session, History
from src.db.repository import HistoryRepository, DictionaryRepository, NotesRepository
from src.db.settings_manager import SettingsManager
from src.service.transcriber import Transcriber
from src.service.formatter import Formatter
from src.service.scheduler import scheduler

# Brand constants
BRAND_NAME = "Floyd Mouth"
BRAND_TAGLINE = "Easy STT"
BRAND_COMPANY = "Legacy AI / Floyd's Labs"
BRAND_COPYRIGHT = "© 2026"
BRAND_URL = "https://www.FloydsLabs.com"
LOGO_PATH = Path(__file__).parent.parent.parent / "assets" / "logo.png"

# Page config with brand favicon
favicon = "🎤" if not LOGO_PATH.exists() else str(LOGO_PATH)
st.set_page_config(
    page_title=f"{BRAND_NAME} - {BRAND_TAGLINE}",
    page_icon=favicon,
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': f'{BRAND_URL}/help',
        'Report a Bug': f'{BRAND_URL}/bugs',
        'About': f"""
        # {BRAND_NAME}
        **{BRAND_TAGLINE}** - Speech-to-Text Application
        
        Version: {APP_VERSION}
        
        Made by {BRAND_COMPANY}
        {BRAND_COPYRIGHT} All Rights Reserved
        """
    }
)
def get_theme_css(theme: str) -> str:
    """Generate CSS for the specified theme."""
    
    if theme == 'light':
        colors = {
            'bg_primary': '#FAFAFA',
            'bg_secondary': '#F3F4F6',
            'bg_card': 'rgba(255, 255, 255, 0.9)',
            'bg_input': 'rgba(255, 255, 255, 1)',
            'bg_sidebar': 'linear-gradient(180deg, #F3F4F6 0%, #FFFFFF 100%)',
            'text_primary': '#1F2937',
            'text_secondary': '#4B5563',
            'text_muted': '#6B7280',
            'brand_cyan': '#0891B2',
            'brand_pink': '#DB2777',
            'brand_gold': '#D97706',
            'brand_green': '#059669',
            'border_color': 'rgba(8, 145, 178, 0.3)',
            'glow_cyan': '0 2px 8px rgba(8, 145, 178, 0.15)',
            'glow_pink': '0 2px 8px rgba(219, 39, 119, 0.15)',
            'text_shadow': 'none',
            'logo_shadow': '0 4px 20px rgba(8, 145, 178, 0.2)',
            'hover_shadow': '0 4px 12px rgba(219, 39, 119, 0.3)',
        }
    else:  # dark theme
        colors = {
            'bg_primary': '#0D0D0D',
            'bg_secondary': '#1A0A1F',
            'bg_card': 'rgba(26, 10, 31, 0.8)',
            'bg_input': 'rgba(26, 10, 31, 0.6)',
            'bg_sidebar': 'linear-gradient(180deg, #1A0A1F 0%, #0D0D0D 100%)',
            'text_primary': '#F8F8F8',
            'text_secondary': '#B8B8B8',
            'text_muted': '#888888',
            'brand_cyan': '#00D4FF',
            'brand_pink': '#FF1493',
            'brand_gold': '#FFD700',
            'brand_green': '#00FF7F',
            'border_color': 'rgba(0, 212, 255, 0.3)',
            'glow_cyan': '0 0 20px rgba(0, 212, 255, 0.3)',
            'glow_pink': '0 0 20px rgba(255, 20, 147, 0.4)',
            'text_shadow': '0 0 10px rgba(0, 212, 255, 0.3)',
            'logo_shadow': '0 0 30px rgba(0, 212, 255, 0.3), 0 0 60px rgba(255, 20, 147, 0.2)',
            'hover_shadow': '0 0 25px rgba(255, 20, 147, 0.5)',
        }
    
    return f"""
<style>
    /* {theme.upper()} THEME - Floyd's Labs / Legacy AI */
    
    /* Base app styling */
    .stApp {{
        background-color: {colors['bg_primary']} !important;
        color: {colors['text_primary']} !important;
    }}
    
    /* Main content area */
    .main .block-container {{
        background-color: {colors['bg_primary']} !important;
        color: {colors['text_primary']} !important;
    }}
    
    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background: {colors['bg_sidebar']} !important;
        color: {colors['text_primary']} !important;
        border-right: 1px solid {colors['border_color']} !important;
    }}
    section[data-testid="stSidebar"] * {{
        color: {colors['text_primary']} !important;
    }}
    
    /* Headers */
    h1, h2, h3 {{
        color: {colors['brand_cyan']} !important;
        text-shadow: {colors['text_shadow']} !important;
    }}
    h4, h5, h6 {{
        color: {colors['text_primary']} !important;
    }}
    
    /* All text */
    .stMarkdown, .stText, p, span {{
        color: {colors['text_primary']} !important;
    }}
    
    /* Captions */
    .stCaption, small {{
        color: {colors['text_secondary']} !important;
    }}
    
    /* Buttons */
    .stButton>button {{
        background: linear-gradient(135deg, {colors['brand_pink']} 0%, #FF69B4 100%) !important;
        color: #FFFFFF !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        border: none !important;
        box-shadow: {colors['glow_pink']} !important;
        transition: all 0.3s ease !important;
    }}
    .stButton>button:hover {{
        transform: translateY(-2px) !important;
        box-shadow: {colors['hover_shadow']} !important;
    }}
    .stButton>button:focus {{
        outline: 2px solid {colors['brand_cyan']} !important;
        outline-offset: 2px !important;
    }}
    
    /* Primary buttons */
    .stButton>button[kind="primary"] {{
        background: linear-gradient(135deg, {colors['brand_cyan']} 0%, #00A8CC 100%) !important;
        box-shadow: {colors['glow_cyan']} !important;
    }}
    
    /* Focus indicators */
    *:focus {{
        outline: 2px solid {colors['brand_cyan']} !important;
        outline-offset: 2px !important;
    }}
    
    /* Hotkey display */
    .hotkey-display {{
        font-family: monospace !important;
        background: {colors['bg_card']} !important;
        color: {colors['brand_cyan']} !important;
        padding: 8px 16px !important;
        border-radius: 8px !important;
        font-size: 14px !important;
        display: inline-block !important;
        border: 1px solid {colors['border_color']} !important;
        box-shadow: {colors['glow_cyan']} !important;
    }}
    
    /* Status indicators */
    .status-recording {{
        background-color: rgba(255, 20, 147, 0.2) !important;
        color: {colors['brand_pink']} !important;
        padding: 8px 16px !important;
        border-radius: 6px !important;
        border-left: 4px solid {colors['brand_pink']} !important;
    }}
    
    .status-success {{
        background-color: rgba(0, 255, 127, 0.2) !important;
        color: {colors['brand_green']} !important;
        padding: 8px 16px !important;
        border-radius: 6px !important;
        border-left: 4px solid {colors['brand_green']} !important;
    }}
    
    /* Metric cards */
    .metric-card, .stMetric {{
        background: {colors['bg_card']} !important;
        padding: 1rem !important;
        border-radius: 12px !important;
        border: 1px solid {colors['border_color']} !important;
        color: {colors['text_primary']} !important;
        box-shadow: {colors['glow_cyan']} !important;
    }}
    .stMetric label {{
        color: {colors['text_secondary']} !important;
    }}
    .stMetric [data-testid="stMetricValue"] {{
        color: {colors['brand_cyan']} !important;
    }}
    
    /* Expander headers */
    .streamlit-expanderHeader, details summary {{
        color: {colors['text_primary']} !important;
        font-weight: 500 !important;
        background: {colors['bg_input']} !important;
        border: 1px solid {colors['border_color']} !important;
        border-radius: 8px !important;
    }}
    
    /* Tab styling */
    .stTabs [role="tab"] {{
        color: {colors['text_secondary']} !important;
        border-bottom: 2px solid transparent !important;
    }}
    .stTabs [role="tab"][aria-selected="true"] {{
        color: {colors['brand_cyan']} !important;
        border-bottom-color: {colors['brand_cyan']} !important;
    }}
    .stTabs [role="tab"]:hover {{
        color: {colors['brand_pink']} !important;
    }}
    
    /* Text inputs */
    .stTextInput>div>div>input,
    .stTextArea>div>div>textarea {{
        border: 1px solid {colors['border_color']} !important;
        border-radius: 8px !important;
        color: {colors['text_primary']} !important;
        background-color: {colors['bg_input']} !important;
    }}
    .stTextInput>div>div>input:focus,
    .stTextArea>div>div>textarea:focus {{
        border-color: {colors['brand_cyan']} !important;
        box-shadow: {colors['glow_cyan']} !important;
    }}
    .stTextInput label, .stTextArea label {{
        color: {colors['text_primary']} !important;
    }}
    
    /* Checkbox and radio */
    .stCheckbox label, .stRadio label {{
        color: {colors['text_primary']} !important;
    }}
    
    /* Select box */
    .stSelectbox label {{
        color: {colors['text_primary']} !important;
    }}
    .stSelectbox div[data-baseweb="select"] {{
        background-color: {colors['bg_input']} !important;
        border-color: {colors['border_color']} !important;
    }}
    
    /* Code blocks */
    code, pre {{
        background-color: {colors['bg_secondary']} !important;
        color: {colors['brand_cyan']} !important;
        border: 1px solid {colors['border_color']} !important;
    }}
    
    /* Alert boxes */
    .stAlert {{
        background: {colors['bg_card']} !important;
        color: {colors['text_primary']} !important;
        border: 1px solid {colors['border_color']} !important;
    }}
    .stAlert[data-baseweb="notification"] {{
        color: {colors['text_primary']} !important;
    }}
    .stAlert[data-baseweb="notification"][kind="info"] {{
        border-left: 4px solid {colors['brand_cyan']} !important;
    }}
    .stAlert[data-baseweb="notification"][kind="success"] {{
        border-left: 4px solid {colors['brand_green']} !important;
    }}
    .stAlert[data-baseweb="notification"][kind="warning"] {{
        border-left: 4px solid {colors['brand_gold']} !important;
    }}
    .stAlert[data-baseweb="notification"][kind="error"] {{
        border-left: 4px solid {colors['brand_pink']} !important;
    }}
    
    /* Data frames */
    .stDataFrame {{
        background: {colors['bg_card']} !important;
        color: {colors['text_primary']} !important;
        border: 1px solid {colors['border_color']} !important;
    }}
    
    /* Dividers */
    hr {{
        border-color: {colors['border_color']} !important;
    }}
    
    /* Sidebar logo */
    .sidebar-logo {{
        text-align: center;
        padding: 1rem 0;
        margin-bottom: 1rem;
    }}
    .sidebar-logo img {{
        max-width: 100%;
        border-radius: 12px;
        box-shadow: {colors['logo_shadow']} !important;
    }}
    
    /* Brand footer */
    .brand-footer {{
        text-align: center;
        padding: 1rem;
        margin-top: 2rem;
        border-top: 1px solid {colors['border_color']};
        font-size: 0.85rem;
    }}
    .brand-footer a {{
        color: {colors['brand_cyan']} !important;
        text-decoration: none;
    }}
    .brand-footer a:hover {{
        color: {colors['brand_pink']} !important;
    }}
    
    /* Skip link */
    .skip-link {{
        position: absolute;
        top: -40px;
        left: 0;
        background: {colors['brand_cyan']} !important;
        color: white !important;
        padding: 8px;
        z-index: 100;
        transition: top 0.3s;
    }}
    .skip-link:focus {{
        top: 0;
    }}
    
    /* Theme toggle button styling */
    .theme-toggle-active {{
        background: linear-gradient(135deg, {colors['brand_cyan']} 0%, {colors['brand_pink']} 100%) !important;
    }}
    
    /* High contrast mode */
    @media (prefers-contrast: high) {{
        .stButton>button {{
            border: 2px solid currentColor !important;
        }}
        .hotkey-display {{
            border: 2px solid currentColor !important;
        }}
    }}
    
    /* Reduced motion */
    @media (prefers-reduced-motion: reduce) {{
        * {{
            transition: none !important;
            animation: none !important;
        }}
    }}
    
    /* Chart styling */
    .stLineChart, .stBarChart, .stAreaChart {{
        background: {colors['bg_card']} !important;
        border: 1px solid {colors['border_color']} !important;
        border-radius: 8px !important;
        padding: 10px !important;
    }}
    
    /* Download button styling */
    .stDownloadButton>button {{
        background: linear-gradient(135deg, {colors['brand_green']} 0%, #00CC66 100%) !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 8px rgba(0, 255, 127, 0.3) !important;
    }}
    .stDownloadButton>button:hover {{
        box-shadow: 0 4px 12px rgba(0, 255, 127, 0.5) !important;
    }}
    
    /* File uploader styling */
    .stFileUploader {{
        background: {colors['bg_card']} !important;
        border: 2px dashed {colors['border_color']} !important;
        border-radius: 8px !important;
        padding: 20px !important;
    }}
    .stFileUploader section {{
        background: transparent !important;
    }}
    
    /* Progress bar styling */
    .stProgress > div > div > div {{
        background: linear-gradient(90deg, {colors['brand_cyan']} 0%, {colors['brand_pink']} 100%) !important;
    }}
    
    /* Toast notification styling */
    .stToast {{
        background: {colors['bg_card']} !important;
        border: 1px solid {colors['brand_green']} !important;
        border-left: 4px solid {colors['brand_green']} !important;
    }}
    
    /* Spinner styling */
    .stSpinner {{
        color: {colors['brand_cyan']} !important;
    }}
    
    /* Icon action buttons - compact Lucide style */
    div[data-testid="column"] .stButton > button {{
        font-size: 14px !important;
    }}
</style>

<!-- Skip to main content link -->
<a href="#main-content" class="skip-link">Skip to main content</a>
"""

def apply_theme(theme: str):
    """Apply theme by injecting CSS."""
    st.markdown(get_theme_css(theme), unsafe_allow_html=True)

# Initialize session state
if 'db_initialized' not in st.session_state:
    init_db()
    st.session_state['db_initialized'] = True
    st.session_state['session'] = get_session()
    st.session_state['transcriber'] = Transcriber()
    st.session_state['formatter'] = Formatter()
    st.session_state['settings'] = SettingsManager()
    scheduler.start()

# Initialize theme from settings or default to dark
if 'theme' not in st.session_state:
    st.session_state['theme'] = st.session_state['settings'].get('ui_theme', 'dark')

# Apply theme CSS
apply_theme(st.session_state['theme'])

# Get repositories
session = st.session_state['session']
history_repo = HistoryRepository(session)
dict_repo = DictionaryRepository(session)
notes_repo = NotesRepository(session)
settings = st.session_state['settings']

# Sidebar branding with logo
if LOGO_PATH.exists():
    st.sidebar.markdown('<div class="sidebar-logo">', unsafe_allow_html=True)
    st.sidebar.image(str(LOGO_PATH), width='stretch')
    st.sidebar.markdown('</div>', unsafe_allow_html=True)
else:
    st.sidebar.title(BRAND_NAME)
    st.sidebar.caption(BRAND_TAGLINE)

st.sidebar.caption(f"Version {APP_VERSION}")

# Service status indicator
import subprocess
try:
    result = subprocess.run(['pgrep', '-f', 'app_service'], capture_output=True, text=True)
    service_running = bool(result.stdout.strip())
except:
    service_running = False

status_color = "#00FF7F" if service_running else "#FF6B6B"
status_text = "🟢 Service Running" if service_running else "🔴 Service Stopped"
st.sidebar.markdown(f'<span style="color: {status_color}; font-weight: 500;">{status_text}</span>', unsafe_allow_html=True)
if not service_running:
    st.sidebar.caption("Run `./run.sh --service` to start")

# Theme toggle
st.sidebar.divider()
current_theme = st.session_state.get('theme', 'dark')
theme_col1, theme_col2 = st.sidebar.columns([1, 1])
with theme_col1:
    if st.button("🌙 Dark" if current_theme == 'light' else "☀️ Light", width='stretch', help="Toggle theme"):
        new_theme = 'light' if current_theme == 'dark' else 'dark'
        st.session_state['theme'] = new_theme
        settings.set('ui_theme', new_theme)
        st.rerun()

page = st.sidebar.radio(
    "Navigation menu",
    ["Live Capture", "History", "Dictionary", "Notes", "Settings"],
    label_visibility="visible"
)

# Sidebar: Current hotkey display with proper labeling
st.sidebar.divider()
hotkey_label = settings.get("hotkey_dictate_label", "Ctrl+Option")
hotkey_mode = settings.get_dictation_mode()
st.sidebar.markdown(f'**Dictation hotkey:** <kbd aria-label="Dictation hotkey: {hotkey_label}">{hotkey_label}</kbd>', unsafe_allow_html=True)
st.sidebar.caption(f"Mode: {'Hold to talk' if hotkey_mode == 'hold' else 'Toggle to start/stop'}")
st.sidebar.caption("Database: ~/.mywhisper/mywhisper.db")

# Main content area with landmark
main_content = st.container()

# === LIVE CAPTURE PAGE ===
if page == "Live Capture":
    with main_content:
        st.markdown('<div id="main-content" tabindex="-1"></div>', unsafe_allow_html=True)
        st.header("Live Transcription", anchor="live-transcription")
        
        # Quick stats with accessible labels
        col1, col2, col3, col4 = st.columns(4)
        recent = history_repo.get_recent(limit=100)
        
        with col1:
            st.metric(label="Total Transcripts", value=len(recent))
        with col2:
            total_words = sum(r.numWords or 0 for r in recent)
            st.metric(label="Total Words", value=f"{total_words:,}")
        with col3:
            favorites = len([r for r in recent if r.isFavorite])
            st.metric(label="Favorites Count", value=favorites)
        with col4:
            st.metric(label="Model", value=settings.get("default_model", "base"))
        
        st.divider()
        
        # Usage Statistics Charts
        st.subheader("📊 Usage Statistics", anchor="usage-stats")
        
        if recent:
            # Prepare data for charts
            chart_data = []
            for r in recent:
                if r.timestamp:
                    chart_data.append({
                        'date': r.timestamp.date(),
                        'words': r.numWords or 0,
                        'duration': r.durationSeconds or 0,
                        'hour': r.timestamp.hour
                    })
            
            if chart_data:
                df_chart = pd.DataFrame(chart_data)
                
                col_chart1, col_chart2 = st.columns(2)
                
                with col_chart1:
                    # Transcripts by day
                    daily_counts = df_chart.groupby('date').size().reset_index(name='count')
                    daily_counts['date'] = pd.to_datetime(daily_counts['date'])
                    daily_counts = daily_counts.sort_values('date')
                    
                    st.caption("📈 Transcripts Over Time (Last 7 Days)")
                    st.line_chart(daily_counts.set_index('date'), height=150)
                
                with col_chart2:
                    # Words by day
                    daily_words = df_chart.groupby('date')['words'].sum().reset_index()
                    daily_words['date'] = pd.to_datetime(daily_words['date'])
                    daily_words = daily_words.sort_values('date')
                    
                    st.caption("📝 Words Transcribed Per Day")
                    st.bar_chart(daily_words.set_index('date'), height=150)
                
                # Hourly distribution
                col_chart3, col_chart4 = st.columns(2)
                
                with col_chart3:
                    hourly_counts = df_chart.groupby('hour').size().reset_index(name='count')
                    st.caption("⏰ Usage by Hour of Day")
                    st.bar_chart(hourly_counts.set_index('hour'), height=150)
                
                with col_chart4:
                    # Activity heatmap data
                    total_duration = df_chart['duration'].sum()
                    avg_words = df_chart['words'].mean()
                    
                    st.metric("Total Recording Time", f"{total_duration/60:.1f} min")
                    st.metric("Avg Words/Transcript", f"{avg_words:.1f}")
                    st.metric("Best Day", df_chart.groupby('date')['words'].sum().idxmax().strftime('%a %m/%d') if len(df_chart) > 0 else "N/A")
        else:
            st.info("Start transcribing to see usage statistics!")
        
        st.divider()
        
        # Dictation instructions with proper heading hierarchy
        st.subheader("How to Dictate", anchor="how-to-dictate")
        
        st.markdown(f"""
        ### Push-to-Talk Mode
        
        Follow these steps to dictate text:
        
        1. **Hold** <kbd aria-label="Control Option">{hotkey_label}</kbd> to start recording
        2. **Speak** your text clearly into the microphone
        3. **Release** <kbd aria-label="Control Option">{hotkey_label}</kbd> to stop and transcribe
        
        The text will be automatically:
        
        - Formatted with your dictionary replacements
        - Injected into the active application
        - Saved to history for later reference
        
        ### Run the Dictation Service
        
        To enable push-to-talk and the overlay window, run in terminal:
        
        ```
        ./run.sh --service
        ```
        
        Or start the service with overlay:
        
        ```
        source .venv/bin/activate
        python -m src.service.app_service
        ```
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Batch transcription section
        st.subheader("📁 Batch Transcription", anchor="batch-transcription")
        st.caption("Upload audio files to transcribe them in bulk")
        
        uploaded_files = st.file_uploader(
            "Upload audio files",
            type=["wav", "mp3", "m4a", "flac", "ogg", "webm"],
            accept_multiple_files=True,
            help="Supported formats: WAV, MP3, M4A, FLAC, OGG, WebM"
        )
        
        if uploaded_files:
            st.write(f"**{len(uploaded_files)} file(s) selected**")
            
            # Initialize batch results in session state
            if 'batch_results' not in st.session_state:
                st.session_state['batch_results'] = []
            
            col_batch1, col_batch2 = st.columns(2)
            
            with col_batch1:
                if st.button("🔄 Transcribe All Files", type="primary", width='stretch'):
                    st.session_state['batch_results'] = []
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    transcriber = st.session_state['transcriber']
                    formatter = st.session_state['formatter']
                    
                    for idx, uploaded_file in enumerate(uploaded_files):
                        status_text.text(f"Processing: {uploaded_file.name} ({idx + 1}/{len(uploaded_files)})")
                        progress_bar.progress((idx + 1) / len(uploaded_files))
                        
                        try:
                            # Read audio bytes
                            audio_bytes = uploaded_file.read()
                            
                            # Create temporary file for transcription
                            import tempfile
                            import os
                            
                            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
                                tmp.write(audio_bytes)
                                tmp_path = tmp.name
                            
                            # Transcribe
                            with st.spinner(f"Transcribing {uploaded_file.name}..."):
                                result = transcriber.transcribe(tmp_path)
                            
                            # Clean up temp file
                            os.unlink(tmp_path)
                            
                            # Format text
                            formatted = formatter.format(result.get('text', ''))
                            
                            # Store result
                            st.session_state['batch_results'].append({
                                'filename': uploaded_file.name,
                                'original': result.get('text', ''),
                                'formatted': formatted,
                                'language': result.get('language', 'unknown'),
                                'success': True
                            })
                            
                        except Exception as e:
                            st.session_state['batch_results'].append({
                                'filename': uploaded_file.name,
                                'error': str(e),
                                'success': False
                            })
                    
                    status_text.text("✅ Batch transcription complete!")
                    st.toast(f"Transcribed {len(uploaded_files)} files!", icon="🎉")
                    if len(uploaded_files) >= 5:
                        st.balloons()
                    st.rerun()
            
            with col_batch2:
                if st.session_state['batch_results']:
                    if st.button("🗑️ Clear Results", width='stretch'):
                        st.session_state['batch_results'] = []
                        st.rerun()
            
            # Display batch results
            if st.session_state['batch_results']:
                st.divider()
                st.subheader("📋 Batch Results")
                
                for result in st.session_state['batch_results']:
                    if result['success']:
                        with st.expander(f"✅ {result['filename']}", expanded=False):
                            st.write(f"**Language:** {result['language']}")
                            st.write("**Formatted Text:**")
                            st.write(result['formatted'])
                            
                            # Download button for this result
                            st.download_button(
                                label="📥 Download Transcript",
                                data=result['formatted'],
                                file_name=f"{result['filename']}_transcript.txt",
                                mime="text/plain",
                                key=f"dl_{result['filename']}"
                            )
                    else:
                        with st.expander(f"❌ {result['filename']}", expanded=False):
                            st.error(f"Error: {result['error']}")
                
                # Export all results
                if st.session_state['batch_results']:
                    all_text = "\n\n---\n\n".join([
                        f"File: {r['filename']}\n\n{r.get('formatted', r.get('original', 'Error'))}"
                        for r in st.session_state['batch_results'] if r['success']
                    ])
                    st.download_button(
                        label="📥 Export All Transcripts",
                        data=all_text,
                        file_name=f"batch_transcripts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        mime="text/plain"
                    )
        
        st.divider()
        
        # Recent transcriptions
        st.subheader("Recent Transcripts", anchor="recent-transcripts")
        recent = history_repo.get_recent(limit=10)
        
        if recent:
            for i, item in enumerate(recent):
                time_str = item.timestamp.strftime('%H:%M') if item.timestamp else "Now"
                text_preview = (item.formattedText or item.asrText)[:100]
                fav_indicator = "★ " if item.isFavorite else ""
                
                # Expander header shows timestamp and transcript preview
                with st.expander(f"**{time_str}** {fav_indicator}• {text_preview}...", expanded=False):
                    # Quick action buttons INSIDE the card
                    qcol1, qcol2, qcol3 = st.columns([9, 0.5, 0.5])
                    with qcol2:
                        if st.button("⧉", key=f"qcopy_{item.id}", help="Copy to clipboard"):
                            try:
                                import pyperclip
                                pyperclip.copy(item.formattedText or item.asrText)
                                st.toast("Copied!")
                            except:
                                pass
                    with qcol3:
                        fav_icon = "★" if item.isFavorite else "☆"
                        if st.button(fav_icon, key=f"qfav_{item.id}", help="Toggle favorite"):
                            item.isFavorite = not item.isFavorite
                            session.commit()
                            st.rerun()
                    
                    st.divider()
                    col_text, col_meta = st.columns([3, 1])
                    
                    with col_text:
                        st.text_area(
                            "Transcript text", 
                            item.formattedText or item.asrText, 
                            height=80, 
                            disabled=True,
                            key=f"text_{item.id}",
                            help="Full transcript text (read-only)"
                        )
                    
                    with col_meta:
                        st.caption(f"Words: {item.numWords or 'N/A'}")
                        st.caption(f"Duration: {item.durationSeconds:.1f}s" if item.durationSeconds else "Duration: N/A")
                        st.caption(f"Language: {item.language or 'N/A'}")
                    
                    # Additional actions
                    if item.isFavorite and st.button("Assign hotkey", key=f"hotkey_{item.id}"):
                        st.session_state['assign_hotkey_to'] = item.id
                
                st.divider()
        else:
            st.info("No transcripts yet. Start the dictation service to create your first one!")

# === HISTORY PAGE ===
elif page == "History":
    with main_content:
        st.markdown('<div id="main-content" tabindex="-1"></div>', unsafe_allow_html=True)
        st.header("Transcript History", anchor="history")
        
        # Search and filters with proper labels
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            search_query = st.text_input(
                "Search transcripts", 
                key="history_search",
                placeholder="Enter search terms...",
                help="Search through transcript text"
            )
        
        with col2:
            filter_fav = st.checkbox(
                "Show favorites only", 
                key="filter_favorites",
                help="Filter to show only favorited transcripts"
            )
        
        with col3:
            limit = st.selectbox(
                "Number of results", 
                [25, 50, 100], 
                index=1,
                help="Maximum number of transcripts to display"
            )
        
        # Date range filter
        col_date1, col_date2 = st.columns(2)
        with col_date1:
            date_start = st.date_input(
                "From date",
                value=None,
                key="date_start",
                help="Filter transcripts from this date"
            )
        with col_date2:
            date_end = st.date_input(
                "To date",
                value=None,
                key="date_end",
                help="Filter transcripts until this date"
            )
        
        # Get results
        if search_query:
            results = history_repo.search(search_query, limit=limit)
        else:
            results = history_repo.get_recent(limit=limit)
        
        if filter_fav:
            results = [r for r in results if r.isFavorite]
        
        # Apply date filter
        if date_start:
            results = [r for r in results if r.timestamp and r.timestamp.date() >= date_start]
        if date_end:
            results = [r for r in results if r.timestamp and r.timestamp.date() <= date_end]
        
        st.caption(f"Showing {len(results)} transcript{'s' if len(results) != 1 else ''}")
        
        # Export buttons
        if results:
            col_export1, col_export2, col_export3 = st.columns([1, 1, 2])
            
            with col_export1:
                # CSV Export
                csv_data = []
                for r in results:
                    csv_data.append({
                        'ID': r.id,
                        'Timestamp': r.timestamp.strftime('%Y-%m-%d %H:%M:%S') if r.timestamp else '',
                        'Original Text': r.asrText or '',
                        'Formatted Text': r.formattedText or '',
                        'Words': r.numWords or 0,
                        'Duration (s)': r.durationSeconds or 0,
                        'Language': r.language or '',
                        'Model': r.modelUsed or '',
                        'Favorite': r.isFavorite or False,
                        'Hotkey': r.hotkeyLabel or ''
                    })
                df_export = pd.DataFrame(csv_data)
                csv_buffer = io.StringIO()
                df_export.to_csv(csv_buffer, index=False)
                csv_bytes = csv_buffer.getvalue().encode('utf-8')
                
                st.download_button(
                    label="📥 Export CSV",
                    data=csv_bytes,
                    file_name=f"floyd_mouth_transcripts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    help="Download all filtered transcripts as CSV"
                )
            
            with col_export2:
                # JSON Export
                json_data = []
                for r in results:
                    json_data.append({
                        'id': r.id,
                        'timestamp': r.timestamp.isoformat() if r.timestamp else None,
                        'asrText': r.asrText,
                        'formattedText': r.formattedText,
                        'numWords': r.numWords,
                        'durationSeconds': r.durationSeconds,
                        'language': r.language,
                        'modelUsed': r.modelUsed,
                        'isFavorite': r.isFavorite,
                        'hotkeyLabel': r.hotkeyLabel
                    })
                json_bytes = json.dumps(json_data, indent=2).encode('utf-8')
                
                st.download_button(
                    label="📥 Export JSON",
                    data=json_bytes,
                    file_name=f"floyd_mouth_transcripts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json",
                    help="Download all filtered transcripts as JSON"
                )
        
        for item in results:
            time_str = item.timestamp.strftime('%Y-%m-%d %H:%M') if item.timestamp else "Date not available"
            text_preview = (item.formattedText or item.asrText)[:80]
            fav_indicator = "★ " if item.isFavorite else ""
            hotkey_indicator = f"[{item.hotkeyLabel}] " if item.hotkeyLabel else ""
            
            # Expander header shows timestamp and transcript preview
            with st.expander(f"**{time_str}** {fav_indicator}{hotkey_indicator}• {text_preview}..."):
                # Quick action buttons INSIDE the card
                qcol1, qcol2, qcol3 = st.columns([9, 0.5, 0.5])
                with qcol2:
                    if st.button("⧉", key=f"hqcopy_{item.id}", help="Copy to clipboard"):
                        try:
                            import pyperclip
                            pyperclip.copy(item.formattedText or item.asrText)
                            st.toast("Copied!")
                        except:
                            pass
                with qcol3:
                    fav_icon = "★" if item.isFavorite else "☆"
                    if st.button(fav_icon, key=f"hqfav_{item.id}", help="Toggle favorite"):
                        item.isFavorite = not item.isFavorite
                        if not item.isFavorite and item.hotkey:
                            item.hotkey = None
                            item.hotkeyLabel = None
                        session.commit()
                        st.rerun()
                
                st.divider()
                tabs = st.tabs(["Formatted Text", "Original Text", "Metadata", "Actions"])
                
                with tabs[0]:
                    current_text = item.formattedText or item.asrText
                    edited = st.text_area(
                        "Edit formatted text",
                        value=current_text,
                        key=f"edit_formatted_{item.id}",
                        height=150,
                        label_visibility="collapsed",
                    )
                    if st.button("Save & Learn", key=f"save_learn_{item.id}"):
                        if edited != current_text:
                            original_text = current_text
                            item.formattedText = edited
                            session.commit()
                            # Feed correction to adaptive learning
                            try:
                                fmt = Formatter(session=session)
                                fmt.persist_correction(original_text, edited)
                                st.toast("Saved & learned correction!")
                            except Exception:
                                st.toast("Saved (learning unavailable)")
                            st.rerun()
                        else:
                            st.toast("No changes to save")
                
                with tabs[1]:
                    st.code(item.asrText, language=None)
                
                with tabs[2]:
                    m1, m2, m3 = st.columns(3)
                    with m1:
                        st.write(f"**Duration:** {item.durationSeconds:.2f} seconds" if item.durationSeconds else "**Duration:** Not available")
                        st.write(f"**Words:** {item.numWords}" if item.numWords else "**Words:** Not available")
                    with m2:
                        st.write(f"**Language:** {item.language or 'Not available'}")
                        st.write(f"**Model:** {item.modelUsed or 'Not available'}")
                    with m3:
                        st.write(f"**Favorite:** {'Yes' if item.isFavorite else 'No'}")
                        st.write(f"**Hotkey:** {item.hotkeyLabel or 'None assigned'}")
                    
                    # Audio playback if available
                    if item.audioPath:
                        import os
                        audio_full_path = os.path.expanduser(item.audioPath)
                        if os.path.exists(audio_full_path):
                            st.divider()
                            st.subheader("🔊 Audio Playback")
                            try:
                                with open(audio_full_path, 'rb') as audio_file:
                                    audio_bytes = audio_file.read()
                                st.audio(audio_bytes, format="audio/wav")
                            except Exception as e:
                                st.caption(f"Could not load audio: {e}")
                
                with tabs[3]:
                    # Copy button
                    if st.button("Copy to clipboard", key=f"hist_copy_{item.id}"):
                        try:
                            import pyperclip
                            pyperclip.copy(item.formattedText or item.asrText)
                            st.toast("Copied to clipboard!")
                        except:
                            st.warning("Copy failed - clipboard not available")
                    
                    # Favorite toggle
                    fav_label = "⭐ Remove from favorites" if item.isFavorite else "☆ Add to favorites"
                    if st.button(fav_label, key=f"hist_fav_{item.id}"):
                        item.isFavorite = not item.isFavorite
                        if not item.isFavorite and item.hotkey:
                            item.hotkey = None
                            item.hotkeyLabel = None
                        session.commit()
                        
                        if item.isFavorite:
                            st.toast("Added to favorites! ⭐", icon="⭐")
                            # Celebration for milestones
                            total_favs = len(session.query(History).filter(History.isFavorite == True).all())
                            if total_favs == 10:
                                st.balloons()
                                st.toast("🎉 10 favorites reached!", icon="🎉")
                            elif total_favs == 50:
                                st.snow()
                                st.toast("🎊 50 favorites! You're a power user!", icon="🎊")
                        else:
                            st.toast("Removed from favorites", icon="☆")
                        st.rerun()
                    
                    # Assign hotkey (for favorites)
                    if item.isFavorite:
                        st.subheader("Assign Quick-Paste Hotkey")
                        
                        hotkey_options = {
                            "Cmd+1": "<cmd>+1",
                            "Cmd+2": "<cmd>+2",
                            "Cmd+3": "<cmd>+3",
                            "Cmd+4": "<cmd>+4",
                            "Cmd+5": "<cmd>+5",
                            "Cmd+Shift+1": "<cmd>+<shift>+1",
                            "Cmd+Shift+2": "<cmd>+<shift>+2",
                        }
                        
                        current_hotkey = item.hotkeyLabel or "None"
                        st.caption(f"Current hotkey: **{current_hotkey}**")
                        
                        col_h1, col_h2 = st.columns(2)
                        with col_h1:
                            new_hotkey_label = st.selectbox(
                                "Select hotkey to assign",
                                list(hotkey_options.keys()),
                                key=f"hotkey_select_{item.id}",
                                help="Choose a keyboard shortcut for quick-pasting this transcript"
                            )
                        
                        with col_h2:
                            if st.button("Assign hotkey", key=f"assign_hotkey_{item.id}"):
                                # Check if hotkey is already used
                                existing = session.query(History).filter(
                                    History.hotkey == hotkey_options[new_hotkey_label],
                                    History.id != item.id
                                ).first()
                                
                                if existing:
                                    st.warning("This hotkey is already assigned to another transcript")
                                else:
                                    item.hotkey = hotkey_options[new_hotkey_label]
                                    item.hotkeyLabel = new_hotkey_label
                                    session.commit()
                                    st.success(f"Hotkey {new_hotkey_label} assigned successfully")
                                    st.rerun()
                        
                        if item.hotkey:
                            if st.button("Remove hotkey assignment", key=f"remove_hotkey_{item.id}"):
                                item.hotkey = None
                                item.hotkeyLabel = None
                                session.commit()
                                st.rerun()

# === DICTIONARY PAGE ===
elif page == "Dictionary":
    with main_content:
        st.markdown('<div id="main-content" tabindex="-1"></div>', unsafe_allow_html=True)
        st.header("Dictionary and Snippets", anchor="dictionary")
        
        tab1, tab2 = st.tabs(["Dictionary Entries", "Text Snippets"])
        
        with tab1:
            # Add new entry
            with st.expander("Add new dictionary entry", expanded=False):
                col1, col2 = st.columns(2)
                with col1:
                    new_phrase = st.text_input(
                        "Phrase to replace",
                        key="new_phrase",
                        placeholder="Enter phrase...",
                        help="The word or phrase that will be replaced"
                    )
                with col2:
                    new_replacement = st.text_input(
                        "Replacement text",
                        key="new_replacement",
                        placeholder="Enter replacement...",
                        help="The text that will replace the original phrase"
                    )
                
                if st.button("Add dictionary entry", type="primary"):
                    if new_phrase and new_replacement:
                        try:
                            dict_repo.add_manual(new_phrase, new_replacement, is_snippet=False)
                            st.session_state['formatter'].invalidate_cache()
                            st.toast(f"✅ Added: '{new_phrase}' → '{new_replacement}'", icon="📝")
                            
                            # Celebration for dictionary milestones
                            total_entries = len(dict_repo.get_all_enabled())
                            if total_entries == 10:
                                st.balloons()
                                st.toast("🎉 10 dictionary entries!", icon="🎉")
                            elif total_entries == 25:
                                st.snow()
                                st.toast("🏆 25 entries! Vocabulary master!", icon="🏆")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error adding entry: {e}")
                    else:
                        st.warning("Please fill in both fields")
            
            # List entries
            entries = dict_repo.get_all_enabled()
            entries = [e for e in entries if not e.isSnippet]
            
            st.subheader(f"Dictionary Entries ({len(entries)})")
            
            if entries:
                for entry in entries:
                    col1, col2, col3 = st.columns([3, 3, 1])
                    with col1:
                        st.write(f"**{entry.phrase}**")
                    with col2:
                        st.write(f"→ {entry.replacement}")
                    with col3:
                        st.caption(f"Used: {entry.frequencyUsed or 0} times")
                        if st.button("Delete", key=f"del_dict_{entry.id}", help=f"Delete entry for '{entry.phrase}'"):
                            dict_repo.delete(entry.phrase)
                            st.session_state['formatter'].invalidate_cache()
                            st.rerun()
        
        with tab2:
            # Add new snippet
            with st.expander("Add new text snippet", expanded=False):
                snip_phrase = st.text_input(
                    "Trigger phrase",
                    key="snip_phrase",
                    placeholder="Enter trigger...",
                    help="Short phrase that triggers this snippet"
                )
                snip_replacement = st.text_area(
                    "Snippet content",
                    key="snip_replacement",
                    height=100,
                    placeholder="Enter the full text to insert...",
                    help="The full text that will be inserted"
                )
                
                if st.button("Add snippet", type="primary"):
                    if snip_phrase and snip_replacement:
                        try:
                            dict_repo.add_manual(snip_phrase, snip_replacement, is_snippet=True)
                            st.session_state['formatter'].invalidate_cache()
                            st.toast(f"✅ Snippet added: '{snip_phrase}'", icon="📝")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error adding snippet: {e}")
            
            # List snippets
            entries = dict_repo.get_all_enabled()
            snippets = [e for e in entries if e.isSnippet]
            
            st.subheader(f"Text Snippets ({len(snippets)})")
            
            for snip in snippets:
                with st.expander(f"**{snip.phrase}** → {snip.replacement[:50]}..."):
                    st.code(snip.replacement, language=None)
                    st.caption(f"Used: {snip.frequencyUsed or 0} times")
                    if st.button("Delete snippet", key=f"del_snip_{snip.id}"):
                        dict_repo.delete(snip.phrase)
                        st.session_state['formatter'].invalidate_cache()
                        st.rerun()

# === NOTES PAGE ===
elif page == "Notes":
    with main_content:
        st.markdown('<div id="main-content" tabindex="-1"></div>', unsafe_allow_html=True)
        st.header("Personal Notes", anchor="notes")
        
        # Create new note
        with st.expander("Create new note", expanded=False):
            note_title = st.text_input(
                "Note title",
                key="note_title",
                placeholder="Enter title..."
            )
            note_content = st.text_area(
                "Note content",
                key="note_content",
                height=200,
                placeholder="Write your note here..."
            )
            
            if st.button("Save note", type="primary"):
                if note_title or note_content:
                    notes_repo.create(note_title or "Untitled", note_content)
                    st.toast("✅ Note saved!", icon="📝")
                    
                    # Celebration for notes milestones
                    total_notes = len(notes_repo.get_all())
                    if total_notes == 5:
                        st.balloons()
                    elif total_notes == 20:
                        st.snow()
                    st.rerun()
                else:
                    st.warning("Please add a title or content")
        
        # List notes
        notes = notes_repo.get_all()
        
        st.subheader(f"Notes ({len(notes)})")
        
        for note in notes:
            time_str = note.modifiedAt.strftime('%Y-%m-%d %H:%M') if note.modifiedAt else "Date not available"
            
            with st.expander(f"**{note.title or 'Untitled'}** - {time_str}"):
                edited_content = st.text_area(
                    "Edit note content", 
                    note.content, 
                    height=200, 
                    key=f"edit_note_{note.id}"
                )
                edited_title = st.text_input(
                    "Edit note title",
                    note.title,
                    key=f"edit_title_{note.id}"
                )
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Save changes", key=f"save_note_{note.id}"):
                        notes_repo.update(note.id, title=edited_title, content=edited_content)
                        st.success("Note updated!")
                        st.rerun()
                with col2:
                    if st.button("Delete note", key=f"del_note_{note.id}"):
                        note.isDeleted = True
                        session.commit()
                        st.rerun()

# === SETTINGS PAGE ===
elif page == "Settings":
    with main_content:
        st.markdown('<div id="main-content" tabindex="-1"></div>', unsafe_allow_html=True)
        st.header("Settings", anchor="settings")
        
        tab1, tab2, tab3, tab4 = st.tabs(["Dictation", "Hotkeys", "Transcription", "Data"])
        
        # === DICTATION TAB ===
        with tab1:
            st.subheader("Dictation Mode")
            
            current_mode = settings.get_dictation_mode()
            mode = st.radio(
                "Recording mode",
                ["hold", "toggle"],
                format_func=lambda x: "Hold to talk (press and hold to record)" if x == "hold" else "Toggle mode (press to start, press again to stop)",
                index=0 if current_mode == "hold" else 1,
                help="Choose how you want to control recording"
            )
            
            if mode != current_mode:
                settings.set_dictation_mode(mode)
                st.success(f"Mode changed to: {'Hold to talk' if mode == 'hold' else 'Toggle'}")
            
            st.divider()
            
            st.subheader("Overlay Window")
            
            overlay_enabled = settings.get_bool("overlay_enabled", True)
            overlay_value = st.checkbox(
                "Enable overlay window",
                value=overlay_enabled,
                help="The overlay shows recent transcripts and stays on top of other windows"
            )
            settings.set_bool("overlay_enabled", overlay_value)
            
            st.caption("The overlay displays your last 10 transcripts with quick copy buttons.")
            
            st.divider()
            
            st.subheader("Auto-Inject")
            
            auto_inject = settings.get_bool("auto_inject", True)
            auto_inject_value = st.checkbox(
                "Automatically inject text after transcription",
                value=auto_inject,
                help="Automatically paste transcribed text into the active application"
            )
            settings.set_bool("auto_inject", auto_inject_value)
            
            copy_clip = settings.get_bool("copy_to_clipboard", True)
            copy_clip_value = st.checkbox(
                "Also copy to clipboard",
                value=copy_clip,
                help="Copy transcribed text to clipboard in addition to auto-inject"
            )
            settings.set_bool("copy_to_clipboard", copy_clip_value)
        
        # === HOTKEYS TAB ===
        with tab2:
            st.subheader("Dictation Hotkey")
            
            st.markdown("""
            Configure the keyboard shortcut used to start and stop dictation.
            
            **Current hotkey:**
            """)
            
            current_hotkey = settings.get("hotkey_dictate_label", "Ctrl+Option")
            st.markdown(f'<div class="hotkey-display" role="status" aria-live="polite">{current_hotkey}</div>', unsafe_allow_html=True)
            
            st.divider()
            
            st.subheader("Change Dictation Hotkey")
            
            hotkey_presets = {
                "Ctrl+Option (Hold)": ("<ctrl>+<alt>", "Ctrl+Option"),
                "Cmd+Space": ("<cmd>+<space>", "Cmd+Space"),
                "Ctrl+Space": ("<ctrl>+<space>", "Ctrl+Space"),
                "Fn+Space": ("<fn>+<space>", "Fn+Space"),
                "Cmd+Shift+Space": ("<cmd>+<shift>+<space>", "Cmd+Shift+Space"),
                "Option+Space": ("<alt>+<space>", "Option+Space"),
            }
            
            new_hotkey = st.selectbox(
                "Select hotkey preset",
                list(hotkey_presets.keys()),
                key="hotkey_preset",
                help="Choose a keyboard shortcut for dictation"
            )
            
            if st.button("Apply hotkey", type="primary"):
                hotkey_code, hotkey_label = hotkey_presets[new_hotkey]
                settings.set_dictation_hotkey(hotkey_code, hotkey_label)
                st.success(f"Hotkey changed to: {hotkey_label}")
                st.rerun()
            
            st.divider()
            
            st.subheader("Custom Hotkey")
            
            st.markdown("""
            To set a custom hotkey, manually edit the settings database:
            
            ```
            sqlite3 ~/.mywhisper/mywhisper.db
            UPDATE Settings SET value='<your_hotkey>' WHERE key='hotkey_dictate';
            ```
            
            **Hotkey format:**
            - Modifiers: `<cmd>`, `<ctrl>`, `<alt>`, `<shift>`
            - Combine with `+`: `<cmd>+<shift>+a`
            - Keys: letters, numbers, `<space>`, `<enter>`
            """)
            
            st.divider()
            
            st.subheader("Favorite Transcript Hotkeys")
            
            st.markdown("""
            Assign quick-paste hotkeys to favorite transcripts:
            
            1. Go to **History** page
            2. Mark a transcript as favorite
            3. Click **Assign Hotkey** in the Actions tab
            4. Choose from Cmd+1 through Cmd+5 (or with Shift)
            
            When the dictation service is running, pressing the hotkey
            will instantly paste that transcript's text.
            """)
            
            # Show current favorite hotkeys
            favorites_with_hotkeys = session.query(History).filter(
                History.isFavorite == True,
                History.hotkey != None
            ).all()
            
            if favorites_with_hotkeys:
                st.subheader("Configured Quick-Paste Hotkeys")
                
                for fav in favorites_with_hotkeys:
                    col1, col2, col3 = st.columns([1, 3, 1])
                    with col1:
                        st.code(fav.hotkeyLabel)
                    with col2:
                        st.write((fav.formattedText or fav.asrText)[:60] + "...")
                    with col3:
                        if st.button("Clear", key=f"clear_fav_hotkey_{fav.id}"):
                            fav.hotkey = None
                            fav.hotkeyLabel = None
                            session.commit()
                            st.rerun()
        
        # === TRANSCRIPTION TAB ===
        with tab3:
            st.subheader("Whisper Model")
            
            model_choice = st.selectbox(
                "Model size",
                ["tiny", "base", "small", "medium", "large"],
                index=["tiny", "base", "small", "medium", "large"].index(
                    settings.get("default_model", "base")
                ),
                help="Larger models are more accurate but slower"
            )
            
            if st.button("Apply model selection"):
                settings.set("default_model", model_choice)
                st.session_state['transcriber'] = Transcriber(model_name=model_choice)
                st.success(f"Model changed to {model_choice}")
            
            st.caption("""
            **Model sizes:**
            - **tiny**: Fastest, least accurate (approximately 1GB RAM)
            - **base**: Good balance, recommended (approximately 1GB RAM)
            - **small**: Better accuracy (approximately 2GB RAM)
            - **medium**: High accuracy (approximately 5GB RAM)
            - **large**: Best accuracy (approximately 10GB RAM)
            """)
            
            st.divider()
            
            st.subheader("Formatting Options")
            
            auto_punct = settings.get_bool("auto_punctuation", True)
            auto_punct_value = st.checkbox(
                "Enable automatic punctuation",
                value=auto_punct,
                help="Automatically add punctuation to transcribed text"
            )
            settings.set_bool("auto_punctuation", auto_punct_value)
            
            smart_quotes = settings.get_bool("smart_quotes", True)
            smart_quotes_value = st.checkbox(
                "Use smart quotes",
                value=smart_quotes,
                help="Convert straight quotes to curly quotes"
            )
            settings.set_bool("smart_quotes", smart_quotes_value)
        
        # === DATA TAB ===
        with tab4:
            st.subheader("Database Statistics")
            
            col1, col2 = st.columns(2)
            
            with col1:
                history_count = len(history_repo.get_recent(limit=10000))
                dict_count = len(dict_repo.get_all_enabled())
                notes_count = len(notes_repo.get_all())
                fav_count = len(session.query(History).filter(History.isFavorite == True).all())
                
                st.metric("History Records", history_count)
                st.metric("Dictionary Entries", dict_count)
                st.metric("Notes", notes_count)
                st.metric("Favorites", fav_count)
            
            with col2:
                st.metric("Database Location", "~/.mywhisper/")
                st.metric("Backups", "~/.mywhisper/backups/")
                
                # DB file size
                import os
                db_path = os.path.expanduser("~/.mywhisper/mywhisper.db")
                if os.path.exists(db_path):
                    size_mb = os.path.getsize(db_path) / (1024 * 1024)
                    st.metric("Database Size", f"{size_mb:.2f} MB")
            
            st.divider()
            
            st.subheader("Maintenance Actions")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("Cleanup old history (older than 14 days)"):
                    from src.db.models import cleanup_old_history
                    deleted = cleanup_old_history(session)
                    st.success(f"Deleted {deleted} old records")
                    st.rerun()
                
                if st.button("Backup database now"):
                    scheduler.run_now("db_backup")
                    st.success("Backup created!")
            
            with col2:
                if st.button("Invalidate dictionary cache"):
                    st.session_state['formatter'].invalidate_cache()
                    st.success("Cache invalidated!")
                
                if st.button("Reload settings"):
                    st.session_state['settings'] = SettingsManager()
                    st.success("Settings reloaded!")
                    st.rerun()
            
            st.divider()
            
            st.subheader("Scheduled Tasks")
            st.info("""
            **Backup:** Daily at 12:00 PM to `~/.mywhisper/backups/`
            
            **Cleanup:** Daily at 3:00 AM (removes history older than 14 days, excluding favorites)
            """)

# Footer with refresh button
st.sidebar.divider()
if st.sidebar.button("Refresh page", width='stretch', help="Refresh the page to see latest data"):
    st.rerun()

# Brand footer
st.sidebar.markdown("""
<div class="brand-footer">
    <p style="margin-bottom: 0.5rem;">
        Made by <strong>Legacy AI</strong> / <strong>Floyd's Labs</strong>
    </p>
    <p style="margin-bottom: 0.5rem;">
        <a href="https://www.FloydsLabs.com" target="_blank">www.FloydsLabs.com</a>
    </p>
    <p style="font-size: 0.75rem; opacity: 0.7;">
        © 2026 All Rights Reserved
    </p>
    <p style="font-size: 0.7rem; opacity: 0.5; margin-top: 0.5rem;">
        WCAG 2.1 AA Compliant
    </p>
</div>
""", unsafe_allow_html=True)
