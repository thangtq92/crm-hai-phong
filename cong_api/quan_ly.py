"""Lệnh trên máy chủ để cấp, thu khóa đối tác: python -m cong_api.quan_ly <lệnh>. Không có đường quản trị qua mạng. Khóa chỉ in ra một lần."""
import argparse
import os
import re
import secrets
import sqlite3
import sys

from . import cau_hinh, khoa as K
from .crm import Crm
from .kho import Kho, bay_gio
from .loi_api import LoiApi


class Dung(Exception):
    pass


def _doi_tac(kho, ma):
    d = kho.mot('SELECT * FROM doi_tac WHERE ma=?', ma)
    if not d:
        raise Dung('Không có đối tác này. Xem mã bằng lệnh ds')
    return d


def _cap(c, ma):
    k, chuoi, bam = K.tao()
    c.execute('INSERT INTO khoa(ma,doi_tac,bam,tao) VALUES(?,?,?,?)', (k, ma, bam, bay_gio()))
    return f'Khóa mới, chỉ hiện lần này, gửi cho đối tác qua kênh riêng:\n{chuoi}'


def them(ch, kho, a):
    ten = ' '.join(a.ten.split())
    if not 2 <= len(ten) <= 60 or not ten.isprintable():
        raise Dung('Tên đối tác từ 2 tới 60 chữ')
    if not re.fullmatch(r'[a-z][a-z0-9-]{1,30}', a.du_an):
        raise Dung('Mã dự án chưa đúng')
    try:
        Crm(ch.crm, ch.khoa).goi('du-an', {'ma': a.du_an})
    except LoiApi as e:
        raise Dung('Không có dự án bán hàng này, hoặc CRM chưa mở cửa cho cổng' if e.ma == 404 else 'CRM chưa trả lời nên chưa khai được') from None
    ma = secrets.token_hex(6)
    with kho.ghi() as c:
        c.execute('INSERT INTO doi_tac(ma,ten,du_an,tran_phut,tran_ngay,tao) VALUES(?,?,?,?,?,?)', (ma, ten, a.du_an, a.tran_phut, a.tran_ngay, bay_gio()))
        return f'Đã thêm đối tác {ma}, gắn dự án {a.du_an}\n' + _cap(c, ma)


def khoa_moi(ch, kho, a):
    d = _doi_tac(kho, a.ma)
    with kho.ghi() as c:
        if a.giu_cu_gio:
            het = bay_gio(a.giu_cu_gio)
            c.execute("UPDATE khoa SET het=? WHERE doi_tac=? AND bo='' AND (het='' OR het>?)", (het, d['ma'], het))
        else:
            c.execute("UPDATE khoa SET bo=? WHERE doi_tac=? AND bo=''", (bay_gio(), d['ma']))
        return _cap(c, d['ma'])


def thu_hoi(ch, kho, a):
    with kho.ghi() as c:
        if not c.execute("UPDATE khoa SET bo=? WHERE ma=? AND bo=''", (bay_gio(), a.ma)).rowcount:
            raise Dung('Không có khóa này, hoặc đã thu rồi')
    return 'Đã thu khóa, có hiệu lực ngay'


def _bat(so):
    def lam(ch, kho, a):
        d = _doi_tac(kho, a.ma)
        with kho.ghi() as c:
            c.execute('UPDATE doi_tac SET bat=? WHERE ma=?', (so, d['ma']))
        return 'Đã bật đối tác' if so else 'Đã tắt đối tác, mọi khóa ngừng ngay'
    return lam


def webhook(ch, kho, a):
    d = _doi_tac(kho, a.ma)
    if not ch.webhook:
        raise Dung('Chưa đặt HP_CONG_API_WEBHOOK nên chưa dùng được webhook')
    with kho.ghi() as c:
        c.execute('UPDATE doi_tac SET webhook=1,webhook_lan=webhook_lan+1 WHERE ma=?', (d['ma'],))
        lan = c.execute('SELECT webhook_lan FROM doi_tac WHERE ma=?', (d['ma'],)).fetchone()[0]
    return 'Đã bật webhook. Mã bí mật mới, mã cũ hết dùng:\n' + K.bi_mat_webhook(ch.webhook, d['ma'], lan)


