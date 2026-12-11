
import sqlite3
from datetime import datetime

DB_PATH = "/home/pi/AIoT/antoan_laodong.db"

def tao_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lich_su_vi_pham (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thoi_gian TEXT NOT NULL,
            loai_vi_pham TEXT NOT NULL,
            trang_thai TEXT NOT NULL,
            anh_minh_chung TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("Da khoi tao database thanh cong!")


def luu_vi_pham(loai_vi_pham, trang_thai, anh_minh_chung=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    thoi_gian = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    cursor.execute("""
        INSERT INTO lich_su_vi_pham
        (thoi_gian, loai_vi_pham, trang_thai, anh_minh_chung)
        VALUES (?, ?, ?, ?)
    """, (
        thoi_gian,
        loai_vi_pham,
        trang_thai,
        anh_minh_chung
    ))

    conn.commit()
    conn.close()


if __name__ == "__main__":
    tao_database()
