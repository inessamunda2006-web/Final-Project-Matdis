import streamlit as st

from algorithms import build_schedule
from dashboard_state import header, require_data, style, nav, show_fig
from utils import compare_strategies, schedule_metrics, student_load, validate_schedule
from visualization import plot_slot_distribution, student_schedule_dataframe

style()
header("Langkah 4", "Analisis hasil", "Periksa kualitas jadwal dan apakah jumlah slot sudah minimum.")
data, graph = require_data()
result = st.session_state.get("result")
if result is None or result.num_colors == 0:
    st.info("Buat jadwal terlebih dahulu.")
    nav("pages/3_Generate_Schedule.py")
    st.stop()

labels = st.session_state["labels"]
m = schedule_metrics(graph, result, data.enrollments, labels)
cols = st.columns(4)
cols[0].metric("Jumlah slot", m["num_slots"])
cols[1].metric("Bentrok mahasiswa", m["num_student_clashes"])
cols[2].metric("Kepadatan graf", m["density"])
cols[3].metric("Keseimbangan slot", m["balance_ratio"])

with st.container(border=True):
    st.markdown("### Optimalitas")
    show = {True: st.success, False: st.warning}.get(m["is_optimal"], st.info)
    show(m["optimality_message"])
    bound = m["lower_bound"] if m["lower_bound"] is not None else "tidak dihitung"
    st.write(f"Batas bawah: **{bound}**. Batas atas: **{m['upper_bound']}**.")
    for message in validate_schedule(graph, result.coloring, data.enrollments, labels).errors:
        st.error(message)

tab1, tab2, tab3 = st.tabs(["Perbandingan strategi", "Beban mahasiswa", "Jadwal per mahasiswa"])
with tab1:
    st.dataframe(compare_strategies(graph, data.enrollments), hide_index=True)
    show_fig(plot_slot_distribution(build_schedule(result, labels)))
with tab2:
    st.dataframe(student_load(data.enrollments, result.coloring), hide_index=True)
with tab3:
    st.dataframe(
        student_schedule_dataframe(data.enrollments, result.coloring, labels, data.catalog),
        hide_index=True,
    )

nav("pages/3_Generate_Schedule.py")