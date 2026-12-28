"""Hợp đồng, phối hợp hai bên, nguồn lực, skill, hồ sơ dự án, chỉ số các kỳ cho /mau-dv/. Chạy sau viec_dv.py (xếp theo tên tệp). Lấy bộ dữ liệu mẫu của lõi, bỏ chữ (mẫu)."""
import json
import os
import sqlite3
import subprocess
import sys

BANG = ('dv_hd', 'dv_dt', 'dv_hm', 'dv_yc', 'dv_ag', 'dv_sk', 'dv_goi', 'dv_kenh', 'dv_dich')


def gieo(du_lieu):
    kho, db = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), os.path.join(du_lieu, 'mau-dv', 'crm.db')
    ma = ("import sys; sys.path.insert(0, sys.argv[1]); from crm import core, mau_dich_vu as M; c = core.mo_db(core.DB_PATH)\n"
          "ql = c.execute(\"SELECT id FROM users WHERE role='pho_ql' ORDER BY id\").fetchone()[0]; nv = [r[0] for r in c.execute(\"SELECT id FROM users WHERE role='nv' ORDER BY id\")]\n"
          "for m in M.HOP_TAC: m.tao(c, ql, nv)\n"
          "c.commit(); c.close()")
    subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, os.path.join(kho, 'loi')],
                   env={**os.environ, 'CRM_DU_AN': os.path.join(os.path.dirname(du_lieu), 'du_an', 'mau-dv'), 'CRM_DB': db}, check=True)
    c = sqlite3.connect(db, timeout=20)
    for b in BANG:
        c.execute(f"UPDATE {b} SET ten=REPLACE(ten,' (mẫu)','')")
    c.execute("UPDATE dv_ag SET dau_moi=REPLACE(dau_moi,' (mẫu)','')")
    # Cổng đối tác: người phía khách không còn là người mẫu thì mới mời được, và có hợp đồng đã chia để xem như khách
    c.execute('UPDATE dv_dt SET mau=0')
    c.execute('UPDATE dv_hd SET chia=1 WHERE tt=1')
    c.execute("UPDATE dv_hm SET link='https://vidu.vn/bo-cuc-lien-he',mo_ta='Bố cục trang liên hệ: bản đồ, biểu mẫu và ba số điện thoại' WHERE ten='Duyệt bố cục trang liên hệ'")
    c.commit()
    c.close()
    t = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'), timeout=20)
    r = t.execute("SELECT * FROM rieng WHERE khoa='cai_dat_ht'").fetchone()
    t.execute("INSERT OR REPLACE INTO rieng VALUES('cai_dat_ht',?)", (json.dumps({**(json.loads(r[1]) if r else {}), 'cong_dt': 1}, ensure_ascii=False),))
    t.commit()
    t.close()
