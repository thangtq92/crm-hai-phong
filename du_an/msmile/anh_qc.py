"""Ảnh cho mã hàng mà danh mục và POS Cake chưa có ảnh: lấy từ mẫu quảng cáo chi nhiều nhất của mã đó trên Facebook, cất vào kho ảnh của dự án.
Chỉ để nhận ra mã ở các màn quảng cáo, không ghi vào danh mục sản phẩm vì ảnh quảng cáo có thể chụp nhiều mẫu."""
import logging
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from crm import api_anh, core
from crm.core import Loi, bay_gio, cong_ngay, hom_nay
from crm.nguon import facebook as fb, pancake as pc

COT = 'creative.thumbnail_width(480).thumbnail_height(480){thumbnail_url,image_url}'
NANG, MOI_LUOT, GAN = 8_000_000, 15, 14  # cỡ ảnh lớn nhất, số mã mỗi lượt, số ngày gần đây để chọn mẫu quảng cáo


def _tai(url):
    """Chỉ tải từ máy chủ ảnh của Facebook qua https, không gửi khóa kèm theo. Trả mã ảnh, '' nếu không được."""
    u = urlsplit(url)
    if not (u.scheme == 'https' and not u.username and u.port in (None, 443) and (u.hostname or '').endswith('.fbcdn.net') or url.startswith(fb.goc() + '/') and fb.goc().startswith('http://127.0.0.1')):
        return ''
    with fb._mo.tho.open(urllib.request.Request(url, headers={'User-Agent': 'CRM'}), timeout=15) as r:
        return api_anh.ghi_anh(api_anh.thu_muc(), r.read(NANG + 1), '', 'fb', 5000, NANG)


def nhieu(goi, ids, cot):
    """Hỏi nhiều ID một lần. Một ID hỏng làm hỏng cả lần hỏi, nên khi đó hỏi từng ID."""
    try:
        return goi.get('/', ids=','.join(ids), fields=cot)
    except fb.LoiFacebook as e:
        if e.tam or e.khoa and e.loai == 'het_han' or len(ids) == 1:
            raise
    kq = {}
    for i in ids:
        try:
            kq[i] = goi.get('/' + i, fields=cot)
        except fb.LoiFacebook as e:
            if e.tam:
                raise
    return kq


def da_co(db, ids):
    """{quảng cáo: ảnh} đã có trong kho. Hôm nay hỏi rồi mà không có ảnh thì cũng tính là đã có, để khỏi hỏi lại."""
    return {r['qc_id']: r['anh'] for r in db.execute(f"SELECT * FROM fb_mau WHERE qc_id IN({','.join('?' * len(ids))})", ids)
            if os.path.isfile(os.path.join(api_anh.thu_muc(), r['anh'] or '-')) or not r['anh'] and r['luc'][:10] == hom_nay()}


def tai_mau(d, ids):
    """Tải ảnh mẫu từ câu trả lời của Facebook về kho. Gọi khi không giữ khóa ghi."""
    def lay1(i):
        m = (d.get(i) or {}).get('creative') or {}
        for k in ('thumbnail_url', 'image_url'):
            try:
                if m.get(k) and (a := _tai(str(m[k]))):
                    return i, a
            except (Loi, OSError, ValueError) as e:
                logging.warning('Ảnh mẫu quảng cáo: một bài chưa tải được (%s)', type(e).__name__)
        return i, ''
    with ThreadPoolExecutor(6) as p:
        return dict(p.map(lay1, [i for i in ids if isinstance(d.get(i), dict)]))


def ghi_mau(db, moi):
    db.executemany('INSERT OR REPLACE INTO fb_mau VALUES(?,?,?)', [(i, a, bay_gio()) for i, a in moi.items()])


def lay(goi):
    """Tìm và tải ảnh cho các mã còn thiếu. Không được thì hôm sau thử lại."""
    with core.doc() as db:
        nho = {r['ma']: r for r in db.execute('SELECT * FROM fb_anh')}
        qc = {}
        for r in db.execute("""SELECT c.ma, n.qc_id FROM fb_qc_ngay n JOIN fb_camp c ON c.id=n.camp_id LEFT JOIN san_pham s ON s.ma=c.ma
                WHERE n.nguon='fb' AND n.ngay>=? AND c.ma<>'' AND COALESCE(s.anh,'') IN('','[]') GROUP BY c.ma, n.qc_id ORDER BY SUM(n.chi) DESC""", (cong_ngay(hom_nay(), -GAN),)):
            m = nho.get(r['ma'])
            if r['qc_id'].isdigit() and not (m and (m['anh'] and os.path.isfile(os.path.join(api_anh.thu_muc(), m['anh'])) or not m['anh'] and m['luc'][:10] == hom_nay())):
                qc.setdefault(r['ma'], []).append(r['qc_id'])
    for ma, ds in list(qc.items())[:MOI_LUOT]:
        anh = ''
        try:
            d = goi.get('/', ids=','.join(ds[:3]), fields=COT)
            for i in ds[:3]:
                m = (d.get(i) or {}).get('creative') or {}
                anh = next((a for a in (_tai(str(m[k])) for k in ('thumbnail_url', 'image_url') if m.get(k)) if a), '')
                if anh:
                    break
        except fb.LoiFacebook as e:
            if e.khoa or e.tam:
                return
        except (Loi, OSError, ValueError) as e:
            logging.warning('Ảnh quảng cáo: một mã chưa tải được (%s)', type(e).__name__)
        with pc._ghi() as db:
            db.execute('INSERT OR REPLACE INTO fb_anh VALUES(?,?,?)', (ma, anh, bay_gio()))


def cua_ma(db):
    """{mã: ảnh} cho mã mà danh mục chưa có ảnh."""
    return {r[0]: r[1] for r in db.execute("SELECT f.ma, f.anh FROM fb_anh f LEFT JOIN san_pham s ON s.ma=f.ma WHERE f.anh<>'' AND COALESCE(s.anh,'') IN('','[]')")}