def webhook_tat(ch, kho, a):
    d = _doi_tac(kho, a.ma)
    with kho.ghi() as c:
        c.execute('UPDATE doi_tac SET webhook=0 WHERE ma=?', (d['ma'],))
    return 'Đã tắt webhook'


def sao_luu(ch, kho, a):
    if not os.path.isabs(a.ma) or not os.path.isdir(a.ma):
        raise Dung('Ghi đường dẫn đầy đủ tới một thư mục đã có')
    dich = os.path.join(a.ma, f"cong-api-{bay_gio().replace(':', '')}.db")
    try:
        kho.sao_luu(dich)
    except (OSError, sqlite3.Error):
        raise Dung('Không ghi được bản sao lưu') from None
    return f'Đã sao lưu: {dich}'


def ds(ch, kho, a):
    nay, khoa = bay_gio(), {}
    tu_choi = {r['doi_tac']: r['n'] for r in kho.nhieu("SELECT doi_tac,COUNT(*) n FROM luot WHERE ly_do<>'' GROUP BY doi_tac")}
    for k in kho.nhieu('SELECT * FROM khoa ORDER BY tao LIMIT 5000'):
        tt = 'đã thu' if k['bo'] else 'hết hạn' if k['het'] and k['het'] <= nay else f"tới {k['het']}" if k['het'] else 'đang dùng'
        khoa.setdefault(k['doi_tac'], []).append(f"    khóa {k['ma']}: {tt}")
    dong = []
    for d in kho.nhieu('SELECT * FROM doi_tac ORDER BY tao LIMIT 500'):
        dong += [f"{d['ma']}  {'bật' if d['bat'] else 'TẮT'}  {d['du_an']}  {d['ten']}  {d['tran_phut']}/phút, {d['tran_ngay']}/ngày{', webhook' if d['webhook'] else ''}, {tu_choi.get(d['ma'], 0)} số đã từ chối liên hệ nên không vào CRM", *khoa.get(d['ma'], [])]
    return '\n'.join(dong) or 'Chưa có đối tác nào'


def _so(lon):
    def doc(v):
        if not v.isdecimal() or not 1 <= int(v) <= lon:
            raise argparse.ArgumentTypeError(f'ghi số từ 1 tới {lon}')
        return int(v)
    return doc


def main(ts=None):
    p = argparse.ArgumentParser(prog='python -m cong_api.quan_ly', description=__doc__)
    s = p.add_subparsers(dest='lenh', required=True)
    t = s.add_parser('them')
    t.add_argument('--ten', required=True)
    t.add_argument('--du-an', dest='du_an', required=True)
    t.add_argument('--tran-phut', dest='tran_phut', type=_so(600), default=60)
    t.add_argument('--tran-ngay', dest='tran_ngay', type=_so(20_000), default=500)
    t.set_defaults(ham=them)
    for ten, ham in (('khoa-moi', khoa_moi), ('thu-hoi', thu_hoi), ('tat', _bat(0)), ('bat', _bat(1)), ('webhook', webhook), ('webhook-tat', webhook_tat), ('sao-luu', sao_luu)):
        q = s.add_parser(ten)
        q.add_argument('ma')
        q.set_defaults(ham=ham)
        if ten == 'khoa-moi':
            q.add_argument('--giu-cu-gio', dest='giu_cu_gio', type=_so(720), default=0)
    s.add_parser('ds').set_defaults(ham=ds)
    a = p.parse_args(ts)
    try:
        ch = cau_hinh.doc()
        print(a.ham(ch, Kho(ch.du_lieu), a))
        return 0
    except (Dung, cau_hinh.SaiCauHinh) as e:
        print('Chưa làm được:', e)
        return 2


if __name__ == '__main__':
    sys.exit(main())
