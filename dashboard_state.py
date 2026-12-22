"""State dan helper bersama untuk semua halaman dashboard."""
import matplotlib
import streamlit as st

from algorithms import build_conflict_graph
from visualization import graph_visualization

# Samakan warna grafik dengan tema, tanpa mengubah file Anggota 2
graph_visualization.SLOT_COLORS = (
    "#B46A72", "#A8B58A", "#F7C8D3", "#D9B98C",
    "#7E3F49", "#6F7F52", "#E394A8", "#A07855",
)
matplotlib.rcParams.update({"figure.facecolor": "#FFF7E6", "axes.facecolor": "#FFF7E6"})


def set_data(data):
    """Simpan data baru dan buang jadwal lama agar tidak basi."""
    st.session_state["data"] = data
    st.session_state.pop("result", None)
    st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1


def require_data():
    """Kembalikan (data, graph); hentikan halaman jika belum ada data."""
    data = st.session_state.get("data")
    if data is None:
        st.info("Belum ada data. Muat data terlebih dahulu.")
        st.page_link("pages/1_Input_Data.py", label="Buka Input Data")
        st.stop()
    try:
        graph = build_conflict_graph(data.enrollments, courses=data.courses)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    return data, graph


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');
#MainMenu, footer {visibility:hidden;}
header[data-testid="stHeader"] {background:transparent;}
.stApp {background:#FFF7E6;}
.stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp li, .stApp button p,
.stApp [data-testid="stMarkdownContainer"], .badge, .ptitle, .pcap, .card, .chip {font-family:'DM Sans',sans-serif;}
.block-container {max-width:1080px; padding-top:2rem;}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp li,.stApp span {color:#4A252B;}
.stApp h3 {font-size:1.15rem; margin-top:.2rem;}
[data-testid="stSidebar"] {background:#A8B58A;}
[data-testid="stSidebar"] * {color:#2F3820;}
.badge {display:inline-block; background:#F7C8D3; color:#7E3F49; font-weight:700; font-size:.75rem;
  letter-spacing:.08em; text-transform:uppercase; padding:.25rem .8rem; border-radius:999px;}
.ptitle {font-size:2rem; font-weight:700; margin:.5rem 0 .1rem; color:#4A252B;}
.pcap {color:#7A5A5F; margin-bottom:1.2rem;}
[data-testid^="stBaseButton"], [data-testid="stPageLink-NavLink"] {border-radius:999px;}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"] {background:#B46A72; border:0; padding:.45rem 1.3rem;}
[data-testid="stBaseButton-primary"] *, [data-testid="stBaseButton-secondary"] *, [data-testid="stDownloadButton"] button * {color:#fff;}
[data-testid="stDownloadButton"] button {background:#B46A72; border:0;}
[data-testid="stPageLink-NavLink"] {background:#B46A72; justify-content:center; padding:.4rem 1rem;}
[data-testid="stPageLink-NavLink"] * {color:#fff; font-weight:500;}
[data-testid="stMetric"] {background:#fff; border:1px solid #F0D9DD; border-radius:16px; padding:.9rem 1.1rem;}
[data-testid="stMetricValue"] {color:#B46A72;}
[data-testid="stVerticalBlockBorderWrapper"] {background:#FFFDF7; border:1px solid #F0D9DD; border-radius:20px;}
[data-testid="stFileUploaderDropzone"], [data-baseweb="select"] > div, [data-baseweb="input"] {background:#FCE4E9;}
[data-testid="stPageLink-NavLink"][aria-disabled="true"], [data-testid="stPageLink-NavLink"][disabled] {opacity:.4;}
button[role="tab"] p {font-weight:500;}
.hero {background:#B46A72; border-radius:24px; padding:2.2rem 2.4rem; margin-bottom:1.2rem;}
.stApp .hero .ptitle, .stApp .hero p {color:#FFF7E6;}
.stApp .hero .ptitle {font-size:2.3rem; margin-top:0;}
.card {border-radius:18px; padding:1.1rem 1.2rem; min-height:8.5rem; margin-bottom:.6rem;}
.card.c1 {background:#F7C8D3;} .card.c0 {background:#D5DCC3;}
.chips {display:flex; gap:.7rem; flex-wrap:wrap;}
.chip {flex:1; min-width:150px; border-radius:16px; padding:.8rem 1rem;}
.chip b {display:block; margin-bottom:.2rem;}
</style>
"""


def style():
    """Terapkan tema warna di halaman yang sedang dibuka."""
    st.markdown(CSS, unsafe_allow_html=True)


def header(step, title, caption):
    """Judul halaman yang seragam."""
    st.markdown(
        f'<span class="badge">{step}</span><div class="ptitle">{title}</div>'
        f'<div class="pcap">{caption}</div>',
        unsafe_allow_html=True,
    )


def nav(prev=None, nxt=None, nxt_disabled=False):
    """Tombol mundur dan lanjut antar langkah (path halaman, mis. 'pages/2_...py')."""
    st.write("")
    left, _, right = st.columns([1, 2, 1])
    if prev:
        left.page_link(prev, label="← Langkah sebelumnya")
    if nxt:
        right.page_link(nxt, label="Langkah berikutnya →", disabled=nxt_disabled)


def show_fig(fig):
    """Tampilkan figure matplotlib sebagai gambar tertanam (tanpa file media Streamlit)."""
    import base64
    import io

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    data = base64.b64encode(buf.getvalue()).decode()
    st.markdown(
        f'<img src="data:image/png;base64,{data}" style="width:100%;height:auto;display:block;">',
        unsafe_allow_html=True,
    )