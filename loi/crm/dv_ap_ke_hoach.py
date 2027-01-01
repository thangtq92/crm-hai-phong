"""Ấn phẩm và Kế hoạch đi cùng nhau: đặt đơn thì có ngay một hạng mục trong Kế hoạch, đơn đi tới bước nào hạng mục theo tới đó, duyệt Đạt thì hạng mục xong và mở việc kế tiếp là đem ra dùng, đo, rút bài học.

Chiều đi: trạng thái chỉ đổi ở lượt của Trợ lý, dv_tc_chay.bao() gọi khop() sau mỗi lần đổi. Chiều về: đổi tên, người làm, hạn ở Kế hoạch thì dich_vu._ghi chép sang đơn.
Hạng mục có ap_id thì không gửi duyệt, duyệt bằng tay ở Kế hoạch: bản thật nằm trong đơn, duyệt ở đó mới thấy sản phẩm. Việc kế tiếp không có ap_id, làm như mọi hạng mục khác. Không tự đăng, không tự gửi gì ra ngoài."""
from . import core, dich_vu as V, dv_ht, dv_tc_chay as R
from .core import Loi, bay_gio, chen, cong_ngay, hom_nay, nhat_ky, one, rows, sua

# ap_id là cột thêm sau: chỉ mục phải ở CHI_MUC, đặt ở SCHEMA thì dữ liệu cũ chưa có cột và dự án không mở được
core.CHI_MUC += 'CREATE INDEX IF NOT EXISTS dvh_ap ON dv_hm(ap_id) WHERE ap_id IS NOT NULL;\n'
NHOM, HAN_DUNG = 'Ấn phẩm', 9  # ngày để đem ra dùng và có số đo đầu tiên
MUC = (('lam', 'Thợ làm bản đầu'), ('soi_so', 'Soát số liệu, nguồn'), ('soi_loi', 'Soát câu chữ, bảo mật'), ('chot', 'Chốt bản hoàn chỉnh'), ('duyet', 'Người có quyền duyệt'))
HOC = 'Ghi kết quả và bài học vào ô Gửi duyệt, lần đặt sau AI đọc lại'
# loại: (tên việc kế tiếp, các việc phải làm)
DUNG = {
    'anh': ('Đăng ảnh, đo kết quả', ('Xem lại chữ, logo trên ảnh', 'Đăng đúng kênh, đúng cỡ', 'Sau 7 ngày: ghi số người xem, nhắn tin', HOC)),
    'landing': ('Đưa trang lên, đo khách', ('Điền đủ chỗ cần xác nhận', 'Đưa trang lên tên miền, tự gửi thử form', 'Gắn link vào bài đăng, quảng cáo', 'Sau 7 ngày: ghi số người xem, số để lại tin', HOC)),
    'bao_cao': ('Gửi báo cáo, chốt việc cần làm', ('Gửi người cần đọc', 'Chốt ba việc phải làm, ai làm, hạn nào', HOC)),
    'slide': ('Trình bày, ghi phản hồi', ('Đọc thử một lượt, canh giờ', 'Trình bày', 'Ghi câu hỏi, phản hồi của người nghe', HOC)),
}


def _hm(db, ap):
    return one(db.execute('SELECT * FROM dv_hm WHERE ap_id=? AND bo=0', (ap,)))


def _muc(db, hm, ten):
    for t in ten:
        chen(db, 'dv_muc', dict(hm_id=hm, ten=t))


def _giai_doan(db):
    """Giai đoạn đang chạy hôm nay, không có thì để chưa xếp."""
    r = db.execute("SELECT id FROM dv_gd WHERE bo=0 AND tu<>'' AND tu<=? AND (den='' OR den>=?) ORDER BY thu_tu DESC LIMIT 1", (hom_nay(),) * 2).fetchone()
    return r and r[0]


