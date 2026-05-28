import streamlit as st
import pandas as pd
import os
import io
from PIL import Image

# ==========================================
# 1. PERSIAPAN AWAL & KONFIGURASI
# ==========================================
FILE_DB = "keuangan_sekolah.xlsx"
FOLDER_ASSETS = "assets"

# Buat folder assets jika belum ada (untuk simpan logo)
if not os.path.exists(FOLDER_ASSETS):
    os.makedirs(FOLDER_ASSETS)

# Fungsi aman membaca data Excel
@st.cache_data(ttl=1)
def load_data(sheet_name):
    try:
        return pd.read_excel(FILE_DB, sheet_name=sheet_name)
    except Exception:
        return pd.DataFrame()

# Fungsi untuk menyimpan data ke Excel tanpa merusak Sheet lain
def save_sheet_to_excel(df_baru, nama_sheet):
    try:
        all_sheets = pd.read_excel(FILE_DB, sheet_name=None)
        all_sheets[nama_sheet] = df_baru
        
        with pd.ExcelWriter(FILE_DB, engine='openpyxl') as writer:
            for sheet, df in all_sheets.items():
                df.to_excel(writer, sheet_name=sheet, index=False)
        return True
    except Exception as e:
        st.error(f"Gagal menyimpan ke database: {e}")
        return False

# Daftar Jabatan Standar & Sumber Anggaran sesuai tradisi sekolah
JABATAN_STANDAR = [
    "Kepala Sekolah", "Wakil Bidang Kurikulum", "Wakil Bidang Kesiswaan",
    "Wakil Bidang Sarpras", "Wakil Bidang Humas", "Wakil Bidang Pengembangan",
    "Kepala Tata Usaha", "Bendahara"
]

SUMBER_DANA_STANDAR = [
    "BOS Reguler", "BOPD / BOS Provinsi", "Komite Sekolah", "Yayasan", "Dana Taktis / Lainnya"
]

# Ambil metadata sekolah untuk Icon/Judul
df_pengaturan_awal = load_data("Pengaturan")
if not df_pengaturan_awal.empty:
    nama_sekolah_app = df_pengaturan_awal["Nama_Sekolah"].iloc[0]
    logo_path = df_pengaturan_awal["Logo_Path"].iloc[0]
else:
    nama_sekolah_app = "Aplikasi Keuangan"
    logo_path = "🏫"

# Konfigurasi Halaman Web (Harus dipanggil pertama kali)
try:
    icon_app = Image.open(logo_path) if os.path.exists(logo_path) else "🏫"
except Exception:
    icon_app = "🏫"

st.set_page_config(page_title=f"Keuangan - {nama_sekolah_app}", page_icon=icon_app, layout="wide")

# Inisialisasi Session State jika belum terbentuk
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "nama_lengkap" not in st.session_state:
    st.session_state.nama_lengkap = ""
if "role" not in st.session_state:
    st.session_state.role = ""
if "jabatan" not in st.session_state:
    st.session_state.jabatan = ""
if "tahun_ajaran" not in st.session_state:
    st.session_state.tahun_ajaran = ""

# ==========================================
# 2. HALAMAN LOGIN
# ==========================================
def login_page():
    df_pengguna = load_data("Pengguna")
    
    if not df_pengaturan_awal.empty:
        tahun_mulai = df_pengaturan_awal["Tahun_Mulai"].iloc[0]
        tahun_selesai = df_pengaturan_awal["Tahun_Selesai"].iloc[0]
        pilihan_tahun = f"{tahun_mulai}/{tahun_selesai}"
    else:
        pilihan_tahun = "2025/2026"

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if os.path.exists(logo_path):
            st.image(logo_path, width=100)
        
        st.markdown(f"<h2 style='text-align: center;'>Sistem Keuangan<br>{nama_sekolah_app}</h2>", unsafe_allow_html=True)
        st.write("---")
        
        with st.form("Form Login"):
            input_user = st.text_input("Username")
            input_pass = st.text_input("Password", type="password")
            input_tahun = st.selectbox("Tahun Ajaran", [pilihan_tahun])
            
            tombol_login = st.form_submit_button("Masuk", use_container_width=True)
            
            if tombol_login:
                user_match = df_pengguna[(df_pengguna["Username"] == input_user) & (df_pengguna["Password"] == input_pass)]
                
                if not user_match.empty:
                    st.session_state.logged_in = True
                    st.session_state.username = user_match["Username"].iloc[0]
                    st.session_state.nama_lengkap = user_match["Nama_Lengkap"].iloc[0]
                    st.session_state.role = user_match["Role"].iloc[0]
                    st.session_state.jabatan = user_match["Jabatan"].iloc[0] if "Jabatan" in user_match.columns else "Staff"
                    st.session_state.tahun_ajaran = input_tahun
                    st.rerun()
                else:
                    st.error("Username atau Password salah!")

