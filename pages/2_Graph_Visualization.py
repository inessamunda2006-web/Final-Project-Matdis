import streamlit as st

from algorithms import conflict_reasons
from dashboard_state import header, require_data, style, nav, show_fig
from utils import degree_table
from visualization import plot_conflict_graph, plot_degree_distribution

style()
header("Langkah 2", "Graf konflik", "Simpul adalah mata kuliah, garis menandakan ada mahasiswa yang mengambil keduanya.")
data, graph = require_data()
result = st.session_state.get("result")
coloring = result.coloring if result else None

left, right = st.columns([2, 1], gap="large")
with left, st.container(border=True):
    show_fig(plot_conflict_graph(graph, coloring, st.session_state.get("labels"),
                                  layout=st.session_state.get("layout", "spring")))
with right:
    st.metric("Mata kuliah (simpul)", graph.num_vertices)
    st.metric("Konflik (sisi)", graph.num_edges)
    st.selectbox("Tata letak", ["spring", "circular", "shell"], key="layout")
    if not result:
        st.caption("Graf belum berwarna. Buat jadwal di langkah 3.")

tab1, tab2, tab3 = st.tabs(["Derajat", "Diagram derajat", "Penyebab konflik"])
with tab1:
    st.dataframe(degree_table(graph, data.catalog), hide_index=True)
with tab2:
    show_fig(plot_degree_distribution(graph, coloring))
with tab3:
    st.dataframe(
        [
            {"Konflik": " dan ".join(sorted(p)), "Mahasiswa": ", ".join(n)}
            for p, n in conflict_reasons(data.enrollments).items()
        ],
        hide_index=True,
    )

nav("pages/1_Input_Data.py", "pages/3_Generate_Schedule.py")