def them(x, a, ten_loai):
    """Đơn vừa đặt -> mã hạng mục. a: dòng dv_ap đã có id."""
    nhat_ky(x.db, x.user['id'], 'Thêm hạng mục', a['ten'])
    return _tao(x.db, x.user['id'], a, ten_loai)


def _tao(db, uid, a, ten_loai):
    i = V._ghi(db, None, dict(ten=f"{ten_loai}: {a['ten']}"[:160], gd_id=_giai_doan(db), nhom=NHOM, mo_ta=a['de'], xong_khi='Có link sản phẩm, qua hai lượt soát và được duyệt Đạt', lam_id=a['phu_id'], tu=hom_nay(), han=a['han'], khach_duyet=0, ap_id=a['id'], boi=uid))
    _muc(db, i, [t for _, t in MUC])
    V.ghi_buoc(db, i, uid, 'Tạo hạng mục', 'Tự tạo khi đặt ấn phẩm')
    return i


def tha(db, ap):
    """Đơn bị bỏ khỏi xưởng mà hạng mục còn (đơn đã Đạt): hạng mục ở lại Kế hoạch như việc thường, thôi dẫn về đơn."""
    if h := _hm(db, ap):
        V._ghi(db, h['id'], dict(ap_id=None, ap_dat=0))


def doi(x, a, d, ten_loai):
    """Đơn vừa sửa tên, người đứng tên, hạn: hạng mục đổi theo, và vẫn theo luật giao việc của Kế hoạch."""
    db, uid = x.db, x.user['id']
    h = _hm(db, a['id'])
    if not h or h['tt'] == V.XONG:
        return
    m = {k2: v for k, k2 in (('ten', 'ten'), ('phu_id', 'lam_id'), ('han', 'han')) if k in d and (v := f'{ten_loai}: {d[k]}'[:160] if k == 'ten' else d[k]) != h[k2]}
    if not x.co('hm_giao'):
        if 'lam_id' in m and h['lam_id'] != uid and not (h['lam_id'] is None and m['lam_id'] == uid):  # việc đang trống người thì được tự nhận
            raise Loi('Việc này đã giao cho người khác. Nhờ người giao việc đổi người', 403)
        if 'han' in m and h['han'] and (not m['han'] or m['han'] > h['han']):
            raise Loi('Chỉ người có quyền giao việc mới lùi hoặc bỏ hạn được', 403)
    if m.get('lam_id') and m['lam_id'] in (h['duyet_id'], h['duyet2_id'], h['duyet3_id']):
        raise Loi('Người đứng tên phải khác người duyệt của hạng mục')
    if m:
        V._ghi(db, h['id'], m | (dv_ht.doi_han(h, m['han']) if 'han' in m else {}))
        V.ghi_buoc(db, h['id'], uid, 'Sửa', 'Đổi theo đơn ở Xưởng ấn phẩm')


def _tich(db, hm, bs, dat):
    """Tích từng bước theo tiến độ thật; vòng mới thì bỏ tích để thấy đang làm lại."""
    xong = {b['k'] for b in bs if b['tt'] == 'xong'} | ({'duyet'} if dat else set())
    for m in rows(db.execute('SELECT id,ten,xong FROM dv_muc WHERE hm_id=?', (hm,))):
        k = next((k for k, t in MUC if t == m['ten']), None)
        if k and bool(m['xong']) != (k in xong):
            sua(db, 'dv_muc', m['id'], dict(xong=bay_gio() if k in xong else '', xong_boi=None))