# ==========================================
# 3. HALAMAN UTAMA (SETELAH LOGIN)
# ==========================================
def main_page():
    # --- PENGATURAN SIDEBAR ---
    with st.sidebar:
        st.write(f"👋 Halo, **{st.session_state.nama_lengkap}**")
        st.caption(f"Role: {st.session_state.role} | Jabatan: {st.session_state.jabatan}")
        st.caption(f"TA: {st.session_state.tahun_ajaran}")
        st.write("---")
        
        # --- LOGIKA PEMISAHAN MENU NAVIGASI YANG LEBIH KETAT ---
        # Menu dasar yang bisa diakses oleh semua pengguna (User / Guru / Staff)
        menu = ["Dashboard", "Rencana Penganggaran"]
        
        # Jika login sebagai Admin atau Super Admin, tambahkan menu operasional anggaran
        if st.session_state.role in ["Admin", "Super Admin"]:
            menu.insert(1, "Pengaturan Aplikasi")
            menu.insert(2, "Roleplan Pengguna")
            menu.append("Pergeseran Anggaran")
            menu.append("Pusat Validasi")
            menu.append("Cetak Anggaran")
            
        # KHUSUS "Super Admin" (Kepala Sekolah/Bendahara Utama) saja yang berhak melihat jejak audit
        if st.session_state.role == "Super Admin":
            menu.append("Log Aktivitas")
            
        pilihan_menu = st.radio("Menu Navigasi", menu)
        st.write("---")
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.rerun()

    # --- KONTEN BERDASARKAN PILIHAN MENU ---
    
    # 1. MENU DASHBOARD
    if pilihan_menu == "Dashboard":
        # Atur Header Utama Dashboard
        col_logo, col_judul = st.columns([1, 8])
        with col_logo:
            if os.path.exists(logo_path):
                st.image(logo_path, width=80)
        with col_judul:
            st.title(f"Dashboard Eksekutif - {nama_sekolah_app}")
            st.caption(f"Analisis real-time anggaran sekolah tahun ajaran {st.session_state.tahun_ajaran}")
        
        st.write("---")
        
        # Tarik data anggaran dari Excel database
        df_anggaran = load_data("Anggaran")
        
        if df_anggaran.empty:
            st.info("ℹ️ Belum ada data anggaran yang terekam di database untuk dianalisis.")
        else:
            # FILTER DATA: Keluarkan data "Kategori: Makro" (Plafond Induk) agar tidak merusak penjumlahan rincian mikro
            df_mikro = df_anggaran[df_anggaran["Kategori"] != "Makro"].copy()
            
            # -----------------------------------------------------------------
            # BARIS 1: KARTU INDIKATOR UTAMA (KPI METRICS)
            # -----------------------------------------------------------------
            # Perhitungan Logika Data Finansial
            total_plafond = df_mikro["Harga_Total"].sum()
            total_realisasi = df_mikro[df_mikro["Status"] == "Disetujui"]["Harga_Total"].sum()
            total_tertunda = df_mikro[df_mikro["Status"].isin(["Diajukan", "Usulan Baru", "Revisi"])]["Harga_Total"].sum()
            
            # Format Anggaran ke Rupiah (Titik Ribuan Indonesia)
            plafond_idr = f"Rp {total_plafond:,.0f}".replace(",", ".")
            realisasi_idr = f"Rp {total_realisasi:,.0f}".replace(",", ".")
            tertunda_idr = f"Rp {total_tertunda:,.0f}".replace(",", ".")
            
            # Tampilkan 3 Kotak KPI Melintang Horisontal
            kpi_col1, kpi_col2, kpi_col3 = st.columns(3)
            with kpi_col1:
                st.metric(label="💰 Total Plafond Seluruh Sekolah", value=plafond_idr, help="Gabungan seluruh rincian anggaran yang masuk (BOS + Komite + Yayasan)")
            with kpi_col2:
                st.metric(label="🟢 Total Dana Terpakai (Realisasi)", value=realisasi_idr, help="Total nominal anggaran yang sudah disetujui mutlak oleh Kepala Sekolah")
            with kpi_col3:
                st.metric(label="⏳ Total Anggaran Tertunda", value=tertunda_idr, help="Total nominal anggaran yang masih dalam antrean validasi (Diajukan/Baru/Revisi)")
            
            st.write("---")
            
            # -----------------------------------------------------------------
            # BARIS 2: VISUALISASI GRAFIK PIE BERSANDINGAN (KIRI & KANAN)
            # -----------------------------------------------------------------
            graph_col1, graph_col2 = st.columns(2)
            
            with graph_col1:
                st.markdown("#### 📊 Kue Penganggaran Setiap Divisi")
                # Group data berdasarkan kolom 'Bagian'
                df_pie_divisi = df_mikro.groupby("Bagian")["Harga_Total"].sum().reset_index()
                
                if df_pie_divisi.empty:
                    st.caption("Tidak ada data untuk grafik divisi.")
                else:
                    # Menggunakan st.dataframe bawaan atau jika bapak/ibu ada library chart bisa dipasang di sini. 
                    # Sebagai opsi bawaan yang sangat aman & interaktif tanpa install library tambahan, kita gunakan st.bar_chart / st.vega_lite_chart
                    st.vega_lite_chart(df_pie_divisi, {
                        'mark': {'type': 'arc', 'innerRadius': 50, 'tooltip': True},
                        'encoding': {
                            'theta': {'field': 'Harga_Total', 'type': 'quantitative'},
                            'color': {'field': 'Bagian', 'type': 'nominal', 'legend': {"orient": "bottom"}},
                        },
                        'view': {'stroke': None}
                    }, use_container_width=True)
                    
            with graph_col2:
                st.markdown("#### 📊 Sebaran Dana Per Kategori Barang")
                # Group data berdasarkan kolom 'Kategori'
                df_pie_kat = df_mikro.groupby("Kategori")["Harga_Total"].sum().reset_index()
                
                if df_pie_kat.empty:
                    st.caption("Tidak ada data untuk grafik kategori.")
                else:
                    st.vega_lite_chart(df_pie_kat, {
                        'mark': {'type': 'arc', 'innerRadius': 50, 'tooltip': True},
                        'encoding': {
                            'theta': {'field': 'Harga_Total', 'type': 'quantitative'},
                            'color': {'field': 'Kategori', 'type': 'nominal', 'legend': {"orient": "bottom"}},
                        },
                        'view': {'stroke': None}
                    }, use_container_width=True)
            
            st.write("---")
            
            # -----------------------------------------------------------------
            # BARIS 3 & 4: AREA MONITORING TABEL & HISTORI AKTIVITAS (GRID BAWAH)
            # -----------------------------------------------------------------
            bottom_col1, bottom_col2 = st.columns([1.5, 2.5]) # Kolom 1 agak ramping (notifikasi), Kolom 2 lebar (tabel divisi)
            
            with bottom_col1:
                st.markdown("#### 🔔 Notifikasi & Validasi Terakhir")
                
                # Mengambil maksimal 4 data rincian kegiatan terbaru yang dimasukkan (baris paling bawah di excel)
                df_notif = df_mikro.tail(4).iloc[::-1] # Dibalik agar yang paling baru di urutan teratas
                
                if df_notif.empty:
                    st.caption("Belum ada riwayat aktivitas pengajuan.")
                else:
                    for idx, row in df_notif.iterrows():
                        t_harga = f"Rp {row['Harga_Total']:,.0f}".replace(",", ".")
                        text_notif = f"**{row['Bagian']}** - {row['Nama_Barang']} ({t_harga})"
                        
                        # Berikan warna box dinamis berdasarkan statusnya saat ini
                        if row["Status"] == "Disetujui":
                            st.success(f"🟢 **DISETUJUI**\n\n{text_notif}")
                        elif row["Status"] in ["Diajukan", "Usulan Baru"]:
                            st.info(f"🔵 **DIAJUKAN BARU**\n\n{text_notif}")
                        elif row["Status"] == "Revisi":
                            st.warning(f"🟡 **BUTUH REVISI**\n\n{text_notif}")
                        elif row["Status"] == "Ditolak":
                            st.error(f"🔴 **DITOLAK**\n\n{text_notif}")
            
            with bottom_col2:
                st.markdown("#### 📋 Tabel Monitor Anggaran Per Divisi")
                
                # Membuat tabel pivot silang untuk memisahkan nominal yang sudah disetujui vs yang masih tertunda
                divisi_list = df_mikro["Bagian"].unique().tolist()
                pivot_data = []
                
                for div in divisi_list:
                    df_div = df_mikro[df_mikro["Bagian"] == div]
                    setujui_val = df_div[df_div["Status"] == "Disetujui"]["Harga_Total"].sum()
                    tertunda_val = df_div[df_div["Status"].isin(["Diajukan", "Usulan Baru", "Revisi"])]["Harga_Total"].sum()
                    
                    pivot_data.append({
                        "Nama Unit / Divisi": div,
                        "Total Disetujui (Realisasi)": setujui_val,
                        "Total Tertunda (Menunggu)": tertunda_val
                    })
                
                df_pivot_tampil = pd.DataFrame(pivot_data)
                
                if df_pivot_tampil.empty:
                    st.caption("Data divisi tidak tersedia.")
                else:
                    st.dataframe(
                        df_pivot_tampil,
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Total Disetujui (Realisasi)": st.column_config.NumberColumn("Total Disetujui (Realisasi)", format="Rp %,.0f"),
                            "Total Tertunda (Menunggu)": st.column_config.NumberColumn("Total Tertunda (Menunggu)", format="Rp %,.0f")
                        }
                    )

    # 2. MENU PENGATURAN APLIKASI
    elif pilihan_menu == "Pengaturan Aplikasi":
        st.title("Pengaturan Aplikasi")
        
        df_pengaturan = load_data("Pengaturan")
        if not df_pengaturan.empty:
            cur_sekolah = df_pengaturan["Nama_Sekolah"].iloc[0]
            cur_kepsek = df_pengaturan["Nama_Kepsek"].iloc[0]
            cur_bendahara = df_pengaturan["Nama_Bendahara"].iloc[0]
            cur_mulai = int(df_pengaturan["Tahun_Mulai"].iloc[0])
            cur_selesai = int(df_pengaturan["Tahun_Selesai"].iloc[0])
        else:
            cur_sekolah, cur_kepsek, cur_bendahara, cur_mulai, cur_selesai = "", "", "", 2025, 2026

        with st.form("Form Pengaturan"):
            col1, col2 = st.columns(2)
            with col1:
                input_sekolah = st.text_input("Nama Sekolah", value=cur_sekolah)
                input_kepsek = st.text_input("Nama Kepala Sekolah", value=cur_kepsek)
                input_bendahara = st.text_input("Nama Bendahara", value=cur_bendahara)
            with col2:
                input_mulai = st.number_input("Tahun Ajaran Mulai", value=cur_mulai, step=1)
                input_selesai = st.number_input("Tahun Ajaran Selesai", value=cur_selesai, step=1)
                unggah_logo = st.file_uploader("Unggah Logo Sekolah Baru (PNG/JPG)", type=['png', 'jpg', 'jpeg'])

            if st.form_submit_button("Simpan Pengaturan"):
                df_pengaturan_baru = pd.DataFrame([{
                    "Nama_Sekolah": input_sekolah,
                    "Nama_Kepsek": input_kepsek,
                    "Nama_Bendahara": input_bendahara,
                    "Tahun_Mulai": input_mulai,
                    "Tahun_Selesai": input_selesai,
                    "Logo_Path": logo_path
                }])
                
                if unggah_logo is not None:
                    path_simpan_logo = os.path.join(FOLDER_ASSETS, unggah_logo.name)
                    with open(path_simpan_logo, "wb") as f:
                        f.write(unggah_logo.get_buffer())
                    df_pengaturan_baru.at[0, "Logo_Path"] = path_simpan_logo
                
                if save_sheet_to_excel(df_pengaturan_baru, "Pengaturan"):
                    st.success("Pengaturan aplikasi berhasil disimpan!")
                    st.rerun()

    # 3. MENU ROLEPLAN PENGGUNA
    elif pilihan_menu == "Roleplan Pengguna":
        st.title("Roleplan Pengguna")
        st.write("Manajemen hak akses dan jabatan pengguna aplikasi.")
        
        df_pengguna = load_data("Pengguna")
        st.dataframe(df_pengguna, use_container_width=True, hide_index=True)
        st.write("---")

        jabatan_tersimpan = df_pengguna["Jabatan"].dropna().unique().tolist() if not df_pengguna.empty else []
        semua_jabatan = list(dict.fromkeys(JABATAN_STANDAR + jabatan_tersimpan))
        semua_jabatan.append("Jabatan Lainnya...")

        # FITUR: TAMBAH PENGGUNA BARU
        with st.expander("➕ Tambah Pengguna Baru", expanded=False):
            with st.form("form_tambah_user"):
                col_a, col_b = st.columns(2)
                with col_a:
                    new_user = st.text_input("Username (Tanpa Spasi)")
                    new_pass = st.text_input("Password")
                    new_nama = st.text_input("Nama Lengkap")
                with col_b:
                    new_role = st.selectbox("Role Akses", ["User", "Admin", "Super Admin"])
                    jabatan_pilih = st.selectbox("Pilih Jabatan", semua_jabatan, key="tambah_jabatan")
                    
                    if jabatan_pilih == "Jabatan Lainnya...":
                        new_jabatan = st.text_input("Ketik Jabatan Unik Baru").strip().title()
                    else:
                        new_jabatan = jabatan_pilih

                if st.form_submit_button("Simpan Pengguna"):
                    if new_user in df_pengguna["Username"].values:
                        st.error("Username sudah dipakai! Pilih username lain.")
                    elif not new_user or not new_pass or not new_nama or not new_jabatan:
                        st.warning("Mohon lengkapi semua kolom.")
                    else:
                        baris_baru = pd.DataFrame([{
                            "Username": new_user, "Password": new_pass,
                            "Nama_Lengkap": new_nama, "Jabatan": new_jabatan, "Role": new_role
                        }])
                        if save_sheet_to_excel(pd.concat([df_pengguna, baris_baru], ignore_index=True), "Pengguna"):
                            st.success(f"Pengguna {new_nama} berhasil ditambahkan!")
                            st.rerun()

        # FITUR: KELOLA PENGGUNA (EDIT & HAPUS)
        st.markdown("### Kelola Pengguna (Edit / Hapus)")
        list_user = ["-- Pilih Username --"] + df_pengguna["Username"].tolist()
        user_dipilih = st.selectbox("Pilih Pengguna yang akan diedit/dihapus:", list_user)

        if user_dipilih != "-- Pilih Username --":
            data_user = df_pengguna[df_pengguna["Username"] == user_dipilih].iloc[0]
            
            with st.form("form_edit_user"):
                st.write(f"**Mengedit Data: {data_user['Nama_Lengkap']}**")
                col_c, col_d = st.columns(2)
                with col_c:
                    edit_pass = st.text_input("Password Baru", value=data_user["Password"])
                    edit_nama = st.text_input("Nama Lengkap", value=data_user["Nama_Lengkap"])
                with col_d:
                    edit_role = st.selectbox("Role Akses", ["User", "Admin", "Super Admin"], 
                                             index=["User", "Admin", "Super Admin"].index(data_user["Role"]))
                    
                    index_jabatan = semua_jabatan.index(data_user["Jabatan"]) if data_user["Jabatan"] in semua_jabatan else len(semua_jabatan)-1
                    edit_jabatan_pilih = st.selectbox("Pilih Jabatan", semua_jabatan, index=index_jabatan, key="edit_jabatan")
                    
                    if edit_jabatan_pilih == "Jabatan Lainnya...":
                        edit_jabatan = st.text_input("Ketik Jabatan Unik Baru", value=data_user["Jabatan"]).strip().title()
                    else:
                        edit_jabatan = edit_jabatan_pilih

                if st.form_submit_button("Simpan Perubahan Data"):
                    idx = df_pengguna[df_pengguna["Username"] == user_dipilih].index[0]
                    df_pengguna.at[idx, "Password"] = edit_pass
                    df_pengguna.at[idx, "Nama_Lengkap"] = edit_nama
                    df_pengguna.at[idx, "Role"] = edit_role
                    df_pengguna.at[idx, "Jabatan"] = edit_jabatan
                    
                    if save_sheet_to_excel(df_pengguna, "Pengguna"):
                        st.success("Data berhasil diperbarui!")
                        st.rerun()

            with st.expander("🗑️ Hapus Pengguna Ini (Zona Berbahaya)"):
                st.warning(f"**Peringatan:** Anda akan menghapus akun **{user_dipilih}** secara permanen.")
                konfirmasi_hapus = st.checkbox(f"Saya yakin ingin menghapus {user_dipilih}")
                
                if st.button("Hapus Permanen", type="primary", disabled=not konfirmasi_hapus):
                    df_pengguna_baru = df_pengguna[df_pengguna["Username"] != user_dipilih]
                    if save_sheet_to_excel(df_pengguna_baru, "Pengguna"):
                        st.success(f"Akun {user_dipilih} telah dihapus!")
                        st.rerun()

    # 4. MENU RENCANA PENGANGGARAN (ADAPTIF & DUA ARAH + EXCEL IMPORT)
    elif pilihan_menu == "Rencana Penganggaran":
        st.title("Rencana Penganggaran")
        st.write("Sistem Adaptif Perencanaan Keuangan Sekolah (Top-Down & Bottom-Up).")
        
        df_anggaran = load_data("Anggaran")
        if df_anggaran.empty:
            df_anggaran = pd.DataFrame(columns=[
                "id", "Tahun_Ajaran", "Bagian", "Nama_Kegiatan", "Nama_Barang", 
                "Harga_Satuan", "Vol", "Satuan", "Harga_Total", "Kategori", "Sumber_Anggaran", "Keterangan", "Status"
            ])

        # A. INPUT MAKRO: KHUSUS KEPALA SEKOLAH / BENDAHARA
        if st.session_state.role in ["Admin", "Super Admin"]:
            st.markdown("### Panel Penetapan Plafond Makro (Top-Down)")
            with st.expander("🎯 Plot Plafond Kegiatan Baru", expanded=False):
                with st.form("form_makro"):
                    col_m1, col_m2 = st.columns(2)
                    with col_m1:
                        makro_bagian = st.selectbox("Divisi / Bagian Penanggung Jawab", JABATAN_STANDAR)
                        makro_kegiatan = st.text_input("Nama Kegiatan Utama (Contoh: LDKS Kesiswaan, Biaya Operasional Penatausahaan)")
                    with col_m2:
                        makro_plafond = st.number_input("Plafond Anggaran Maksimal (Rp)", min_value=0, step=100000)
                        makro_sumber = st.selectbox("Sumber Anggaran Utama", SUMBER_DANA_STANDAR)
                    
                    if st.form_submit_button("Kunci & Publikasikan Plafond"):
                        if not makro_kegiatan:
                            st.warning("Nama Kegiatan tidak boleh kosong.")
                        else:
                            id_baru = len(df_anggaran) + 1
                            baris_makro = pd.DataFrame([{
                                "id": id_baru, "Tahun_Ajaran": st.session_state.tahun_ajaran,
                                "Bagian": makro_bagian, "Nama_Kegiatan": makro_kegiatan,
                                "Nama_Barang": "Plafond Induk", "Harga_Satuan": makro_plafond,
                                "Vol": 1, "Satuan": "Paket", "Harga_Total": makro_plafond,
                                "Kategori": "Makro", "Sumber_Anggaran": makro_sumber, "Keterangan": "Pagu Atas", "Status": "Plafond Terunci"
                            }])
                            if save_sheet_to_excel(pd.concat([df_anggaran, baris_makro], ignore_index=True), "Anggaran"):
                                st.success(f"Plafond untuk '{makro_kegiatan}' berhasil dikunci!")
                                st.rerun()

        # B. INPUT MIKRO: UNTUK USER / WAKIL DIVISI (HAK AKSES DINAMIS)
        st.write("---")
        st.markdown("### Panel Rincian Anggaran Mikro (Bottom-Up)")
        
        # Penentu pembagian divisi kerja berdasarkan jabatan user login
        divisi_aktif = st.session_state.jabatan if st.session_state.jabatan else "Penatausahaan"
        st.info(f"Menampilkan lembar kerja anggaran untuk bagian: **{divisi_aktif}**")
        
        df_makro_divisi = df_anggaran[(df_anggaran["Bagian"] == divisi_aktif) & (df_anggaran["Kategori"] == "Makro")]
        list_kegiatan_pilihan = df_makro_divisi["Nama_Kegiatan"].unique().tolist()
        
        OPB = "Kegiatan Baru (Belum Ada Plafond / Usulan Mandiri)"
        list_kegiatan_pilihan.append(OPB)
        kegiatan_dipilih = st.selectbox("Pilih Kegiatan Utama yang akan Dirinci:", list_kegiatan_pilihan)
        
        # Perhitungan Peringatan Plafond Berjalan (Live Budget Indicator)
        if kegiatan_dipilih != OPB:
            pagu_induk = df_makro_divisi[df_makro_divisi["Nama_Kegiatan"] == kegiatan_dipilih]["Harga_Total"].sum()
            sumber_induk = df_makro_divisi[df_makro_divisi["Nama_Kegiatan"] == kegiatan_dipilih]["Sumber_Anggaran"].iloc[0]
            total_terpakai = df_anggaran[(df_anggaran["Nama_Kegiatan"] == kegiatan_dipilih) & (df_anggaran["Kategori"] != "Makro")]["Harga_Total"].sum()
            sisa_pagu = pagu_induk - total_terpakai
            
            # Mengubah format ribuan dari koma (Inggris) menjadi titik (Indonesia)
            sisa_pagu_idr = f"Rp {sisa_pagu:,.0f}".replace(",", ".")
            total_terpakai_idr = f"Rp {total_terpakai:,.0f}".replace(",", ".")
            
            if sisa_pagu >= 0:
                st.metric(
                    label=f"Sisa Plafond Dana ({sumber_induk})", 
                    value=sisa_pagu_idr, 
                    delta=f"Total Terpakai Divisi: {total_terpakai_idr}"
                )
            else:
                st.metric(
                    label=f"⚠️ STATUS OVER BUDGET ({sumber_induk})", 
                    value=sisa_pagu_idr, 
                    delta="Kelebihan Pengajuan Anggaran!", 
                    delta_color="inverse"
                )
        else:
            sumber_induk = "BOS Reguler"
            st.warning("Anda memilih Usulan Mandiri. Kegiatan baru ini belum memiliki plafond resmi.")

        # FITUR DUA TAB: INPUT MANUAL VS IMPORT EXCEL
        tab_manual, tab_import = st.tabs(["➕ Input Manual (Satu Per Satu)", "📥 Import Massal via Excel"])
        
        with tab_manual:
            with st.form("form_mikro_rincian"):
                col_r1, col_r2, col_r3 = st.columns([2, 1, 1])
                with col_r1: 
                    r_nama_barang = st.text_input("Nama Barang / Jasa Pengeluaran")
                with col_r2: 
                    r_harga_satuan = st.number_input("Harga Satuan (Rp)", min_value=0, step=1000)
                with col_r3: 
                    r_kategori = st.selectbox(
                        "Kategori Klasifikasi", 
                        ["Habis Pakai", "Non Inventaris", "Inventaris / Modal", "Honor", "Jasa", "Lainnya"]
                    )
                
                st.markdown("<small><b>Kalkulator Rumus Perhitungan Kuantitas Periodik (Biarkan 0 jika ingin ketik volume langsung)</b></small>", unsafe_allow_html=True)
                col_p1, col_p2, col_p3, col_p4 = st.columns(4)
                with col_p1: p_term = st.number_input("Term Waktu (Contoh: 12)", min_value=0, step=1, value=0, key="man_term")
                with col_p2: st.markdown("<p style='text-align:center; padding-top:25px;'>X</p>", unsafe_allow_html=True)
                with col_p3: p_jml = st.number_input("Jumlah Kuantitas per Term", min_value=0, step=1, value=0, key="man_jml")
                with col_p4: 
                    daftar_satuan = ["Unit", "Buah", "Rim", "Pcs", "Pak", "Box", "Lembar", "Meter", "Liter", "Orang", "Jam", "Bulan", "Kali", "Paket", "Kegiatan", "Lainnya..."]
                    satuan_terpilih = st.selectbox("Satuan Dasar", daftar_satuan, key="man_sat_select")
                    
                    if satuan_terpilih == "Lainnya...":
                        p_satuan_kecil = st.text_input("Ketik Satuan Unik Baru:", value="", key="man_sat_custom").strip().title()
                    else:
                        p_satuan_kecil = satuan_terpilih
                
                col_v1, col_v2, col_v3 = st.columns(3)
                with col_v1:
                    vol_otomatis = p_term * p_jml if (p_term > 0 and p_jml > 0) else 1
                    r_vol = st.number_input("Volume Akhir", min_value=1, value=vol_otomatis, key="man_vol")
                with col_v2:
                    satuan_otomatis = f"{p_satuan_kecil.lower()}/tahun" if (p_term > 0 and p_jml > 0) else p_satuan_kecil
                    r_satuan = st.text_input("Satuan Laporan", value=satuan_otomatis, key="man_sat_akhir")
                with col_v3:
                    # Mengunci kolom sumber anggaran jika sudah ada plafond dari Kepsek
                    r_sumber = st.selectbox("Sumber Dana", [sumber_induk], disabled=(kegiatan_dipilih != OPB))

                r_keterangan = st.text_input("Keterangan Tambahan / Spesifikasi")
                kegiatan_usulan_baru = st.text_input("Ketik Nama Kegiatan Baru (Wajib Diisi untuk Usulan Mandiri)") if kegiatan_dipilih == OPB else ""

                if st.form_submit_button("Simpan Rincian Belanja"):
                    if not r_nama_barang: 
                        st.error("Nama barang harus diisi!")
                    elif kegiatan_dipilih == OPB and not kegiatan_usulan_baru: 
                        st.error("Nama kegiatan baru wajib diisi!")
                    else:
                        id_baru = len(df_anggaran) + 1
                        nama_kegiatan_final = kegiatan_usulan_baru if kegiatan_dipilih == OPB else kegiatan_dipilih
                        status_final = "Usulan Baru" if kegiatan_dipilih == OPB else "Diajukan"
                        
                        baris_mikro = pd.DataFrame([{
                            "id": id_baru, "Tahun_Ajaran": st.session_state.tahun_ajaran, 
                            "Bagian": divisi_aktif, "Nama_Kegiatan": nama_kegiatan_final, 
                            "Nama_Barang": r_nama_barang, "Harga_Satuan": r_harga_satuan, 
                            "Vol": r_vol, "Satuan": r_satuan, "Harga_Total": r_vol * r_harga_satuan, 
                            "Kategori": r_kategori, "Sumber_Anggaran": r_sumber, "Keterangan": r_keterangan, "Status": status_final
                        }])
                        if save_sheet_to_excel(pd.concat([df_anggaran, baris_mikro], ignore_index=True), "Anggaran"):
                            st.success("Rincian berhasil direkam!")
                            st.rerun()

        with tab_import:
            st.markdown("### Unggah Rincian Menggunakan File Excel")
            st.write("Silakan unduh format template Excel di bawah ini, isi datanya di laptop, lalu upload kembali ke sini.")
            
            # MEMBUAT TEMPLATE EXCEL SECARA DINAMIS SESUAI BAGIAN GURU LOGIN
            df_template = pd.DataFrame(columns=[
                "Nama Barang", "Harga Satuan", "Term (Isi Angka)", "Jumlah per Term (Isi Angka)", 
                "Satuan Dasar (Misal: Rim/Box)", "Kategori (Habis Pakai/Non Inventaris/Inventaris)", "Keterangan"
            ])
            
            # Input contoh pengisian data ke baris ke-1 agar user paham cara isi
            df_template.loc[0] = ["Kertas A4 75 Gram", 60000, 12, 25, "Rim", "Habis Pakai", "Untuk kebutuhan tata usaha dokumen"]
            
            buffer_excel = io.BytesIO()
            with pd.ExcelWriter(buffer_excel, engine='openpyxl') as writer:
                df_template.to_excel(writer, index=False, sheet_name='Template_Anggaran')
            
            st.download_button(
                label="📥 Download Template Form Excel (.xlsx)",
                data=buffer_excel.getvalue(),
                file_name=f"Template_RAB_{divisi_aktif.replace(' ', '_')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
            st.write("---")
            berkas_diunggah = st.file_uploader("Pilih file Excel yang sudah diisi sesuai template:", type=['xlsx'])
            
            if berkas_diunggah is not None:
                try:
                    df_upload = pd.read_excel(berkas_diunggah)
                    
                    # Cek validasi kecocokan kolom wajib template
                    kolom_wajib = ["Nama Barang", "Harga Satuan", "Term (Isi Angka)", "Jumlah per Term (Isi Angka)", "Satuan Dasar (Misal: Rim/Box)"]
                    if not all(col in df_upload.columns for col in kolom_wajib):
                        st.error("Format Excel salah! Mohon gunakan template resmi di atas tanpa mengubah susunan nama kolom.")
                    else:
                        st.write("Pratinjau Data yang Akan Di-import:")
                        
                        # 1. Mengubah data kosong (NaN) menjadi 0 agar tidak error saat dikalikan
                        term_preview = df_upload["Term (Isi Angka)"].fillna(0).astype(int)
                        jml_preview = df_upload["Jumlah per Term (Isi Angka)"].fillna(0).astype(int)
                        harga_preview = df_upload["Harga Satuan"].fillna(0).astype(float)
                        
                        # 2. Hitung Matematika Volume Akhir & Total Harga
                        df_upload["Total Volume"] = [t * j if (t > 0 and j > 0) else 1 for t, j in zip(term_preview, jml_preview)]
                        df_upload["Total Harga"] = df_upload["Total Volume"] * harga_preview
                        
                        # 3. MENGGANTI NAMA KOLOM (Sesuai Request: Jadi lebih simpel & ringkas)
                        df_upload = df_upload.rename(columns={
                            "Term (Isi Angka)": "Term",
                            "Jumlah per Term (Isi Angka)": "Jumlah",
                            "Satuan Dasar (Misal: Rim/Box)": "Satuan",
                            "Kategori (Habis Pakai/Non Inventaris/Inventaris)": "Kategori"
                        })
                        
                        # 4. MENYUSUN ULANG URUTAN KOLOM (Sesuai Urutan yang Bapak/Ibu Minta)
                        urutan_kolom = [
                            "Nama Barang", "Kategori", "Term", "Jumlah", "Satuan", 
                            "Total Volume", "Harga Satuan", "Total Harga", "Keterangan"
                        ]
                        # Antisipasi jika ada kolom tambahan yang tidak sengaja terbawa dari Excel agar tidak error
                        kolom_tersedia = [col for col in urutan_kolom if col in df_upload.columns]
                        df_display = df_upload[kolom_tersedia].copy()
                        
                        # 5. MEMBERIKAN FORMAT RP DAN TITIK RIBUAN (Mencegah salah baca angka polos)
                        st.dataframe(
                            df_display, 
                            use_container_width=True,
                            column_config={
                                "Harga Satuan": st.column_config.NumberColumn(
                                    "Harga Satuan",
                                    format="Rp %,.0f"  # Otomatis tambah Rp, titik ribuan, dan hilangkan desimal .00
                                ),
                                "Total Harga": st.column_config.NumberColumn(
                                    "Total Harga",
                                    format="Rp %,.0f"  # Otomatis tambah Rp, titik ribuan, dan hilangkan desimal .00
                                )
                            }
                        )
                        
                        kegiatan_imp_final = ""
                        if kegiatan_dipilih == OPB:
                            kegiatan_imp_final = st.text_input("Ketik Nama Kegiatan Utama untuk Semua Data Excel Ini (Wajib):", key="keg_imp").strip()
                        else:
                            kegiatan_imp_final = kegiatan_dipilih
                            
                        if st.button("🚀 Konfirmasi & Proses Masuk ke Database", use_container_width=True):
                            if kegiatan_dipilih == OPB and not kegiatan_imp_final:
                                st.error("Nama kegiatan tidak boleh kosong untuk usulan mandiri!")
                            else:
                                list_baris_baru = []
                                start_id = len(df_anggaran) + 1
                                status_imp = "Usulan Baru" if kegiatan_dipilih == OPB else "Diajukan"
                                
                                for index, row in df_upload.iterrows():
                                    if pd.isna(row["Nama Barang"]): 
                                        continue
                                    
                                    # Penghitungan Rumus Periodik Otomatis saat Proses Import
                                    term_val = int(row["Term (Isi Angka)"]) if not pd.isna(row["Term (Isi Angka)"]) else 0
                                    jml_val = int(row["Jumlah per Term (Isi Angka)"]) if not pd.isna(row["Jumlah per Term (Isi Angka)"]) else 0
                                    sat_dasar = str(row["Satuan Dasar (Misal: Rim/Box)"]) if not pd.isna(row["Satuan Dasar (Misal: Rim/Box)"]) else "Unit"
                                    
                                    vol_final = term_val * jml_val if (term_val > 0 and jml_val > 0) else 1
                                    sat_final = f"{sat_dasar.lower()}/tahun" if (term_val > 0 and jml_val > 0) else sat_dasar
                                    h_satuan = float(row["Harga Satuan"]) if not pd.isna(row["Harga Satuan"]) else 0
                                    
                                    list_baris_baru.append({
                                        "id": start_id,
                                        "Tahun_Ajaran": st.session_state.tahun_ajaran,
                                        "Bagian": divisi_aktif,
                                        "Nama_Kegiatan": kegiatan_imp_final,
                                        "Nama_Barang": row["Nama Barang"],
                                        "Harga_Satuan": h_satuan,
                                        "Vol": vol_final,
                                        "Satuan": sat_final,
                                        "Harga_Total": vol_final * h_satuan,
                                        "Kategori": row["Kategori (Habis Pakai/Non Inventaris/Inventaris)"] if "Kategori (Habis Pakai/Non Inventaris/Inventaris)" in df_upload.columns else "Habis Pakai",
                                        "Sumber_Anggaran": sumber_induk,
                                        "Keterangan": row["Keterangan"] if "Keterangan" in df_upload.columns else "",
                                        "Status": status_imp
                                    })
                                    start_id += 1
                                
                                if len(list_baris_baru) > 0:
                                    df_gabung = pd.concat([df_anggaran, pd.DataFrame(list_baris_baru)], ignore_index=True)
                                    if save_sheet_to_excel(df_gabung, "Anggaran"):
                                        st.success(f"Berhasil meng-import {len(list_baris_baru)} baris rincian anggaran!")
                                        st.rerun()
                except Exception as e:
                    st.error(f"Gagal membaca file Excel: {e}")

        # MENAMPILKAN DAFTAR TABEL TABEL ANGGARAN YANG SUDAH MASUK
        st.write("---")
        st.markdown("### Lembar Kerja Anggaran Berjalan Bagian Anda")
        
        # Filter data berdasarkan divisi aktif
        df_tampil_divisi = df_anggaran[df_anggaran["Bagian"] == divisi_aktif].copy()
        
        if not df_tampil_divisi.empty:
            # 1. Menyesuaikan nama kolom agar rapi dan ringkas di layar
            df_tampil_divisi = df_tampil_divisi.rename(columns={
                "Nama_Kegiatan": "Nama Kegiatan",
                "Nama_Barang": "Nama Barang",
                "Harga_Satuan": "Harga Satuan",
                "Vol": "Total Volume",
                "Harga_Total": "Total Harga",
                "Sumber_Anggaran": "Sumber Dana"
            })
            
            # 2. Menyusun urutan kolom agar logis (Volume -> Harga Satuan -> Total Harga)
            urutan_tabel_bawah = [
                "id", "Nama Kegiatan", "Nama Barang", "Kategori", "Total Volume", 
                "Satuan", "Harga Satuan", "Total Harga", "Sumber Dana", "Keterangan", "Status"
            ]
            kolom_ready = [col for col in urutan_tabel_bawah if col in df_tampil_divisi.columns]
            df_display_bawah = df_tampil_divisi[kolom_ready]
            
            # 3. Menampilkan tabel dengan format Rp, Titik Ribuan, dan Link Otomatis
            st.dataframe(
                df_display_bawah, 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Harga Satuan": st.column_config.NumberColumn(
                        "Harga Satuan",
                        format="Rp %,.0f"
                    ),
                    "Total Harga": st.column_config.NumberColumn(
                        "Total Harga",
                        format="Rp %,.0f"
                    ),
                    "Keterangan": st.column_config.TextColumn(
                        "Keterangan",
                        help="Teks biasa akan berwarna hitam. Jika ada link internet, otomatis bisa diklik!"
                    )
                }
            )
        else:
            st.info("Belum ada rincian anggaran yang dimasukkan untuk bagian ini.")

    # 5. MENU PERGESERAN ANGGARAN (ADAPTIF: BOS DIKUNCI, NON-BOS BEBAS)
    elif pilihan_menu == "Pergeseran Anggaran":
        st.title("Pergeseran Anggaran Interaktif")
        st.write("Formulir usulan pemindahan saldo antar-mata anggaran belanja berjalan.")
        
        df_anggaran = load_data("Anggaran")
        
        if df_anggaran.empty:
            st.warning("Database anggaran kosong. Silakan isi rencana penganggaran terlebih dahulu.")
        else:
            # Filter data rincian mikro yang berstatus aktif/disetujui (bukan baris Makro/Plafond)
            df_mikro = df_anggaran[df_anggaran["Kategori"] != "Makro"].copy()
            
            # --- LAYOUT DUA KOLOM SISI KIRI DAN SISI KANAN ---
            col_kiri, col_kanan = st.columns(2)
            
            # ----------------------------------------------------
            # [ BAGIAN KIRI: MATA ANGGARAN ASAL / SUMBER SALDO ]
            # ----------------------------------------------------
            with col_kiri:
                st.markdown("### 📤 Sisi Kiri: Sumber Saldo Asal")
                
                # 1. Pilih Kegiatan Asal
                list_kegiatan_asal = sorted(df_mikro["Nama_Kegiatan"].unique().tolist())
                keg_asal = st.selectbox("1. Pilih Kegiatan Asal:", list_kegiatan_asal, key="pergeseran_keg_asal")
                
                # 2. Pilih Barang Asal berdasarkan Kegiatan yang dipilih
                df_barang_asal = df_mikro[df_mikro["Nama_Kegiatan"] == keg_asal]
                list_barang_asal = df_barang_asal["Nama_Barang"].unique().tolist()
                brg_asal = st.selectbox("2. Pilih Rincian Barang yang Dikurangi:", list_barang_asal, key="pergeseran_brg_asal")
                
                # 3. Tarik detil informasi saldo riil dari database Excel
                row_asal_terpilih = df_barang_asal[df_barang_asal["Nama_Barang"] == brg_asal].iloc[0]
                sumber_dana_asal = row_asal_terpilih["Sumber_Anggaran"]
                saldo_tersedia = float(row_asal_terpilih["Harga_Total"])
                id_baris_asal = row_asal_terpilih["id"]
                
                # Tampilkan info box indikator saldo asal
                saldo_idr = f"Rp {saldo_tersedia:,.0f}".replace(",", ".")
                st.info(f"""
                **Informasi Detil Saldo Asal:**
                * 🏛️ Sumber Dana : **{sumber_dana_asal}**
                * 📦 Satuan Barang : {row_asal_terpilih['Satuan']}
                * 💰 Sisa Anggaran Berjalan : **{saldo_idr}**
                """)

            # ----------------------------------------------------
            # [ BAGIAN KANAN: MATA ANGGARAN TUJUAN / PENGALIHAN ]
            # ----------------------------------------------------
            with col_kanan:
                st.markdown("### 📥 Sisi Kanan: Tujuan Pengalihan")
                
                # LOGIKA ADAPTIF: Jika BOS Reguler kunci sesama BOS. Jika Komite/lainnya bebaskan!
                if sumber_dana_asal == "BOS Reguler":
                    st.warning("🔒 **Sistem Mengunci Dana Negara:** Karena asal dana adalah BOS Reguler, tujuan pengalihan wajib sesama BOS Reguler.")
                    df_mikro_tujuan = df_mikro[df_mikro["Sumber_Anggaran"] == "BOS Reguler"]
                else:
                    st.success("🔓 **Sistem Membebaskan Dana Internal:** Sumber dana non-BOS terdeteksi. Anda bebas menggeser ke program bidang mana pun.")
                    df_mikro_tujuan = df_mikro.copy()
                
                # 4. Pilih Kegiatan Tujuan
                list_kegiatan_tujuan = sorted(df_mikro_tujuan["Nama_Kegiatan"].unique().tolist())
                keg_tujuan = st.selectbox("4. Pilih Kegiatan Tujuan:", list_kegiatan_tujuan, key="pergeseran_keg_tujuan")
                
                # 5. Pilih Rincian Barang Tujuan
                df_barang_tujuan = df_mikro_tujuan[df_mikro_tujuan["Nama_Kegiatan"] == keg_tujuan]
                list_barang_tujuan = df_barang_tujuan["Nama_Barang"].unique().tolist()
                
                OPSI_BARANG_BARU = "[+] Tambah Rincian Belanja Baru di Kegiatan Ini"
                list_barang_tujuan.append(OPSI_BARANG_BARU)
                brg_tujuan = st.selectbox("5. Pilih Rincian Barang Tujuan:", list_barang_tujuan, key="pergeseran_brg_tujuan")
                
                # Kondisi jika menggeser untuk rincian barang baru yang belum ada di RKAS
                if brg_tujuan == OPSI_BARANG_BARU:
                    brg_tujuan_final = st.text_input("Ketik Nama Rincian Barang Baru (Wajib):", key="pergeseran_brg_baru_txt").strip()
                    kategori_tujuan_final = st.selectbox("Kategori Barang Baru:", ["Habis Pakai", "Non Inventaris", "Inventaris / Modal", "Honor", "Jasa", "Lainnya"], key="pergeseran_kat_baru")
                    satuan_tujuan_final = st.text_input("Satuan Barang Baru (Misal: Rim/Unit):", value="Unit", key="pergeseran_sat_baru")
                    harga_satuan_tujuan_final = st.number_input("Harga Satuan Anggaran Baru (Rp):", min_value=0, step=1000, key="pergeseran_hargatxt_baru")
                    id_baris_tujuan = None
                else:
                    row_tujuan_terpilih = df_barang_tujuan[df_barang_tujuan["Nama_Barang"] == brg_tujuan].iloc[0]
                    brg_tujuan_final = brg_tujuan
                    kategori_tujuan_final = row_tujuan_terpilih["Kategori"]
                    satuan_tujuan_final = row_tujuan_terpilih["Satuan"]
                    harga_satuan_tujuan_final = float(row_tujuan_terpilih["Harga_Satuan"])
                    id_baris_tujuan = row_tujuan_terpilih["id"]
                    
                    pagu_tujuan_idr = f"Rp {float(row_tujuan_terpilih['Harga_Total']):,.0f}".replace(",", ".")
                    st.write(f"ℹ️ *Pagu berjalan barang tujuan saat ini: {pagu_tujuan_idr}*")

            # ----------------------------------------------------
            # [ BAGIAN BAWAH: INPUT NOMINAL & ALASAN ]
            # ----------------------------------------------------
            st.write("---")
            st.markdown("### 📝 Nominal & Pertanggungjawaban")
            
            col_b1, col_b2 = st.columns([1, 2])
            with col_b1:
                nominal_geser = st.number_input("6. Masukkan Nominal Dana yang Akan Digeser (Rp):", min_value=0, step=10000)
            with col_b2:
                alasan_geser = st.text_input("7. Alasan / Keterangan Keperluan Pergeseran:")
            
            # ----------------------------------------------------
            # Tombol Eksekusi & Validasi Keamanan Berlapis
            # ----------------------------------------------------
            if st.button("🚀 Ajukan Usulan Pergeseran Anggaran", use_container_width=True):
                if nominal_geser <= 0:
                    st.error("Gagal! Nominal dana yang digeser harus lebih besar dari Rp 0.")
                elif nominal_geser > saldo_tersedia:
                    st.error(f"⚠️ Penolakan Sistem: Saldo tidak mencukupi! Anda mencoba menggeser Rp {nominal_geser:,.0f} padahal dana tersedia hanya {saldo_idr}.")
                elif not alasan_geser:
                    st.error("Gagal! Mohon isi alasan pergeseran anggaran sebagai syarat akuntabilitas audit.")
                elif brg_tujuan == OPSI_BARANG_BARU and not brg_tujuan_final:
                    st.error("Gagal! Nama rincian barang baru wajib diketik.")
                elif id_baris_asal == id_baris_tujuan:
                    st.error("Gagal! Anda tidak bisa menggeser anggaran ke barang yang sama.")
                else:
                    # PROSES PEREKAMAN DATA: Menggunakan teknik Logika Duplikasi Baris Berstatus Usulan
                    id_baru_log = len(df_anggaran) + 1
                    
                    # Buat baris usulan baru penambah/pengurang di database untuk divalidasi Kepala Sekolah
                    # Sisi Pengurangan Anggaran Asal
                    baris_kurang = pd.DataFrame([{
                        "id": id_baru_log,
                        "Tahun_Ajaran": st.session_state.tahun_ajaran,
                        "Bagian": row_asal_terpilih["Bagian"],
                        "Nama_Kegiatan": keg_asal,
                        "Nama_Barang": f"(-) Pergeseran: {brg_asal}",
                        "Harga_Satuan": -nominal_geser,
                        "Vol": 1,
                        "Satuan": row_asal_terpilih["Satuan"],
                        "Harga_Total": -nominal_geser,
                        "Kategori": row_asal_terpilih["Kategori"],
                        "Sumber_Anggaran": sumber_dana_asal,
                        "Keterangan": f"Mengurangi {brg_asal} untuk {brg_tujuan_final}. Alasan: {alasan_geser}",
                        "Status": "Diajukan"  # Menunggu approval Kepsek di Pusat Validasi
                    }])
                    
                    # Sisi Penambahan Anggaran Tujuan
                    baris_tambah = pd.DataFrame([{
                        "id": id_baru_log + 1,
                        "Tahun_Ajaran": st.session_state.tahun_ajaran,
                        "Bagian": row_asal_terpilih["Bagian"], # Tetap di bawah bendera divisi pengaju
                        "Nama_Kegiatan": keg_tujuan,
                        "Nama_Barang": f"(+) Pergeseran: {brg_tujuan_final}",
                        "Harga_Satuan": nominal_geser,
                        "Vol": 1,
                        "Satuan": satuan_tujuan_final,
                        "Harga_Total": nominal_geser,
                        "Kategori": kategori_tujuan_final,
                        "Sumber_Anggaran": sumber_dana_asal, # Sumber dana mengikuti asal demi juknis BOS
                        "Keterangan": f"Menerima pergeseran dari {brg_asal}. Alasan: {alasan_geser}",
                        "Status": "Diajukan"  # Menunggu approval Kepsek di Pusat Validasi
                    }])
                    
                    df_gabung_pergeseran = pd.concat([df_anggaran, baris_kurang, baris_tambah], ignore_index=True)
                    
                    if save_sheet_to_excel(df_gabung_pergeseran, "Anggaran"):
                        st.success(f"✨ Sukses! Usulan pergeseran sebesar Rp {nominal_geser:,.0f} telah dikirim ke Pusat Validasi. Menunggu persetujuan Kepala Sekolah.")
                        st.balloons()
                        st.rerun()
        
    # 6. MENU PUSAT VALIDASI (KHUSUS KEPALA SEKOLAH / BENDAHARA)
    elif pilihan_menu == "Pusat Validasi":
        st.title("✅ Pusat Validasi Anggaran Sekolah")
        st.write("Daftar seluruh usulan rincian mikro, usulan mandiri, dan pergeseran dana yang membutuhkan persetujuan mutlak:")
        
        df_anggaran = load_data("Anggaran")
        
        if df_anggaran.empty:
            st.info("Tidak ada data anggaran di dalam database.")
        else:
            # Filter hanya menampilkan baris yang butuh approval (Diajukan atau Usulan Baru)
            df_butuh_validasi = df_anggaran[df_anggaran["Status"].isin(["Diajukan", "Usulan Baru"])].copy()
            
            if df_butuh_validasi.empty:
                st.success("✨ Semua usulan jernih! Tidak ada antrean usulan anggaran yang menggantung saat ini.")
            else:
                # 1. TAMPILKAN TABEL UTAMA DENGAN FORMAT RP
                df_validasi_display = df_butuh_validasi.rename(columns={
                    "Nama_Kegiatan": "Nama Kegiatan",
                    "Nama_Barang": "Nama Barang",
                    "Harga_Satuan": "Harga Satuan",
                    "Vol": "Total Volume",
                    "Harga_Total": "Total Harga",
                    "Sumber_Anggaran": "Sumber Dana"
                })
                
                urutan_kolom_val = [
                    "id", "Tahun_Ajaran", "Bagian", "Nama Kegiatan", "Nama Barang", 
                    "Kategori", "Total Volume", "Satuan", "Harga Satuan", "Total Harga", "Sumber Dana", "Keterangan", "Status"
                ]
                kolom_val_ready = [col for col in urutan_kolom_val if col in df_validasi_display.columns]
                
                st.dataframe(
                    df_validasi_display[kolom_val_ready], 
                    use_container_width=True, 
                    hide_index=True,
                    column_config={
                        "id": st.column_config.NumberColumn("ID Anggaran"),
                        "Harga Satuan": st.column_config.NumberColumn("Harga Satuan", format="Rp %,.0f"),
                        "Total Harga": st.column_config.NumberColumn("Total Harga", format="Rp %,.0f")
                    }
                )
                
                st.write("---")
                st.markdown("### ⚙️ Panel Eksekusi Keputusan (Kepala Sekolah / Super Admin)")
                
                # Dropdown interaktif untuk memilih ID Anggaran mana yang mau diproses
                list_id_usulan = df_butuh_validasi["id"].unique().tolist()
                id_terpilih = st.selectbox("🎯 Pilih ID Anggaran yang akan dieksekusi:", list_id_usulan)
                
                # Tarik informasi detail barang untuk konfirmasi visual
                row_konfirmasi = df_butuh_validasi[df_butuh_validasi["id"] == id_terpilih].iloc[0]
                total_harga_idr = f"Rp {float(row_konfirmasi['Harga_Total']):,.0f}".replace(",", ".")
                
                st.markdown(f"""
                > **Konfirmasi Usulan Terpilih:** > * 🏛️ **Divisi Pengaju:** {row_konfirmasi['Bagian']} | 📌 **Kegiatan:** {row_konfirmasi['Nama_Kegiatan']}  
                > * 📦 **Rincian Barang:** {row_konfirmasi['Nama_Barang']} ({row_konfirmasi['Vol']} {row_konfirmasi['Satuan']})  
                > * 💰 **Total Nilai Anggaran:** **{total_harga_idr}** bersumber dari **{row_konfirmasi['Sumber_Anggaran']}**
                """)
                
                # Input catatan/alasan penolakan atau revisi
                catatan_admin = st.text_input("📝 Catatan / Alasan dari Kepala Sekolah (Wajib diisi jika Menolak atau Meminta Revisi):", value="")
                
                # --- FUNGSI DIALOG POP-UP INTERAKTIF (BAWAAN STREAMLIT) ---
                @st.dialog("⚠️ Verifikasi & Konfirmasi Keputusan")
                def konfirmasi_keputusan_dialog(action_type, id_target, data_anggaran, catatan):
                    st.warning(f"Apakah Anda yakin ingin memproses **{action_type.upper()}** pada Anggaran **ID {id_target}**?")
                    st.write(f"• **Barang:** {row_konfirmasi['Nama_Barang']}")
                    st.write(f"• **Nilai:** {total_harga_idr}")
                    if catatan:
                        st.write(f"• **Catatan Anda:** *\"{catatan}\"*")
                    
                    st.write("Tindakan ini akan merubah isi database laporan keuangan.")
                    
                    col_d1, col_d2 = st.columns(2)
                    with col_d1:
                        if st.button("✅ Ya, Saya Yakin", use_container_width=True, type="primary"):
                            idx_target = data_anggaran[data_anggaran["id"] == id_target].index
                            
                            for idx in idx_target:
                                if action_type == "setuju":
                                    data_anggaran.at[idx, "Status"] = "Disetujui"
                                    if catatan:
                                        data_anggaran.at[idx, "Keterangan"] = f"{data_anggaran.at[idx, 'Keterangan']} | Catatan Kepsek: {catatan}"
                                elif action_type == "revisi":
                                    data_anggaran.at[idx, "Status"] = "Revisi"
                                    data_anggaran.at[idx, "Keterangan"] = f"{data_anggaran.at[idx, 'Keterangan']} | ⚠️ CATATAN REVISI KEPSEK: {catatan}"
                                elif action_type == "tolak":
                                    data_anggaran.at[idx, "Status"] = "Ditolak"
                                    data_anggaran.at[idx, "Keterangan"] = f"{data_anggaran.at[idx, 'Keterangan']} | ❌ ALASAN DITOLAK KEPSEK: {catatan}"
                            
                            # Simpan ke Excel secara permanen
                            if save_sheet_to_excel(data_anggaran, "Anggaran"):
                                st.success("Database berhasil diperbarui!")
                                st.rerun()
                    with col_d2:
                        if st.button("❌ Batal", use_container_width=True):
                            st.rerun()

                # --- TOMBOL PEMICU DIALOG DI LAYAR UTAMA ---
                st.write(" ")
                col_btn1, col_btn2, col_btn3, _ = st.columns([1.2, 1.5, 1.2, 2])
                
                with col_btn1:
                    if st.button("🟢 Setujui", use_container_width=True, type="primary"):
                        # Panggil fungsi pop-up dialog
                        konfirmasi_keputusan_dialog("setuju", id_terpilih, df_anggaran, catatan_admin)
                            
                with col_btn2:
                    if st.button("🟡 Minta Revisi", use_container_width=True):
                        if not catatan_admin:
                            st.error("Gagal! Mohon isi Catatan/Alasan bagian mana yang harus direvisi oleh guru.")
                        else:
                            # Panggil fungsi pop-up dialog
                            konfirmasi_keputusan_dialog("revisi", id_terpilih, df_anggaran, catatan_admin)

                with col_btn3:
                    if st.button("🔴 Tolak", use_container_width=True):
                        if not catatan_admin:
                            st.error("Gagal! Mohon isi Catatan/Alasan mengapa anggaran ini ditolak sebagai transparansi.")
                        else:
                            # Panggil fungsi pop-up dialog
                            konfirmasi_keputusan_dialog("tolak", id_terpilih, df_anggaran, catatan_admin)
        
    # 7. MENU LOG AKTIVITAS
    elif pilihan_menu == "Log Aktivitas":
        st.title("🕵️ Log Aktivitas")
        df_log = load_data("Log_Aktivitas")
        st.dataframe(df_log, use_container_width=True, hide_index=True)
        
    # 8. MENU CETAK ANGGARAN (FORMAT LANDSCAPE & FILTER ADAPTIF)
    elif pilihan_menu == "Cetak Anggaran":
        st.title("🖨️ Cetak Anggaran Resmi (RAB)")
        st.write("Silakan sesuaikan filter di bawah untuk memformat dokumen Rencana Anggaran Biaya (RAB) siap cetak.")
        
        df_anggaran = load_data("Anggaran")
        
        if df_anggaran.empty:
            st.warning("Database anggaran kosong. Tidak ada data yang dapat dicetak.")
        else:
            # Filter hanya rincian anggaran aktif (bukan baris makro/pagu)
            df_cetak_base = df_anggaran[df_anggaran["Kategori"] != "Makro"].copy()
            
            # --- PANEL FILTER CETAK ---
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                list_bagian = ["Semua Bagian (Global)"] + sorted(df_cetak_base["Bagian"].unique().tolist())
                filter_bagian = st.selectbox("📁 Pilih Unit / Bagian Divisi:", list_bagian)
                
                list_sumber = ["Semua Sumber Dana"] + sorted(df_cetak_base["Sumber_Anggaran"].unique().tolist())
                filter_sumber = st.selectbox("💰 Pilih Sumber Dana:", list_sumber)
                
            with col_f2:
                list_ta = sorted(df_cetak_base["Tahun_Ajaran"].unique().tolist())
                filter_ta = st.selectbox("📅 Pilih Tahun Ajaran:", list_ta)
                
                # Standar dokumen resmi: Mengunci hanya yang sudah disetujui Kepala Sekolah
                filter_status = st.selectbox("📌 Status Anggaran:", ["Hanya yang Disetujui", "Semua Status (Draf & Usulan)"])
            
            # --- PROSES FILTER DATA ---
            df_filtered = df_cetak_base[df_cetak_base["Tahun_Ajaran"] == filter_ta].copy()
            
            if filter_bagian != "Semua Bagian (Global)":
                df_filtered = df_filtered[df_filtered["Bagian"] == filter_bagian]
            if filter_sumber != "Semua Sumber Dana":
                df_filtered = df_filtered[df_filtered["Sumber_Anggaran"] == filter_sumber]
            if filter_status == "Hanya yang Disetujui":
                df_filtered = df_filtered[df_filtered["Status"] == "Disetujui"]
                
            st.write("---")
            
            if df_filtered.empty:
                st.info("Tidak ada data anggaran yang cocok dengan kombinasi filter di atas.")
            else:
                # --- DESAIN TAMPILAN CETAK LANDSCAPE (HTML & CASCADING STYLE SHEETS) ---
                # Di sini kita paksa tampilan cetak komputer menjadi mendatar/landscape saat di-print
                total_nominal = df_filtered["Harga_Total"].sum()
                total_nominal_idr = f"Rp {total_nominal:,.0f}".replace(",", ".")
                
                # Susun nomor urut untuk cetakan formal
                df_filtered = df_filtered.reset_index(drop=True)
                df_filtered["No"] = df_filtered.index + 1
                
                # Buat baris tabel dalam bentuk HTML agar bisa diatur lebar kertas mendatarnya
                html_rows = ""
                for idx, row in df_filtered.iterrows():
                    h_satuan = f"{row['Harga_Satuan']:,.0f}".replace(",", ".")
                    h_total = f"{row['Harga_Total']:,.0f}".replace(",", ".")
                    # Singkat kode kategori agar muat di kertas mendatar
                    kat_singkat = "HBP" if row["Kategori"] == "Habis Pakai" else ("INV" if "Inventaris" in row["Kategori"] else ("HNR" if row["Kategori"] == "Honor" else "JSA"))
                    
                    html_rows += f"""
                    <tr>
                        <td style='text-align:center;'>{row['No']}</td>
                        <td>{row['Bagian']}</td>
                        <td>{row['Nama_Kegiatan']}</td>
                        <td>{row['Nama_Barang']}</td>
                        <td style='text-align:center;'>{kat_singkat}</td>
                        <td style='text-align:center;'>{row['Vol']} {row['Satuan']}</td>
                        <td style='text-align:right;'>{h_satuan}</td>
                        <td style='text-align:right; font-weight:bold;'>{h_total}</td>
                        <td>{row['Keterangan'] if pd.notna(row['Keterangan']) else '-'}</td>
                    </tr>
                    """
                
                # Dokumen Kontainer HTML Utama dengan Perintah CSS '@page { size: landscape; }'
                dokumen_html = f"""
                <html>
                <head>
                <style>
                    @page {{ size: landscape; margin: 15mm; }}
                    body {{ font-family: 'Arial', sans-serif; color: #333; font-size: 11px; }}
                    .kop-surat {{ text-align: center; font-weight: bold; margin-bottom: 15px; border-bottom: 3px solid #000; padding-bottom: 5px; }}
                    .judul-dokumen {{ text-align: center; font-size: 14px; font-weight: bold; text-transform: uppercase; margin-bottom: 15px; }}
                    .meta-info {{ margin-bottom: 10px; font-size: 11px; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 5px; }}
                    th {{ background-color: #f2f2f2; border: 1px solid #111; padding: 6px; font-weight: bold; text-align: center; }}
                    td {{ border: 1px solid #111; padding: 5px; vertical-align: top; }}
                    .total-row {{ font-weight: bold; background-color: #f9f9f9; }}
                    .ttd-container {{ width: 100%; margin-top: 30px; font-size: 11px; }}
                    .ttd-table {{ width: 100%; border: none !important; }}
                    .ttd-table td {{ border: none !important; padding: 0px; }}
                </style>
                </head>
                <body>
                    <div class='kop-surat'>
                        <span style='font-size: 14px;'>YAYASAN PENDIDIKAN SEKOLAH SEJAHTERA</span><br>
                        <span style='font-size: 16px;'>REKAPITULASI RENCANA ANGGARAN BIAYA (RAB) OPERASIONAL</span><br>
                        <span style='font-size: 10px; font-weight: normal;'>Jl. Pendidikan No. 1, Sektor Edukasi | Email: info@sekolah.sch.id</span>
                    </div>
                    
                    <div class='judul-dokumen'>LAPORAN RESMI RENCANA ANGGARAN BIAYA (RAB)</div>
                    
                    <div class='meta-info'>
                        <strong>Tahun Ajaran:</strong> {filter_ta} | 
                        <strong>Unit Kerja:</strong> {filter_bagian} | 
                        <strong>Sumber Dana:</strong> {filter_sumber} | 
                        <strong>Status Data:</strong> {filter_status}
                    </div>
                    
                    <table>
                        <thead>
                            <tr>
                                <th style='width:3%;'>NO</th>
                                <th style='width:10%;'>BAGIAN</th>
                                <th style='width:15%;'>NAMA KEGIATAN</th>
                                <th style='width:20%;'>RINCIAN BARANG / JASA</th>
                                <th style='width:5%;'>KTG*</th>
                                <th style='width:8%;'>VOLUME</th>
                                <th style='width:10%;'>SATUAN (Rp)</th>
                                <th style='width:11%;'>TOTAL (Rp)</th>
                                <th style='width:18%;'>KETERANGAN</th>
                            </tr>
                        </thead>
                        <tbody>
                            {html_rows}
                            <tr class='total-row'>
                                <td colspan='7' style='text-align:right; padding: 8px;'>TOTAL KESELURUHAN ALOKASI DANA:</td>
                                <td style='text-align:right; padding: 8px; font-size: 12px; color: #d32f2f;'>{total_nominal_idr}</td>
                                <td style='font-size:9px; font-style:italic;'>*Legenda: HBP=Habis Pakai, INV=Inventaris, HNR=Honor, JSA=Jasa</td>
                            </tr>
                        </tbody>
                    </table>
                    
                    <div class='ttd-container'>
                        <table class='ttd-table'>
                            <tr>
                                <td style='width: 35%;'>
                                    Mengetahui,<br>
                                    <strong>Bendahara Sekolah</strong>
                                    <br><br><br><br><br>
                                    ( ................................................... )<br>
                                    NIP/NIY.
                                </td>
                                <td style='width: 30%;'></td>
                                <td style='width: 35%; text-align: left;'>
                                    Kota Depok, 29 Mei 2026<br>
                                    Menyetujui,<br>
                                    <strong>Kepala Sekolah</strong>
                                    <br><br><br><br><br>
                                    ( ................................................... )<br>
                                    NIP/NIY.
                                </td>
                            </tr>
                        </table>
                    </div>
                </body>
                </html>
                """
                
                # Tampilkan pratinjau dokumen di layar Streamlit bapak/ibu
                st.markdown("### 👀 Pratinjau Dokumen Cetak:")
                st.components.v1.html(dokumen_html, height=450, scrolling=True)
                
                # --- TOMBOL CETAK LANDSCAPE OTOMATIS ---
                st.write(" ")
                st.markdown("💡 **Petunjuk Cetak:** Klik tombol di bawah ini. Saat jendela cetak komputer muncul, pastikan memilih opsi **Save as PDF** dan pastikan orientasi kertas otomatis mendeteksi **Landscape**.")
                
                # Trik injeksi Javascript window.print() untuk memicu print PDF bawaan sistem operasi komputer
                tombol_print_html = f"""
                <script>
                function cetakDokumen() {{
                    var doc_cetak = window.open('', '_blank');
                    doc_cetak.document.write({repr(dokumen_html)});
                    doc_cetak.document.close();
                    doc_cetak.focus();
                    setTimeout(function() {{ doc_cetak.print(); }}, 500);
                }}
                </script>
                <button onclick="cetakDokumen()" style="width: 100%; background-color: #ff4b4b; color: white; padding: 12px 20px; border: none; border-radius: 4px; cursor: pointer; font-size: 16px; font-weight: bold;">
                    🖨️ Cetak Dokumen Rekap RAB (Landscape PDF)
                </button>
                """
                st.components.v1.html(tombol_print_html, height=60)

# ==========================================
# 4. LOGIKA ROUTING UTAMA APLIKASI
# ==========================================
if not st.session_state.logged_in:
    login_page()
else:
    main_page()