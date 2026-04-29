import sqlite3
import pandas as pd

DB_NAME = "absensi.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS absensi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT,
        nip TEXT,
        tanggal TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()


def is_data_exist(bulan, tahun):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
    SELECT COUNT(*) FROM absensi
    WHERE strftime('%m', tanggal)=?
    AND strftime('%Y', tanggal)=?
    """, (f"{bulan:02d}", str(tahun)))

    count = c.fetchone()[0]
    conn.close()

    return count > 0


def save_initial(tabel, bulan, tahun):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    tanggal_cols = [c for c in tabel.columns if c.isdigit()]

    for _, row in tabel.iterrows():
        for t in tanggal_cols:
            tanggal = f"{tahun}-{bulan:02d}-{int(t):02d}"
            c.execute("""
            INSERT INTO absensi (nama, nip, tanggal, status)
            VALUES (?, ?, ?, ?)
            """, (row["Nama"], str(row["NIP"]), tanggal, row[t]))

    conn.commit()
    conn.close()


def update_status(nama, tanggal, status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
    UPDATE absensi
    SET status=?
    WHERE nama=? AND tanggal=?
    """, (status, nama, tanggal))

    conn.commit()
    conn.close()


def load_to_table(bulan, tahun):
    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql(f"""
    SELECT * FROM absensi
    WHERE strftime('%m', tanggal)='{bulan:02d}'
    AND strftime('%Y', tanggal)='{tahun}'
    """, conn)

    conn.close()

    if df.empty:
        return None

    df['tanggal'] = pd.to_datetime(df['tanggal'])

    pivot = df.pivot_table(
        index=["nip", "nama"],
        columns=df['tanggal'].dt.day,
        values="status",
        aggfunc="first"
    ).fillna("")

    pivot = pivot.reset_index()
    pivot.columns = ["NIP", "Nama"] + [str(c) for c in pivot.columns[2:]]

    cols = [c for c in pivot.columns if c.isdigit()]
    pivot["Total Hadir"] = pivot[cols].apply(
        lambda x: sum(v in ["H","DL"] for v in x), axis=1
    )

    pivot.insert(0, "No", range(1, len(pivot)+1))

    return pivot