def khop(db, lid):
    """Lượt lid vừa đổi: đưa hạng mục của đơn về đúng bước. Lượt không thuộc đơn nào thì thôi."""
    a = one(db.execute('SELECT a.id,a.ten,a.loai,a.de,a.han,a.boi,a.link,a.luot_id,a.phu_id,l.tt,l.vong,l.duyet_id FROM dv_ap a JOIN dv_tc_luot l ON l.id=a.luot_id WHERE a.luot_id=?', (lid,)))
    if a and a['tt'] != 'huy' and not db.execute('SELECT 1 FROM dv_hm WHERE ap_id=?', (a['id'],)).fetchone():  # đơn đặt từ trước khi có phần này
        from .dv_ap import LOAI
        _tao(db, a['boi'], a, LOAI[a['loai']][0])
    h = a and _hm(db, a['id'])
    if not h or h['tt'] == V.XONG or h['ap_dat']:
        return
    bs, luc = R.cac_buoc(db, dict(id=lid, vong=a['vong'])), bay_gio()
    _tich(db, h['id'], bs, a['tt'] == 'dat')
    if a['tt'] == 'huy':
        V._ghi(db, h['id'], dict(bo=1))
        return V.ghi_buoc(db, h['id'], None, 'Bỏ hạng mục', 'Đơn ở Xưởng ấn phẩm đã hủy')
    if a['tt'] in ('cho_duyet', 'dat'):
        return _nop(db, a, h, luc)
    hong = next((b['loi'] for b in bs if b['tt'] == 'hong'), '') if a['tt'] == 'hong' else ''
    vuong = f'Đơn bị dừng: {hong or "một bước chưa làm xong"}'[:500] if a['tt'] == 'hong' else ''
    if h['tt'] == V.LAM and h['vuong'] == vuong:
        return
    d = dict(tt=V.LAM, vuong=vuong, vuong_luc=vuong and luc)
    if h['tt'] == V.HP:  # vừa bị trả lại
        d |= dict(tra=db.execute('SELECT gop_y FROM dv_tc_vong WHERE luot_id=? AND so=?', (lid, a['vong'])).fetchone()[0][:2000], **V.cap.VE_DAU)
        V.ghi_buoc(db, h['id'], a['duyet_id'], 'Trả lại ở Xưởng ấn phẩm', d['tra'])
    V._ghi(db, h['id'], d)


def _nop(db, a, h, luc):
    from .dv_ap_doc import link_cua
    lk = link_cua(db, [a])[a['id']]
    d, url = {}, lk[0]['url'] if lk else ''
    if h['tt'] == V.LAM:
        d = dict(tt=V.HP, lan=h['lan'] + 1, gui_luc=luc, tra='', vuong='', vuong_luc='', hoan='', **V.cap.VE_DAU, **({'link': url} if url else {}))
        V.dv_ket_qua.luu(db, h['id'], d['lan'], None, [dict(loai='link', nd=r['url'], ten=r['ten'][:80]) for r in lk[:10]])
        V.ghi_buoc(db, h['id'], None, 'Xưởng ấn phẩm nộp bản chốt', 'Đã qua hai lượt soát, chờ người duyệt', url)
    if a['tt'] == 'dat':
        if not _du_duyet(db, h, a['duyet_id']):
            d |= dict(tt=V.HP, ap_dat=1)
        elif h['khach_duyet']:
            d |= dict(tt=V.KHACH, ap_dat=1, duyet_luc=luc, **dv_ht.sang_khach(h, {}))
        else:
            d |= dict(tt=V.XONG, duyet_luc=luc, xong_luc=luc)
    if d:
        V._ghi(db, h['id'], d)
    if d.get('ap_dat'):
        cho = 'khách duyệt' if d['tt'] == V.KHACH else 'người duyệt của hạng mục'
        V.ghi_buoc(db, h['id'], a['duyet_id'], 'Duyệt Đạt ở Xưởng ấn phẩm', f'Hạng mục còn chờ {cho}, duyệt tiếp ở Kế hoạch', url)
    elif a['tt'] == 'dat':
        V.dv_ket_qua.duyet(db, h['id'])
        V.ghi_buoc(db, h['id'], a['duyet_id'], 'Duyệt Đạt ở Xưởng ấn phẩm', '', url)
        _ke_tiep(db, a, h, url)


