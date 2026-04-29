import streamlit as st
import time
import pandas as pd
from datetime import datetime
import base64

from absensi import load_data, create_attendance, save_to_excel
from database import init_db, save_initial, update_status, is_data_exist, load_to_table

st.set_page_config(page_title="SI-BAS", layout="wide")

init_db()

# =========================
# LOGO
# =========================
def get_base64_image(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

logo_base64 = get_base64_image("logo.png")

# =========================
# STYLE
# =========================
st.markdown("""
<style>
.title-sibas {
    font-size: 42px;
    font-weight: 800;
    color: white;
    font-style: italic;
}
.subtitle {
    font-size: 14px;
    color: #FFD700;
}
</style>
""", unsafe_allow_html=True)

# =========================
# LOGIN
# =========================
if "login" not in st.session_state:
    st.session_state.login = False

def check_login(u, p):
    return {"admin":"12345","keuangan":"absen123"}.get(u) == p

if not st.session_state.login:
    st.markdown(f"""
    <div style="text-align:center;">
        <img src="data:image/png;base64,{logo_base64}" width="120">
        <div class="title-sibas">SI-BAS</div>
        <div class="subtitle">Sistem Informasi Berbasis Absensi</div>
    </div>
    """, unsafe_allow_html=True)

    u = st.text_input("Username")
    p = st.text_input("Password", type="password")

    if st.button("Login"):
        if check_login(u,p):
            st.session_state.login = True
            st.session_state.user = u
            st.rerun()
        else:
            st.error("Login gagal")

    st.stop()

# =========================
# HEADER
# =========================
col1, col2 = st.columns([8,1])

with col1:
    st.markdown(f"""
    <div style="display:flex; align-items:center;">
        <img src="data:image/png;base64,{logo_base64}" width="50">
        <div style="margin-left:10px;">
            <div class="title-sibas">SI-BAS</div>
            <div class="subtitle">Sistem Informasi Berbasis Absensi</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    if st.button("🚪"):
        st.session_state.login = False
        st.rerun()

st.markdown("---")

# =========================
# STATE
# =========================
for k,v in {
    "history":[],
    "redo":[],
    "log":[],
    "initial":None,
    "tabel":None,
    "aksi":None
}.items():
    if k not in st.session_state:
        st.session_state[k]=v

file = st.file_uploader("Upload Excel", type=["xlsx"])
bulan = st.number_input("Bulan",1,12,11)
tahun = st.number_input("Tahun",2020,2100,2025)
mode = st.radio("Mode",["Bulanan","Mingguan"])

# =========================
# LOAD DATA
# =========================
if file:
    df = load_data(file)

    db_table = load_to_table(bulan, tahun)

    if db_table is not None:
        st.session_state.tabel = db_table

    elif st.session_state.tabel is None:
        st.session_state.initial = create_attendance(df,bulan,tahun)
        st.session_state.tabel = st.session_state.initial.copy()

        if not is_data_exist(bulan, tahun):
            save_initial(st.session_state.tabel, bulan, tahun)

    tabel_full = st.session_state.tabel

    st.dataframe(tabel_full, height=400)

    # =========================
    # UPDATE
    # =========================
    st.subheader("Update")

    if st.session_state.aksi is None:
        st.session_state.aksi = pd.DataFrame({
            "Nama":[""],
            "Tanggal Mulai":[1],
            "Tanggal Selesai":[1],
            "Status":["H"]
        })

    nama_ops = tabel_full["Nama"].unique().tolist()
    tgl_ops = [int(c) for c in tabel_full.columns if c.isdigit()]

    with st.form("form_update"):
        aksi = st.data_editor(
            st.session_state.aksi,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "Nama": st.column_config.SelectboxColumn(options=nama_ops),
                "Tanggal Mulai": st.column_config.SelectboxColumn(options=tgl_ops),
                "Tanggal Selesai": st.column_config.SelectboxColumn(options=tgl_ops),
                "Status": st.column_config.SelectboxColumn(options=["H","C","S","DL","R"]),
            }
        )
        submit = st.form_submit_button("Eksekusi")

    st.session_state.aksi = aksi

    if submit:
        for _,row in aksi.iterrows():
            if row["Nama"]:
                idx = tabel_full[tabel_full["Nama"]==row["Nama"]].index[0]

                for t in range(int(row["Tanggal Mulai"]), int(row["Tanggal Selesai"])+1):
                    t=str(t)

                    st.session_state.tabel.loc[idx,t]=row["Status"]

                    tanggal_db = f"{tahun}-{bulan:02d}-{int(t):02d}"
                    update_status(row["Nama"], tanggal_db, row["Status"])

        st.success("Update tersimpan ke database")

    # =========================
    # DOWNLOAD
    # =========================
    if st.button("Download Excel"):
        fname = f"absensi_{int(time.time())}.xlsx"
        save_to_excel(st.session_state.tabel, bulan, tahun, fname)

        with open(fname,"rb") as f:
            st.download_button("Download File", f, file_name=fname)