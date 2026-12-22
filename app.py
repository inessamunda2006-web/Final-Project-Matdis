import streamlit as st

from dashboard_state import style

st.set_page_config(page_title="Penjadwalan Mata Kuliah", page_icon="🌸", layout="wide")
style()

st.markdown(
    '<div class="hero"><span class="badge">Matematika Diskrit</span>'
    '<div class="ptitle">Jadwal kuliah tanpa bentrok</div>'
    "<p>Mata kuliah menjadi simpul, konflik mahasiswa menjadi sisi, "
    "dan hari kuliah menjadi warna.</p></div>",
    unsafe_allow_html=True,
)

steps = [
    ("1. Masukkan data", "Unggah CSV atau pakai data contoh.", "1_Input_Data"),
    ("2. Lihat graf", "Cek mata kuliah yang saling konflik.", "2_Graph_Visualization"),
    ("3. Buat jadwal", "Warnai graf menjadi slot hari.", "3_Generate_Schedule"),
    ("4. Analisis", "Periksa optimalitas dan beban.", "4_Results_Analysis"),
]
for row in (steps[:2], steps[2:]):
    for col, (title, text, page) in zip(st.columns(2, gap="medium"), row):
        with col:
            n = int(title[0])
            st.markdown(
                f'<div class="card c{n % 2}"><h3>{title}</h3><p>{text}</p></div>',
                unsafe_allow_html=True,
            )
            st.page_link(f"pages/{page}.py", label="Buka halaman")

st.markdown("### Contoh hasil pada data materi")
chips = [
    ("Senin", "KAL, SD", "#B46A72", "#fff"),
    ("Selasa", "FIS, KIM", "#A8B58A", "#2F3820"),
    ("Rabu", "LOG, ING", "#F7C8D3", "#4A252B"),
    ("Kamis", "DP", "#D9B98C", "#4A252B"),
]
st.markdown(
    '<div class="chips">'
    + "".join(
        f'<div class="chip" style="background:{bg};color:{fg}"><b style="color:{fg}">{d}</b>'
        f'<span style="color:{fg}">{c}</span></div>'
        for d, c, bg, fg in chips
    )
    + "</div>",
    unsafe_allow_html=True,
)
