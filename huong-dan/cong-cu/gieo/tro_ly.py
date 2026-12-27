"""Bật Trợ lý Văn phòng cho cả công ty mẫu, để chụp ô Trợ lý và hộp Hỏi cách dùng."""
import json
import os
import sqlite3


def gieo(dl):
    c = sqlite3.connect(os.path.join(dl, 'trung-tam', 'crm.db'), timeout=30)
    c.execute('INSERT OR REPLACE INTO rieng(khoa,gia_tri) VALUES(?,?)', ('tro_ly', json.dumps({'cty': True, 'du_an': {}, 'thu': []})))
    c.commit()
    c.close()
