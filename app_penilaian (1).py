import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
import pandas as pd
from fpdf import FPDF
import os
import sys
import subprocess
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime

# ==========================================
# KONFIGURASI DATABASE
# ==========================================
DB_HOST = "localhost"
DB_USER = "root"
DB_PASS = ""             # Sesuaikan password MySQL Anda
DB_NAME = "db_penilaian_siswa"

def koneksi_db():
    try:
        return mysql.connector.connect(
            host=DB_HOST, user=DB_USER, password=DB_PASS, database=DB_NAME
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Error Koneksi", f"Gagal terhubung ke database: {err}")
        return None

# ==========================================
# AUTO-SETUP DATABASE & DATA DUMMY
# ==========================================
def inisialisasi_database():
    try:
        conn = mysql.connector.connect(host=DB_HOST, user=DB_USER, password=DB_PASS)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        conn.database = DB_NAME

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id_user INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL, role ENUM('Admin', 'Guru') NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS kelas (
                id_kelas INT AUTO_INCREMENT PRIMARY KEY, nama_kelas VARCHAR(50) NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS siswa (
                nis VARCHAR(20) PRIMARY KEY, nama_siswa VARCHAR(100) NOT NULL,
                id_kelas INT, FOREIGN KEY (id_kelas) REFERENCES kelas(id_kelas) ON DELETE SET NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mapel (
                id_mapel INT AUTO_INCREMENT PRIMARY KEY, nama_mapel VARCHAR(100) NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nilai (
                id_nilai INT AUTO_INCREMENT PRIMARY KEY, nis VARCHAR(20), id_mapel INT,
                nilai_tugas DECIMAL(5,2) DEFAULT 0, nilai_praktik DECIMAL(5,2) DEFAULT 0, nilai_ujian DECIMAL(5,2) DEFAULT 0,
                nilai_akhir DECIMAL(5,2) DEFAULT 0, predikat VARCHAR(5),
                FOREIGN KEY (nis) REFERENCES siswa(nis) ON DELETE CASCADE,
                FOREIGN KEY (id_mapel) REFERENCES mapel(id_mapel) ON DELETE CASCADE
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'Admin'), ('guru', 'guru123', 'Guru')")

        cursor.execute("SELECT COUNT(*) FROM kelas")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO kelas (nama_kelas) VALUES ('X RPL 1'), ('XI TKJ 2')")

        cursor.execute("SELECT COUNT(*) FROM mapel")
        if cursor.fetchone()[0] == 0:
            mapel_list = ['Matematika', 'Bahasa Indonesia', 'Bahasa Inggris', 'IPA', 'IPS', 'Informatika']
            for m in mapel_list:
                cursor.execute("INSERT INTO mapel (nama_mapel) VALUES (%s)", (m,))

        cursor.execute("SELECT COUNT(*) FROM siswa")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT id_kelas FROM kelas LIMIT 2")
            kelas_ids = [row[0] for row in cursor.fetchall()]

            data_siswa = [
                ('1001', 'Budi Santoso', kelas_ids[0]),
                ('1002', 'Siti Aminah', kelas_ids[0]),
                ('1003', 'Agus Setiawan', kelas_ids[0]),
                ('1004', 'Dewi Lestari', kelas_ids[0]),
                ('1005', 'Rudi Hermawan', kelas_ids[0]),
                ('2001', 'Andi Wijaya', kelas_ids[1] if len(kelas_ids) > 1 else kelas_ids[0]),
                ('2002', 'Rina Melati', kelas_ids[1] if len(kelas_ids) > 1 else kelas_ids[0]),
                ('2003', 'Joko Prasetyo', kelas_ids[1] if len(kelas_ids) > 1 else kelas_ids[0]),
                ('2004', 'Maya Sari', kelas_ids[1] if len(kelas_ids) > 1 else kelas_ids[0]),
                ('2005', 'Fajar Nugroho', kelas_ids[1] if len(kelas_ids) > 1 else kelas_ids[0]),
            ]
            for siswa in data_siswa:
                cursor.execute("INSERT INTO siswa (nis, nama_siswa, id_kelas) VALUES (%s, %s, %s)", siswa)

        conn.commit()
        cursor.close()
        conn.close()
    except mysql.connector.Error as err:
        messagebox.showerror("Fatal Error", f"Gagal menyiapkan database:\n{err}\n\nPastikan MySQL (XAMPP) sudah berjalan.")
        sys.exit()

# ==========================================
# FUNGSI HITUNG PREDIKAT
# ==========================================
def hitung_predikat(nilai_akhir):
    if nilai_akhir >= 85: return "A"
    elif nilai_akhir >= 75: return "B"
    elif nilai_akhir >= 60: return "C"
    elif nilai_akhir >= 50: return "D"
    else: return "E"

# ==========================================
# FUNGSI BUKA FILE LINTAS PLATFORM
# ==========================================
def buka_file(file_path):
    """Membuka file dengan aplikasi default sesuai OS."""
    try:
        if os.name == 'nt':  # Windows
            os.startfile(file_path)
        elif sys.platform == 'darwin':  # macOS
            subprocess.Popen(['open', file_path])
        else:  # Linux
            subprocess.Popen(['xdg-open', file_path])
        return True
    except Exception:
        return False

# ==========================================
# CLASS LOGIN WINDOW
# ==========================================
class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Login - Aplikasi Penilaian")
        self.root.resizable(False, False)

        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        x = (screen_width // 2) - (350 // 2)
        y = (screen_height // 2) - (250 // 2)
        self.root.geometry(f"350x250+{x}+{y}")

        self.var_user = tk.StringVar()
        self.var_pass = tk.StringVar()

        tk.Label(root, text="LOGIN APLIKASI", font=("Arial", 14, "bold")).pack(pady=15)

        frame_form = tk.Frame(root)
        frame_form.pack(pady=5)

        tk.Label(frame_form, text="Username").grid(row=0, column=0, sticky="w", pady=5)
        tk.Entry(frame_form, textvariable=self.var_user).grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_form, text="Password").grid(row=1, column=0, sticky="w", pady=5)
        tk.Entry(frame_form, textvariable=self.var_pass, show="*").grid(row=1, column=1, padx=5, pady=5)

        tk.Button(root, text="Login", bg="blue", fg="white", width=15, command=self.proses_login).pack(pady=15)

    def proses_login(self):
        username = self.var_user.get()
        password = self.var_pass.get()

        if not username or not password:
            messagebox.showwarning("Peringatan", "Username dan Password wajib diisi!")
            return

        db = koneksi_db()
        if db:
            cursor = db.cursor()
            cursor.execute("SELECT role FROM users WHERE username=%s AND password=%s", (username, password))
            result = cursor.fetchone()
            db.close()

            if result:
                role = result[0]
                messagebox.showinfo("Sukses", f"Login berhasil! Selamat datang, {username} ({role})")
                self.root.destroy()

                root_app = tk.Tk()
                AplikasiPenilaian(root_app, username, role)
                root_app.mainloop()
            else:
                messagebox.showerror("Gagal", "Username atau Password salah!")

# ==========================================
# CLASS APLIKASI UTAMA
# ==========================================
class AplikasiPenilaian:
    def __init__(self, root, username, role):
        self.root = root
        self.username = username
        self.role = role

        self.root.title(f"Aplikasi Pengolahan Nilai Siswa - {username} ({role})")
        self.root.geometry("1100x700")

        header = tk.Frame(self.root, bg="#2c3e50", height=50)
        header.pack(fill="x")
        tk.Label(header, text=f"User: {username} | Role: {role}", bg="#2c3e50", fg="white",
                 font=("Arial", 10, "bold")).pack(side="right", padx=10, pady=15)

        nav_frame = tk.Frame(header, bg="#2c3e50")
        nav_frame.pack(side="left", padx=10, pady=10)
        tk.Button(nav_frame, text="Input Nilai", command=self.show_nilai_frame).pack(side="left", padx=5)
        tk.Button(nav_frame, text="Dashboard Grafik", command=self.show_dashboard_frame).pack(side="left", padx=5)

        if self.role == "Admin":
            tk.Button(nav_frame, text="Data Siswa & Mapel", command=self.show_master_frame).pack(side="left", padx=5)
            tk.Button(nav_frame, text="Backup DB", bg="orange", command=self.backup_db).pack(side="left", padx=5)
            tk.Button(nav_frame, text="Restore DB", bg="orange", command=self.restore_db).pack(side="left", padx=5)

        self.container = tk.Frame(self.root)
        self.container.pack(fill="both", expand=True)

        self.frame_nilai = tk.Frame(self.container)
        self.frame_master = tk.Frame(self.container)
        self.frame_dashboard = tk.Frame(self.container)

        self.setup_ui_nilai()
        self.setup_ui_master()
        self.setup_ui_dashboard()

        self.show_nilai_frame()

    # ==========================================
    # NAVIGASI FRAME
    # ==========================================
    def show_nilai_frame(self):
        self.frame_master.pack_forget(); self.frame_dashboard.pack_forget()
        self.frame_nilai.pack(fill="both", expand=True)
        self.load_combobox()
        self.load_data_nilai()

    def show_master_frame(self):
        self.frame_nilai.pack_forget(); self.frame_dashboard.pack_forget()
        self.frame_master.pack(fill="both", expand=True)
        self.load_data_master()

    def show_dashboard_frame(self):
        self.frame_nilai.pack_forget(); self.frame_master.pack_forget()
        self.frame_dashboard.pack(fill="both", expand=True)
        self.update_dashboard()

    # ==========================================
    # FRAME 1: INPUT NILAI
    # ==========================================
    def setup_ui_nilai(self):
        self.var_nis = tk.StringVar()
        self.var_mapel = tk.StringVar()
        self.var_tugas = tk.StringVar()
        self.var_praktik = tk.StringVar()
        self.var_ujian = tk.StringVar()
        self.var_search = tk.StringVar()

        frame_input = tk.LabelFrame(self.frame_nilai, text="Input Nilai Siswa", padx=10, pady=10)
        frame_input.pack(fill="x", padx=10, pady=5)

        tk.Label(frame_input, text="NIS Siswa").grid(row=0, column=0, sticky="w")
        self.cb_siswa = ttk.Combobox(frame_input, textvariable=self.var_nis, state="readonly", width=30)
        self.cb_siswa.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_input, text="Mata Pelajaran").grid(row=0, column=2, sticky="w")
        self.cb_mapel = ttk.Combobox(frame_input, textvariable=self.var_mapel, state="readonly", width=25)
        self.cb_mapel.grid(row=0, column=3, padx=5, pady=5)

        tk.Label(frame_input, text="Nilai Tugas").grid(row=1, column=0, sticky="w")
        tk.Entry(frame_input, textvariable=self.var_tugas, width=10).grid(row=1, column=1, padx=5, pady=5, sticky="w")

        tk.Label(frame_input, text="Nilai Praktik").grid(row=1, column=2, sticky="w")
        tk.Entry(frame_input, textvariable=self.var_praktik, width=10).grid(row=1, column=3, padx=5, pady=5, sticky="w")

        tk.Label(frame_input, text="Nilai Ujian").grid(row=1, column=4, sticky="w")
        tk.Entry(frame_input, textvariable=self.var_ujian, width=10).grid(row=1, column=5, padx=5, pady=5, sticky="w")

        frame_btn = tk.Frame(self.frame_nilai)
        frame_btn.pack(fill="x", padx=10, pady=5)

        tk.Button(frame_btn, text="Simpan & Hitung Otomatis", bg="green", fg="white",
                  command=self.simpan_nilai).pack(side="left", padx=5)

        if self.role == "Admin":
            tk.Button(frame_btn, text="Hapus Nilai", bg="red", fg="white",
                      command=self.hapus_nilai).pack(side="left", padx=5)
            tk.Button(frame_btn, text="Ekspor Excel", bg="blue", fg="white",
                      command=self.ekspor_excel).pack(side="right", padx=5)

        tk.Button(frame_btn, text="Cetak Laporan PDF", bg="purple", fg="white",
                  command=self.cetak_pdf).pack(side="right", padx=5)

        frame_tabel = tk.Frame(self.frame_nilai)
        frame_tabel.pack(fill="both", expand=True, padx=10, pady=5)

        tk.Label(frame_tabel, text="Cari NIS/Nama:").pack(side="left", padx=5)
        tk.Entry(frame_tabel, textvariable=self.var_search).pack(side="left", padx=5)
        tk.Button(frame_tabel, text="Cari", command=self.load_data_nilai).pack(side="left")

        kolom = ("ID", "NIS", "Nama Siswa", "Kelas", "Mapel", "Tugas", "Praktik", "Ujian", "Akhir", "Predikat", "Ranking")
        self.tree_nilai = ttk.Treeview(frame_tabel, columns=kolom, show="headings")

        for col in kolom:
            self.tree_nilai.heading(col, text=col)
            self.tree_nilai.column(col, width=70)

        self.tree_nilai.column("Nama Siswa", width=150)
        self.tree_nilai.column("Mapel", width=150)
        self.tree_nilai.column("Ranking", width=60, anchor="center")

        self.tree_nilai.pack(fill="both", expand=True, pady=10)

    # ==========================================
    # FRAME 2: DATA MASTER (Siswa & Mapel)
    # ==========================================
    def setup_ui_master(self):
        frame_siswa = tk.LabelFrame(self.frame_master, text="Manajemen Data Siswa", padx=10, pady=10)
        frame_siswa.pack(fill="both", expand=True, padx=10, pady=5)

        self.var_nis_m = tk.StringVar()
        self.var_nama_m = tk.StringVar()
        self.var_kelas_m = tk.StringVar()

        tk.Label(frame_siswa, text="NIS").grid(row=0, column=0, sticky="w")
        tk.Entry(frame_siswa, textvariable=self.var_nis_m, width=15).grid(row=0, column=1, padx=5)
        tk.Label(frame_siswa, text="Nama Siswa").grid(row=0, column=2, sticky="w")
        tk.Entry(frame_siswa, textvariable=self.var_nama_m, width=25).grid(row=0, column=3, padx=5)
        tk.Label(frame_siswa, text="Kelas").grid(row=0, column=4, sticky="w")
        self.cb_kelas_m = ttk.Combobox(frame_siswa, textvariable=self.var_kelas_m, state="readonly", width=15)
        self.cb_kelas_m.grid(row=0, column=5, padx=5)

        tk.Button(frame_siswa, text="Tambah Siswa", bg="green", fg="white",
                  command=self.tambah_siswa).grid(row=0, column=6, padx=10)

        self.tree_siswa = ttk.Treeview(frame_siswa, columns=("NIS", "Nama", "Kelas"), show="headings", height=8)
        self.tree_siswa.heading("NIS", text="NIS")
        self.tree_siswa.heading("Nama", text="Nama Siswa")
        self.tree_siswa.heading("Kelas", text="Kelas")
        self.tree_siswa.column("Nama", width=250)
        self.tree_siswa.grid(row=1, column=0, columnspan=7, pady=10, sticky="nsew")

        tk.Button(frame_siswa, text="Hapus Siswa Terpilih", bg="red", fg="white",
                  command=self.hapus_siswa).grid(row=2, column=0, sticky="w")

        frame_mapel = tk.LabelFrame(self.frame_master, text="Manajemen Mata Pelajaran", padx=10, pady=10)
        frame_mapel.pack(fill="both", expand=True, padx=10, pady=5)

        self.var_mapel_m = tk.StringVar()
        tk.Label(frame_mapel, text="Nama Mapel").grid(row=0, column=0, sticky="w")
        tk.Entry(frame_mapel, textvariable=self.var_mapel_m, width=30).grid(row=0, column=1, padx=5)
        tk.Button(frame_mapel, text="Tambah Mapel", bg="green", fg="white",
                  command=self.tambah_mapel).grid(row=0, column=2, padx=10)

        self.tree_mapel = ttk.Treeview(frame_mapel, columns=("ID", "Mapel"), show="headings", height=5)
        self.tree_mapel.heading("ID", text="ID")
        self.tree_mapel.heading("Mapel", text="Nama Mata Pelajaran")
        self.tree_mapel.column("Mapel", width=300)
        self.tree_mapel.grid(row=1, column=0, columnspan=3, pady=10, sticky="nsew")

        tk.Button(frame_mapel, text="Hapus Mapel Terpilih", bg="red", fg="white",
                  command=self.hapus_mapel).grid(row=2, column=0, sticky="w")

    # ==========================================
    # FRAME 3: DASHBOARD GRAFIK
    # ==========================================
    def setup_ui_dashboard(self):
        self.frame_dash_top = tk.Frame(self.frame_dashboard)
        self.frame_dash_top.pack(fill="x", padx=10, pady=10)

        self.lbl_total_siswa = tk.Label(self.frame_dash_top, text="Total Siswa: 0", font=("Arial", 12, "bold"))
        self.lbl_total_siswa.pack(side="left", padx=20)

        self.lbl_rata_nilai = tk.Label(self.frame_dash_top, text="Rata-rata Nilai Keseluruhan: 0",
                                       font=("Arial", 12, "bold"))
        self.lbl_rata_nilai.pack(side="left", padx=20)

        self.frame_chart = tk.Frame(self.frame_dashboard)
        self.frame_chart.pack(fill="both", expand=True, padx=10, pady=10)

    def update_dashboard(self):
        db = koneksi_db()
        if not db: return
        cursor = db.cursor()

        cursor.execute("SELECT COUNT(*) FROM siswa")
        total_siswa = cursor.fetchone()[0]
        self.lbl_total_siswa.config(text=f"Total Siswa: {total_siswa}")

        cursor.execute("SELECT AVG(nilai_akhir) FROM nilai")
        rata_nilai = cursor.fetchone()[0]
        rata_nilai = rata_nilai if rata_nilai else 0
        self.lbl_rata_nilai.config(text=f"Rata-rata Nilai Keseluruhan: {rata_nilai:.2f}")

        cursor.execute("SELECT predikat, COUNT(*) FROM nilai GROUP BY predikat ORDER BY predikat")
        data_predikat = cursor.fetchall()
        db.close()

        labels = [row[0] for row in data_predikat]
        sizes = [row[1] for row in data_predikat]

        for widget in self.frame_chart.winfo_children():
            widget.destroy()

        if not labels:
            tk.Label(self.frame_chart, text="Belum ada data nilai untuk ditampilkan.",
                     font=("Arial", 12)).pack(pady=50)
            return

        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        colors = ['#2ecc71', '#3498db', '#f1c40f', '#e67e22', '#e74c3c']
        ax.bar(labels, sizes, color=colors[:len(labels)])
        ax.set_title("Distribusi Predikat Nilai Siswa")
        ax.set_xlabel("Predikat")
        ax.set_ylabel("Jumlah Siswa")

        canvas = FigureCanvasTkAgg(fig, master=self.frame_chart)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ==========================================
    # FUNGSI BACKUP & RESTORE
    # ==========================================
    def backup_db(self):
        waktu = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = filedialog.asksaveasfilename(
            defaultextension=".sql",
            filetypes=[("SQL Files", "*.sql")],
            initialfile=f"backup_nilai_{waktu}.sql"
        )
        if not file_path: return

        try:
            db = koneksi_db()
            cursor = db.cursor()

            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"-- Backup Database {DB_NAME}\n")
                f.write(f"-- Tanggal: {datetime.datetime.now()}\n\n")

                for table in tables:
                    cursor.execute(f"SHOW CREATE TABLE {table}")
                    create_table_sql = cursor.fetchone()[1]
                    f.write(f"DROP TABLE IF EXISTS {table};\n")
                    f.write(f"{create_table_sql};\n\n")

                    cursor.execute(f"SELECT * FROM {table}")
                    rows = cursor.fetchall()
                    if rows:
                        f.write(f"INSERT INTO {table} VALUES\n")
                        for i, row in enumerate(rows):
                            values = []
                            for val in row:
                                if isinstance(val, str):
                                    values.append(f"'{val}'")
                                elif val is None:
                                    values.append("NULL")
                                else:
                                    values.append(str(val))
                            f.write(f"({', '.join(values)})")
                            if i < len(rows) - 1:
                                f.write(",\n")
                            else:
                                f.write(";\n\n")
            db.close()
            messagebox.showinfo("Sukses", f"Database berhasil di-backup ke:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal backup: {e}")

    def restore_db(self):
        file_path = filedialog.askopenfilename(filetypes=[("SQL Files", "*.sql")])
        if not file_path: return

        if not messagebox.askyesno("Peringatan", "Restore akan menimpa data saat ini. Lanjutkan?"): return

        try:
            db = koneksi_db()
            cursor = db.cursor()

            with open(file_path, "r", encoding="utf-8") as f:
                sql_script = f.read()

            queries = sql_script.split(';')
            for query in queries:
                query = query.strip()
                if query:
                    cursor.execute(query)

            db.commit()
            db.close()
            messagebox.showinfo("Sukses", "Database berhasil di-restore!")
            self.show_nilai_frame()
            self.load_data_master()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal restore: {e}")

    # ==========================================
    # FUNGSI CRUD NILAI
    # ==========================================
    def load_combobox(self):
        db = koneksi_db()
        if db:
            cursor = db.cursor()
            cursor.execute("SELECT s.nis, s.nama_siswa, k.nama_kelas FROM siswa s LEFT JOIN kelas k ON s.id_kelas = k.id_kelas")
            self.cb_siswa['values'] = [f"{row[0]} - {row[1]} ({row[2]})" for row in cursor.fetchall()]
            cursor.execute("SELECT id_mapel, nama_mapel FROM mapel")
            self.cb_mapel['values'] = [f"{row[0]} - {row[1]}" for row in cursor.fetchall()]
            db.close()

    def simpan_nilai(self):
        if not self.var_nis.get() or not self.var_mapel.get() or not self.var_tugas.get() \
                or not self.var_praktik.get() or not self.var_ujian.get():
            messagebox.showwarning("Peringatan", "Semua field harus diisi!")
            return

        try:
            nis = self.var_nis.get().split(" - ")[0]
            id_mapel = self.var_mapel.get().split(" - ")[0]
            tugas = float(self.var_tugas.get())
            praktik = float(self.var_praktik.get())
            ujian = float(self.var_ujian.get())

            nilai_akhir = (tugas * 0.3) + (praktik * 0.3) + (ujian * 0.4)
            predikat = hitung_predikat(nilai_akhir)

            db = koneksi_db()
            cursor = db.cursor()
            cursor.execute("SELECT id_nilai FROM nilai WHERE nis=%s AND id_mapel=%s", (nis, id_mapel))
            data = cursor.fetchone()

            if data:
                sql = "UPDATE nilai SET nilai_tugas=%s, nilai_praktik=%s, nilai_ujian=%s, nilai_akhir=%s, predikat=%s WHERE id_nilai=%s"
                val = (tugas, praktik, ujian, nilai_akhir, predikat, data[0])
            else:
                sql = "INSERT INTO nilai (nis, id_mapel, nilai_tugas, nilai_praktik, nilai_ujian, nilai_akhir, predikat) VALUES (%s, %s, %s, %s, %s, %s, %s)"
                val = (nis, id_mapel, tugas, praktik, ujian, nilai_akhir, predikat)

            cursor.execute(sql, val)
            db.commit()
            db.close()

            messagebox.showinfo("Sukses", f"Nilai disimpan.\nNilai Akhir: {nilai_akhir:.2f}\nPredikat: {predikat}")
            self.load_data_nilai()
            self.var_tugas.set(""); self.var_praktik.set(""); self.var_ujian.set("")
        except ValueError:
            messagebox.showerror("Error", "Nilai harus berupa angka!")

    def load_data_nilai(self, *args):
        db = koneksi_db()
        if db:
            cursor = db.cursor()
            search = f"%{self.var_search.get()}%"

            query = """
            SELECT n.id_nilai, s.nis, s.nama_siswa, k.nama_kelas, m.nama_mapel,
                   n.nilai_tugas, n.nilai_praktik, n.nilai_ujian, n.nilai_akhir, n.predikat,
                   RANK() OVER (PARTITION BY k.nama_kelas, n.id_mapel ORDER BY n.nilai_akhir DESC) as ranking
            FROM nilai n
            JOIN siswa s ON n.nis = s.nis
            LEFT JOIN kelas k ON s.id_kelas = k.id_kelas
            JOIN mapel m ON n.id_mapel = m.id_mapel
            WHERE s.nis LIKE %s OR s.nama_siswa LIKE %s
            ORDER BY k.nama_kelas, m.nama_mapel, ranking ASC
            """
            cursor.execute(query, (search, search))
            rows = cursor.fetchall()

            self.tree_nilai.delete(*self.tree_nilai.get_children())
            for row in rows:
                formatted_row = list(row)
                for i in [5, 6, 7, 8]:
                    formatted_row[i] = f"{row[i]:.2f}"
                self.tree_nilai.insert("", "end", values=formatted_row)
            db.close()

    def hapus_nilai(self):
        selected = self.tree_nilai.selection()
        if not selected: return
        id_nilai = self.tree_nilai.item(selected[0])['values'][0]
        if messagebox.askyesno("Konfirmasi", "Yakin ingin menghapus nilai ini?"):
            db = koneksi_db()
            cursor = db.cursor()
            cursor.execute("DELETE FROM nilai WHERE id_nilai=%s", (id_nilai,))
            db.commit()
            db.close()
            self.load_data_nilai()

    # ==========================================
    # FUNGSI CETAK PDF
    # ==========================================
    def cetak_pdf(self):
        try:
            db = koneksi_db()
            cursor = db.cursor()
            query = """
            SELECT s.nis, s.nama_siswa, k.nama_kelas, m.nama_mapel,
                   n.nilai_akhir, n.predikat,
                   RANK() OVER (PARTITION BY k.nama_kelas, n.id_mapel ORDER BY n.nilai_akhir DESC) as ranking
            FROM nilai n
            JOIN siswa s ON n.nis = s.nis
            LEFT JOIN kelas k ON s.id_kelas = k.id_kelas
            JOIN mapel m ON n.id_mapel = m.id_mapel
            ORDER BY k.nama_kelas, m.nama_mapel, ranking ASC
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            db.close()

            if not rows:
                messagebox.showwarning("Peringatan", "Tidak ada data nilai untuk dicetak.")
                return

            # Minta user pilih lokasi simpan
            waktu = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                filetypes=[("PDF Files", "*.pdf")],
                initialfile=f"Laporan_Hasil_Belajar_{waktu}.pdf",
                title="Simpan Laporan PDF"
            )
            if not file_path:
                return

            pdf = FPDF(orientation='P', unit='mm', format='A4')
            pdf.add_page()

            pdf.set_font("Arial", 'B', 16)
            pdf.cell(0, 10, "LAPORAN HASIL BELAJAR SISWA", ln=True, align='C')
            pdf.set_font("Arial", size=10)
            pdf.cell(0, 10, f"Dicetak oleh: {self.username} ({self.role})", ln=True, align='C')
            pdf.ln(5)

            pdf.set_font("Arial", 'B', 10)
            pdf.set_fill_color(200, 220, 255)
            pdf.cell(15, 10, "Rank", border=1, align='C', fill=True)
            pdf.cell(20, 10, "NIS", border=1, align='C', fill=True)
            pdf.cell(50, 10, "Nama Siswa", border=1, align='C', fill=True)
            pdf.cell(25, 10, "Kelas", border=1, align='C', fill=True)
            pdf.cell(45, 10, "Mata Pelajaran", border=1, align='C', fill=True)
            pdf.cell(20, 10, "Nilai", border=1, align='C', fill=True)
            pdf.cell(15, 10, "Pred", border=1, align='C', fill=True, ln=True)

            pdf.set_font("Arial", size=10)
            for row in rows:
                pdf.cell(15, 8, str(row[6]), border=1, align='C')
                pdf.cell(20, 8, str(row[0]), border=1, align='C')
                pdf.cell(50, 8, str(row[1]), border=1)
                pdf.cell(25, 8, str(row[2]), border=1, align='C')
                pdf.cell(45, 8, str(row[3]), border=1)
                pdf.cell(20, 8, f"{row[4]:.2f}", border=1, align='C')
                pdf.cell(15, 8, str(row[5]), border=1, align='C', ln=True)

            pdf.output(file_path)
            buka_file(file_path)
            messagebox.showinfo("Sukses", f"Laporan PDF berhasil dibuat:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal mencetak PDF: {e}")

    # ==========================================
    # FUNGSI EKSPOR EXCEL (DIPERBAIKI)
    # ==========================================
    def ekspor_excel(self):
        try:
            # 1. Minta user memilih lokasi penyimpanan
            waktu = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")],
                initialfile=f"Laporan_Nilai_Siswa_{waktu}.xlsx",
                title="Simpan Laporan Excel"
            )
            if not file_path:
                return

            # 2. Ambil data dari database
            db = koneksi_db()
            if not db:
                return

            query = """
                SELECT s.nis, s.nama_siswa, k.nama_kelas, m.nama_mapel,
                       n.nilai_tugas, n.nilai_praktik, n.nilai_ujian,
                       n.nilai_akhir, n.predikat
                FROM nilai n
                JOIN siswa s ON n.nis = s.nis
                LEFT JOIN kelas k ON s.id_kelas = k.id_kelas
                JOIN mapel m ON n.id_mapel = m.id_mapel
                ORDER BY k.nama_kelas, m.nama_mapel, s.nama_siswa
            """
            cursor = db.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            db.close()

            if not rows:
                messagebox.showwarning("Peringatan", "Tidak ada data nilai untuk diekspor.")
                return

            # 3. Buat DataFrame & simpan ke Excel
            df = pd.DataFrame(rows, columns=columns)
            df.columns = [
                "NIS", "Nama Siswa", "Kelas", "Mata Pelajaran",
                "Nilai Tugas", "Nilai Praktik", "Nilai Ujian",
                "Nilai Akhir", "Predikat"
            ]

            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name="Laporan Nilai")

                # Auto-adjust lebar kolom
                worksheet = writer.sheets["Laporan Nilai"]
                for i, col in enumerate(df.columns):
                    max_len = max(
                        df[col].astype(str).map(len).max() if len(df) > 0 else 0,
                        len(col)
                    ) + 2
                    worksheet.column_dimensions[chr(65 + i)].width = max_len

            # 4. Buka file otomatis
            buka_file(file_path)

            messagebox.showinfo("Sukses", f"Data berhasil diekspor ke Excel:\n{file_path}")

        except ImportError:
            messagebox.showerror(
                "Error",
                "Modul 'openpyxl' belum terinstal.\n\n"
                "Jalankan perintah berikut di terminal:\n"
                "pip install openpyxl"
            )
        except Exception as e:
            messagebox.showerror("Error", f"Gagal mengekspor Excel:\n{e}")

    # ==========================================
    # FUNGSI DATA MASTER
    # ==========================================
    def load_data_master(self):
        db = koneksi_db()
        if db:
            cursor = db.cursor()
            cursor.execute("SELECT id_kelas, nama_kelas FROM kelas")
            self.cb_kelas_m['values'] = [f"{row[0]} - {row[1]}" for row in cursor.fetchall()]

            cursor.execute("SELECT s.nis, s.nama_siswa, k.nama_kelas FROM siswa s LEFT JOIN kelas k ON s.id_kelas=k.id_kelas")
            self.tree_siswa.delete(*self.tree_siswa.get_children())
            for row in cursor.fetchall():
                self.tree_siswa.insert("", "end", values=row)

            cursor.execute("SELECT id_mapel, nama_mapel FROM mapel")
            self.tree_mapel.delete(*self.tree_mapel.get_children())
            for row in cursor.fetchall():
                self.tree_mapel.insert("", "end", values=row)
            db.close()

    def tambah_siswa(self):
        if not self.var_nis_m.get() or not self.var_nama_m.get() or not self.var_kelas_m.get():
            messagebox.showwarning("Peringatan", "Lengkapi data siswa!")
            return
        try:
            id_kelas = self.var_kelas_m.get().split(" - ")[0]
            db = koneksi_db()
            cursor = db.cursor()
            cursor.execute("INSERT INTO siswa (nis, nama_siswa, id_kelas) VALUES (%s, %s, %s)",
                           (self.var_nis_m.get(), self.var_nama_m.get(), id_kelas))
            db.commit()
            db.close()
            messagebox.showinfo("Sukses", "Siswa ditambahkan.")
            self.load_data_master()
            self.var_nis_m.set(""); self.var_nama_m.set("")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def hapus_siswa(self):
        selected = self.tree_siswa.selection()
        if selected:
            nis = self.tree_siswa.item(selected[0])['values'][0]
            if messagebox.askyesno("Konfirmasi", "Hapus siswa ini? (Data nilai terkait juga akan terhapus)"):
                db = koneksi_db()
                cursor = db.cursor()
                cursor.execute("DELETE FROM siswa WHERE nis=%s", (nis,))
                db.commit()
                db.close()
                self.load_data_master()

    def tambah_mapel(self):
        if not self.var_mapel_m.get():
            messagebox.showwarning("Peringatan", "Nama mapel tidak boleh kosong!")
            return
        db = koneksi_db()
        cursor = db.cursor()
        cursor.execute("INSERT INTO mapel (nama_mapel) VALUES (%s)", (self.var_mapel_m.get(),))
        db.commit()
        db.close()
        self.load_data_master()
        self.var_mapel_m.set("")

    def hapus_mapel(self):
        selected = self.tree_mapel.selection()
        if selected:
            id_mapel = self.tree_mapel.item(selected[0])['values'][0]
            if messagebox.askyesno("Konfirmasi", "Hapus mapel ini?"):
                db = koneksi_db()
                cursor = db.cursor()
                cursor.execute("DELETE FROM mapel WHERE id_mapel=%s", (id_mapel,))
                db.commit()
                db.close()
                self.load_data_master()

# ==========================================
# MAIN PROGRAM
# ==========================================
if __name__ == "__main__":
    inisialisasi_database()

    root = tk.Tk()
    app = LoginWindow(root)
    root.mainloop()

import sys

# Paksa pengaturan encoding output standar, untuk mengatasi karakter aneh atau crash setelah pengemasan
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from mysql.connector.locales.eng import client_error
import mysql.connector.plugins.mysql_native_password