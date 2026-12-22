import streamlit as st

from dashboard_state import header, set_data, style, nav
from utils import DataFormatError, load_enrollments, load_sample
from utils.data_loader import from_dataframe

style()
header("Langkah 1", "Input data", "Format CSV: student,course,course_name (course_name opsional).")

with st.container(border=True):
    left, right = st.columns([1, 2], gap="large")
    with left:
        st.markdown("### Data contoh")
        st.write("5 mahasiswa dan 7 mata kuliah dari materi.")
        if st.button("Pakai data contoh"):
            set_data(load_sample())
    with right:
        st.markdown("### Unggah CSV")
        upload = st.file_uploader("File CSV", type="csv", label_visibility="collapsed")
        if upload is not None and st.button("Muat file"):
            try:
                set_data(load_enrollments(upload))
            except DataFormatError as exc:
                st.error(str(exc))

data = st.session_state.get("data")
if data is None:
    nav(nxt="pages/2_Graph_Visualization.py", nxt_disabled=True)
    st.stop()

for message in data.report.errors:
    st.error(message)
for message in data.report.warnings:
    st.warning(message)
seen = {}
for code in data.courses:
    seen.setdefault(code.lower(), []).append(code)
for codes in seen.values():
    if len(codes) > 1:
        st.warning(f"Periksa penulisan kode: {', '.join(codes)}")

c = st.columns(3)
c[0].metric("Mahasiswa", len(data.enrollments))
c[1].metric("Mata kuliah", len(data.courses))
c[2].metric("Status", "Valid" if data.report.is_valid else "Perlu diperbaiki")

with st.container(border=True):
    st.markdown("### Tabel data")
    st.caption("Kamu bisa mengubah, menambah, atau menghapus baris.")
    edited = st.data_editor(
        data.raw, num_rows="dynamic", key=f"editor_{st.session_state['editor_version']}"
    )
    if st.button("Simpan perubahan"):
        set_data(from_dataframe(edited.fillna("").reset_index(drop=True)))
        st.rerun()

nav(nxt="pages/2_Graph_Visualization.py", nxt_disabled=not data.report.is_valid)