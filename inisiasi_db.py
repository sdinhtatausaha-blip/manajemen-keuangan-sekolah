import os
import pandas as pd
from datetime import datetime

# Nama file database lokal
FILE_DB = "keuangan_sekolah.xlsx"

def inisiasi_database():
    print("Mengecek database sistem keuangan...")
    
    if not os.path.exists(FILE_DB):
        print("File Excel belum ada. Membangun struktur database baru...")
        
        # 1. Sheet Pengaturan (Metadata Sekolah & Tahun Ajaran)
        df_pengaturan = pd.DataFrame({
            "Nama_Sekolah": ["SD/SMP/SMA Default"],
            "Logo_Path": ["assets/logo.png"],
            "Nama_Kepsek": ["Nama Kepala Sekolah"],
            "Nama_Bendahara": ["Nama Bendahara"],
            "Tahun_Mulai": [2025],
            "Tahun_Selesai": [2026]
        })
        
        # 2. Sheet Pengguna (Roleplan)
        # Password idealnya di-hash nanti, ini draft awal
        df_pengguna = pd.DataFrame({
            "Username": ["admin", "kepsek", "user_guru"],
            "Password": ["admin123", "kepsek123", "guru123"],
            "Nama_Lengkap": ["Budi Bendahara", "Andi Kepsek", "Siti Guru"],
            "Jabatan": ["Bendahara Sekolah", "Kepala Sekolah", "Pembina Pramuka"],
            "Role": ["Admin", "Super Admin", "User"]
        })
        
        # 3. Sheet Rencana Pemasukan
        df_pemasukan = pd.DataFrame(columns=[
            "ID_Masuk", "Tahun_Ajaran", "Sumber_Dana", "Bulan_Target", 
            "Nominal_Target", "Status_Realisasi"
        ])
        
        # 4. Sheet Rencana Pengeluaran (Tabel Induk & Anak)
        df_pengeluaran = pd.DataFrame(columns=[
            "ID_Keluar", "Tahun_Ajaran", "Nama_Kegiatan_Barang", "Sifat", # Sifat: Global/Rinci
            "ID_Parent", # Kosong jika Global, isi ID_Keluar Induk jika Rinci
            "Kategori", "Volume", "Term", "Satuan", "Harga_Satuan", 
            "Harga_Total", "Status_Validasi" # Draft, Diajukan, Direvisi, Disetujui
        ])
        
        # 5. Sheet Pergeseran Anggaran
        df_pergeseran = pd.DataFrame(columns=[
            "ID_Geser", "Tanggal", "Tahun_Ajaran", "Dari_ID_Keluar", 
            "Ke_ID_Keluar", "Nominal", "Alasan", "Status_Validasi"
        ])
        
        # 6. Sheet Log Aktivitas (Audit Trail)
        waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        df_log = pd.DataFrame({
            "Waktu": [waktu_sekarang],
            "Username": ["Sistem"],
            "Role": ["Sistem"],
            "Aktivitas": ["Inisiasi Database"],
            "Detail_Aksi": ["Membangun file database keuangan_sekolah.xlsx untuk pertama kali"],
            "Tahun_Ajaran": ["2025/2026"]
        })
        
        # Proses menyimpan semua sheet ke dalam satu file Excel
        with pd.ExcelWriter(FILE_DB, engine="openpyxl") as writer:
            df_pengaturan.to_excel(writer, sheet_name="Pengaturan", index=False)
            df_pengguna.to_excel(writer, sheet_name="Pengguna", index=False)
            df_pemasukan.to_excel(writer, sheet_name="Rencana_Pemasukan", index=False)
            df_pengeluaran.to_excel(writer, sheet_name="Rencana_Pengeluaran", index=False)
            df_pergeseran.to_excel(writer, sheet_name="Pergeseran_Anggaran", index=False)
            df_log.to_excel(writer, sheet_name="Log_Aktivitas", index=False)
            
        print(f"Sukses! Database '{FILE_DB}' berhasil dibuat dengan 6 sheet terintegrasi.")
    else:
        print(f"Database '{FILE_DB}' sudah tersedia dan siap digunakan.")

if __name__ == "__main__":
    inisiasi_database()