import streamlit as st
import sqlite3
import pandas as pd
import time
import plotly.express as px
import plotly.graph_objects as go
import re
from datetime import datetime, timedelta

# --- 1. KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="Smart Cafe Executive",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. ADVANCED STYLING (GLASSMORPHISM) ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
        
        /* Global Reset */
        .stApp {
            background-color: #050505;
            background-image: radial-gradient(circle at 50% 0%, #1c1c2e 0%, #050505 60%);
            color: #ffffff;
            font-family: 'Inter', sans-serif;
        }

        /* Metric Card Modern */
        .glass-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            backdrop-filter: blur(10px);
            border-radius: 16px;
            padding: 20px;
            margin-bottom: 20px;
            transition: transform 0.2s;
        }
        .glass-card:hover {
            border-color: rgba(79, 172, 254, 0.4);
            transform: translateY(-2px);
            background: rgba(255, 255, 255, 0.05);
        }

        .metric-title {
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            color: #8F9BB3;
            margin-bottom: 8px;
            font-weight: 600;
        }
        .metric-value {
            font-size: 36px;
            font-weight: 800;
            background: -webkit-linear-gradient(0deg, #fff, #a0a0a0);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .metric-delta {
            font-size: 13px;
            padding: 4px 8px;
            border-radius: 20px;
            font-weight: 600;
            display: inline-block;
            margin-top: 5px;
        }
        .delta-pos { background: rgba(0, 227, 150, 0.15); color: #00E396; }
        .delta-neg { background: rgba(255, 69, 96, 0.15); color: #FF4560; }
        .delta-neu { background: rgba(0, 143, 251, 0.15); color: #008FFB; }
        
        .small-label {
            font-size: 10px;
            opacity: 0.7;
            margin-right: 4px;
        }

        [data-testid="stSidebar"] {
            background-color: #0E1117;
            border-right: 1px solid rgba(255,255,255,0.1);
        }
    </style>
""", unsafe_allow_html=True)

# --- 3. DATA ENGINE ---
def get_data():
    try:
        conn = sqlite3.connect('cafe_data.db')
        df_emp = pd.read_sql_query("SELECT * FROM employees ORDER BY cups DESC", conn)
        df_log = pd.read_sql_query("SELECT * FROM logs", conn)
        conn.close()

        if not df_log.empty:
            df_log['timestamp'] = pd.to_datetime(df_log['timestamp'], errors='coerce')
            df_log['hour'] = df_log['timestamp'].dt.hour
            
            def extract_duration(text):
                match = re.search(r'Durasi: (\d+)s', str(text))
                return int(match.group(1)) if match else None
            
            df_log['duration'] = df_log['detail'].apply(extract_duration)
        
        return df_emp, df_log
    except Exception as e:
        return pd.DataFrame(), pd.DataFrame()

# --- 4. SIDEBAR CONTROLS ---
with st.sidebar:
    st.markdown("### 🎛️ Control Panel")
    refresh_rate = st.slider("Kecepatan Refresh (detik)", 1, 10, 2)
    st.divider()
    st.markdown("### ⚠️ Admin Zone")
    if st.button("🗑️ Reset Data Sistem", type="primary", use_container_width=True):
        try:
            conn = sqlite3.connect('cafe_data.db')
            conn.execute("DELETE FROM logs")
            conn.execute("UPDATE employees SET cups=0, status='Ready'")
            conn.commit()
            conn.close()
            st.toast("Database berhasil dikosongkan!", icon="✅")
            time.sleep(1)
            st.rerun()
        except Exception as e:
            st.error(f"Gagal Reset: {e}")
    st.markdown("---")
    st.caption("Smart Cafe Dashboard v2.6")

# --- 5. KOMPONEN UI ---
def metric_ui(title, value, delta=None, suffix="", color="neu", delta_prefix=""):
    delta_html = ""
    if delta:
        c_class = "delta-pos" if color == "pos" else "delta-neg" if color == "neg" else "delta-neu"
        icon = "👤" if "Orang" in str(delta) or "Stabil" in str(delta) else "⏱️" if "s" in str(delta) else "●"
        prefix_html = f'<span class="small-label">{delta_prefix}</span>' if delta_prefix else ""
        delta_html = f'<div class="metric-delta {c_class}">{prefix_html}{icon} {delta}</div>'
    
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-title">{title}</div>
        <div class="metric-value">{value}{suffix}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)

# --- 6. LOGIKA UTAMA ---
df_emp, df_log = get_data()
today_str = datetime.now().strftime('%Y-%m-%d')
df_today = df_log[df_log['timestamp'].dt.strftime('%Y-%m-%d') == today_str] if not df_log.empty else pd.DataFrame()

# --- HEADER ---
col_head1, col_head2 = st.columns([3, 1])
with col_head1:
    st.title("Smart Cafe Executive")
    st.caption(f"📅 {datetime.now().strftime('%A, %d %B %Y')} | 📍 Dashboard Monitoring Real-time")

with col_head2:
    system_status = "OFFLINE 🔴"
    last_active = "-"
    if not df_log.empty:
        last_log_time = df_log['timestamp'].max()
        if (pd.Timestamp.now() - last_log_time).total_seconds() < 120:
            system_status = "ONLINE 🟢"
        last_active = last_log_time.strftime('%H:%M:%S')
    
    st.markdown(f"""
    <div style="text-align: right; padding: 10px; background: rgba(255,255,255,0.05); border-radius: 8px;">
        <div style="font-size: 10px; color: #aaa;">SYSTEM STATUS</div>
        <div style="font-weight: bold; font-size: 16px;">{system_status}</div>
        <div style="font-size: 10px; color: #666;">Last heartbeat: {last_active}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# --- KPI METRICS ---
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

total_cups = df_emp['cups'].sum() if not df_emp.empty else 0
last_producer_name = "-"
last_prod_duration_text = "-"
avg_speed = 0
violations = 0
total_visitor_count = 0
recent_visitor_count = 0

if not df_log.empty:
    last_prod_log = df_log[df_log['event'] == 'PRODUCTION'].sort_values('timestamp', ascending=False).head(1)
    if not last_prod_log.empty:
        detail_txt = last_prod_log.iloc[0]['detail']
        match_name = re.search(r'oleh\s+(\w+)', detail_txt)
        if match_name: last_producer_name = match_name.group(1)
        dur = last_prod_log.iloc[0]['duration']
        if pd.notna(dur): last_prod_duration_text = f"{int(dur)}s"

if not df_today.empty:
    # Service Speed
    prod_logs_today = df_today[df_today['event'] == 'PRODUCTION']
    if not prod_logs_today.empty and prod_logs_today['duration'].notna().any():
        avg_speed = int(prod_logs_today['duration'].mean())
    
    # Violations
    violations = len(df_today[df_today['detail'].str.contains("main HP", case=False, na=False)])
    
    # Visitors Logic
    visitor_logs = df_today[df_today['event'] == 'VISITOR']
    total_visitor_count = len(visitor_logs)
    
    # --- [LOGIKA BARU - PERSISTENT BATCH] ---
    if not visitor_logs.empty:
        # 1. Ambil waktu kedatangan visitor TERAKHIR hari ini
        last_visitor_time = visitor_logs['timestamp'].max()
        
        # 2. Hitung jumlah visitor yang datang dalam rentang 10 detik dari visitor TERAKHIR itu.
        #    Karena kita menghitung mundur dari visitor terakhir, angkanya akan "stay" (tidak hilang oleh waktu sistem).
        #    Jika ada visitor baru yang datang > 10 detik dari sebelumnya, visitor lama otomatis "out of window" (Reset).
        recent_mask = (visitor_logs['timestamp'] >= (last_visitor_time - pd.Timedelta(seconds=10)))
        recent_visitor_count = visitor_logs[recent_mask].shape[0]
    else:
        recent_visitor_count = 0

# --- RENDER KPI ---
with kpi1: 
    metric_ui("Total Produksi", total_cups, last_producer_name, " Cup", "pos", delta_prefix="Last:")
    
with kpi2: 
    # Tampilkan "+X Orang" jika ada data hari ini, kalau 0 tulis "Stabil"
    delta_vis = f"+{recent_visitor_count} Orang" if recent_visitor_count > 0 else "Stabil"
    color_vis = "pos" if recent_visitor_count > 0 else "neu"
    metric_ui("Traffic Visitor", total_visitor_count, delta_vis, "", color_vis, delta_prefix="")
    
with kpi3: 
    col_s = "pos" if avg_speed > 0 and avg_speed < 180 else "neg"
    metric_ui("Avg. Service Time", avg_speed, last_prod_duration_text, " dtk", col_s, delta_prefix="Last:")
    
with kpi4: 
    col_v = "pos" if violations == 0 else "neg"
    metric_ui("Pelanggaran SOP", violations, "Main HP", " Kasus", col_v)

# --- CHARTS ---
c1, c2 = st.columns([2, 1])

with c1:
    st.subheader("📊 Aktivitas & Jam Sibuk")
    if not df_today.empty:
        hourly_grp = df_today.groupby(['hour', 'event']).size().reset_index(name='count')
        hourly_grp = hourly_grp[hourly_grp['event'].isin(['VISITOR', 'PRODUCTION'])]
        
        fig = go.Figure()
        prod_data = hourly_grp[hourly_grp['event'] == 'PRODUCTION']
        fig.add_trace(go.Bar(x=prod_data['hour'], y=prod_data['count'], name='Produksi', marker_color='#4facfe'))
        vis_data = hourly_grp[hourly_grp['event'] == 'VISITOR']
        fig.add_trace(go.Scatter(x=vis_data['hour'], y=vis_data['count'], name='Visitor', line=dict(color='#00E396', width=3)))

        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
            legend=dict(orientation="h", y=1.1), margin=dict(t=20, l=0, r=0, b=0), height=350
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Menunggu data aktivitas...")

with c2:
    st.subheader("🏆 Leaderboard")
    if not df_emp.empty:
        fig_pie = px.pie(df_emp, values='cups', names='name', hole=0.6, color_discrete_sequence=px.colors.sequential.Tealgrn)
        fig_pie.update_layout(
            plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', showlegend=False,
            margin=dict(t=0, b=0, l=0, r=0), height=200,
            annotations=[dict(text=str(total_cups), x=0.5, y=0.5, font_size=24, showarrow=False, font_color="white")]
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        st.dataframe(
            df_emp[['name', 'cups', 'status']],
            column_config={"name": "Barista", "cups": st.column_config.ProgressColumn("Kinerja", max_value=max(df_emp['cups'].max(), 10))},
            hide_index=True, use_container_width=True, height=150
        )

# --- LOGS ---
st.subheader("📝 Live Audit Log")
if not df_log.empty:
    st.dataframe(
        df_log.sort_values(by='timestamp', ascending=False).head(50)[['timestamp', 'event', 'detail']],
        column_config={"timestamp": st.column_config.DatetimeColumn("Waktu", format="HH:mm:ss")},
        hide_index=True, use_container_width=True, height=300
    )

time.sleep(refresh_rate)
st.rerun()