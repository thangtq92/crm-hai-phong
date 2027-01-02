"""Lần gần nhất Claude từ chối khóa hoặc tài khoản của AI trò chuyện, để màn Kết nối và khóa không ghi Đang chạy khi AI đã ngừng trả lời.

Một dòng trong bảng rieng, chỉ có giờ và câu lỗi của CRM, không có khóa. Gắn với lúc dán khóa nên dán khóa mới là hết."""
import json
import logging
import sqlite3

from .nen import bay_gio, db, ghi, one

O = 'ai_noi_hong'


def nho(ly, khoa_luc=''):
    """ly '' là khóa vừa dùng được. Ghi không được thì thôi, câu trả lời vẫn phải đi tiếp."""
    try:
        if not ly and not one(db().execute('SELECT 1 FROM rieng WHERE khoa=?', (O,))):
            return
        with ghi() as d:
            if ly:
                d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (O, json.dumps({'luc': bay_gio(), 'ly': ly, 'khoa_luc': khoa_luc}, ensure_ascii=False)))
            else:
                d.execute('DELETE FROM rieng WHERE khoa=?', (O,))
    except sqlite3.Error:
        logging.warning('Không ghi được tình trạng khóa AI trò chuyện', exc_info=True)


def doc(khoa_luc):
    r = one(db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (O,)))
    h = json.loads(r['gia_tri']) if r else {}
    return h['ly'] if h and h['khoa_luc'] == khoa_luc else ''