def _du_duyet(db, h, uid):
    """Người duyệt đơn có đủ quyền khép luôn hạng mục không. Chặt hơn Kế hoạch một nấc ở chỗ có người được chỉ định: không tự duyệt phần mình khi còn người khác, đúng người được chỉ định, không bỏ cấp."""
    duyet, nhom = V.nguoi_duyet(db), V.cl.nhom(h)
    return (uid not in nhom or not duyet - nhom) and not V.cap.nhieu(h) and (h['duyet_id'] in (None, uid) or h['duyet_id'] not in duyet)


def _sau_xong(db, h):
    """Hạng mục được duyệt nốt ở Kế hoạch: mở việc đem ra dùng như khi duyệt thẳng ở đơn. Mở lại rồi xong lần nữa thì không mở thêm."""
    a = h['ap_id'] and one(db.execute('SELECT a.*,l.duyet_id FROM dv_ap a JOIN dv_tc_luot l ON l.id=a.luot_id WHERE a.id=?', (h['ap_id'],)))
    if a and not db.execute('SELECT 1 FROM dv_hm WHERE truoc_id=? AND nhom=?', (h['id'], NHOM)).fetchone():
        _ke_tiep(db, a, h, h['link'])


V.SAU_XONG.append(_sau_xong)


def _ke_tiep(db, a, h, url):
    """Đạt rồi thì mở việc đem ra dùng. Người bấm đăng, gửi vẫn là người thật."""
    ten, viec = DUNG[a['loai']]
    i = V._ghi(db, None, dict(ten=f"{ten}: {a['ten']}"[:160], gd_id=h['gd_id'], nhom=NHOM, mo_ta=f"Ấn phẩm đã được duyệt Đạt. Mở đơn: Xưởng ấn phẩm, mã {a['id']}.", xong_khi='Đã đem ra dùng, có số đo và một bài học', link=url, lam_id=h['lam_id'], tu=hom_nay(), han=cong_ngay(hom_nay(), HAN_DUNG), khach_duyet=0, truoc_id=h['id'], boi=a['duyet_id']))
    _muc(db, i, viec)
    V.ghi_buoc(db, i, None, 'Tạo hạng mục', 'Tự tạo khi ấn phẩm được duyệt Đạt')


R.SAU_DOI.append(khop)


# ---------- Bài học cho lần sau ----------
def tra_lai(db, loai, dk, a, n=5):
    """Lý do trả lại gần nhất của loại này, trong các đơn người hỏi được xem."""
    return [r[0].strip() for r in db.execute(f"SELECT v.gop_y FROM dv_tc_vong v JOIN dv_ap a ON a.luot_id=v.luot_id WHERE a.loai=? AND v.so>1 AND v.gop_y<>'' AND {dk} ORDER BY v.luot_id DESC,v.so DESC LIMIT ?", (loai, *a, n))]


def bai_hoc(db, loai, dk, a, n=5):
    """Kết quả, bài học người dùng ghi khi xong việc đem ra dùng."""
    return [r[0].strip() for r in db.execute(f"SELECT b.nd FROM dv_buoc b JOIN dv_hm h ON h.id=b.hm_id AND h.bo=0 JOIN dv_hm g ON g.id=h.truoc_id JOIN dv_ap a ON a.id=g.ap_id WHERE a.loai=? AND b.viec=? AND b.nd<>'' AND {dk} ORDER BY b.id DESC LIMIT ?", (loai, V.BUOC['gui'][1], *a, n))]


def da_dat(db, loai, dk, a, n=3):
    """Phiếu của các đơn đạt gần nhất: lời người dùng đã sửa và chịu dùng. -> [(tên, đề bài)]"""
    return [(r[0], r[1]) for r in db.execute(f"SELECT a.ten,a.de FROM dv_ap a JOIN dv_tc_luot l ON l.id=a.luot_id WHERE a.loai=? AND l.tt='dat' AND {dk} ORDER BY a.id DESC LIMIT ?", (loai, *a, n))]
