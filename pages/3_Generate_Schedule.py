import streamlit as st

from algorithms import STRATEGIES, build_schedule, greedy_coloring, is_valid_coloring
from dashboard_state import header, require_data, style, nav, show_fig
from visualization import plot_schedule_table, schedule_to_dataframe

style()
header("Langkah 3", "Buat jadwal", "Pilih strategi urutan dan label slot, lalu warnai graf.")
data, graph = require_data()
if not data.report.is_valid:
    st.error("Data belum valid. Perbaiki di halaman Input data.")
    nav("pages/2_Graph_Visualization.py")
    st.stop()

with st.container(border=True):
    a, b = st.columns(2, gap="large")
    strategy = a.selectbox("Strategi urutan", STRATEGIES)
    text = b.text_input("Label slot (pisahkan dengan koma)", "Senin,Selasa,Rabu,Kamis,Jumat,Sabtu")
    labels = [x.strip() for x in text.split(",") if x.strip()]
    duplicate = len(set(labels)) != len(labels)
    if duplicate:
        st.error("Label slot tidak boleh sama.")
    if st.button("Buat jadwal", type="primary", disabled=duplicate):
        st.session_state["result"] = greedy_coloring(graph, strategy=strategy)
        st.session_state["labels"] = labels

result = st.session_state.get("result")
if result is None or result.num_colors == 0:
    st.info("Belum ada jadwal.")
    nav("pages/2_Graph_Visualization.py", "pages/4_Results_Analysis.py", True)
    st.stop()

schedule = build_schedule(result, st.session_state["labels"])
if is_valid_coloring(graph, result.coloring):
    st.success(f"Valid: {result.num_colors} slot, tanpa bentrok (strategi {result.strategy}).")
else:
    st.error("Jadwal masih bentrok.")

tab1, tab2 = st.tabs(["Jadwal", "Langkah demi langkah"])
with tab1:
    show_fig(plot_schedule_table(schedule, data.catalog))
    st.download_button("Unduh jadwal (CSV)",
                       schedule_to_dataframe(schedule, data.catalog).to_csv(index=False),
                       "jadwal.csv", "text/csv")
with tab2:
    st.dataframe(
        [
            {
                "Langkah": i, "Mata kuliah": s.vertex, "Derajat": s.degree,
                "Warna tetangga": ", ".join(f"{k}={v}" for k, v in s.neighbor_colors.items()) or "-",
                "Slot terpakai": ", ".join(map(str, s.used_slots)) or "-",
                "Slot dipilih": s.chosen_slot,
            }
            for i, s in enumerate(result.steps, 1)
        ],
        hide_index=True,
    )

nav("pages/2_Graph_Visualization.py", "pages/4_Results_Analysis.py")