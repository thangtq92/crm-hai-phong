"""Sức khỏe dự án Dịch vụ cho màn Tổng quan và phần marketing của báo cáo tuần. Chỉ đọc, gom từ hạng mục, bài, chỉ số, chiến dịch, rủi ro. Mỗi phần có mức la|cam|do|xam và một câu nói rõ vì sao."""
import datetime as dt

from . import dich_vu, dv_bai, dv_cd, dv_kpi, dv_mkt as M, dv_rr
from .core import cong_ngay, hom_nay, one, rows

CHAM_DO = .3       # quá 30% hạng mục tới hạn chưa xong thì tiến độ là đỏ
TRE_DO = .2        # quá 20% việc đang mở bị trễ là đỏ
CHUA_GIAO_DO = .5  # từ nửa số việc đang mở chưa có người làm là đỏ
CHO_CAM, CHO_DO = 3, 7  # ngày chờ duyệt


def _phan(khoa, ten, muc, so, ly_do, href):
    return dict(khoa=khoa, ten=ten, muc=muc, so=so, ly_do=ly_do, href=href)


def _ke_hoach(t):
    mo, cham = t['tong'] - t['xong'], t['den_han'] - t['den_han_xong']
    kh, that = dich_vu.phan_tram(t['den_han'], t['tong']), dich_vu.phan_tram(t['xong'], t['tong'])
    yield _phan('tien_do', 'Tiến độ', 'xam' if not t['den_han'] else 'la' if not cham else 'do' if cham / t['den_han'] > CHAM_DO else 'cam', f'{that}%',
                f"Kế hoạch tới hôm nay {kh}%. " + (f"Phải xong {t['den_han']} hạng mục, còn thiếu {cham}" if cham else 'Đúng kế hoạch' if t['den_han'] else 'Chưa có hạng mục nào tới hạn'), '#ke-hoach')
    yield _phan('tre', 'Trễ hạn', 'la' if not t['tre'] else 'do' if t['tre'] / max(mo, 1) > TRE_DO else 'cam', t['tre'], f"{t['tre']} trên {mo} việc đang mở" if t['tre'] else 'Không có việc trễ', '#ke-hoach?tt=tre')
    if mo:
        g = t['chua_giao']
        yield _phan('nguoi', 'Người làm', 'la' if not g else 'do' if g / mo >= CHUA_GIAO_DO else 'cam', f'{mo - g}/{mo}', f'{g} hạng mục chưa có người làm' if g else 'Việc nào cũng có người làm', '#ke-hoach?tt=mo&lam=chua' if g else '#doi-ngu')


def _cho_duyet(db):
    lau = cong_ngay(hom_nay(), -CHO_CAM)
    r = one(db.execute("""SELECT COUNT(*) so, COALESCE(SUM(luc<?),0) lau, MIN(luc) cu FROM (SELECT gui_luc luc FROM dv_hm WHERE bo=0 AND tt=1 UNION ALL SELECT duyet_luc FROM dv_hm WHERE bo=0 AND tt=2 UNION ALL SELECT gui_luc FROM dv_bai WHERE bo=0 AND tt=3)""", (lau,)))
    ngay = (dt.date.today() - dt.date.fromisoformat(r['cu'][:10])).days if r['cu'] else 0
    return _phan('cho', 'Chờ duyệt', 'la' if not r['lau'] else 'do' if ngay > CHO_DO else 'cam', r['so'], f"{r['lau']} mục chờ quá {CHO_CAM} ngày, lâu nhất {ngay} ngày" if r['lau'] else 'Không có gì chờ lâu' if r['so'] else 'Không có gì chờ duyệt', '#cho-duyet')


def _rui_ro(db):
    r = one(db.execute(f"SELECT COUNT(*) mo, COALESCE(SUM({dv_rr.DIEM}>=?),0) cao, COALESCE(SUM({dv_rr.DIEM}>=? AND (r.loai='vd' OR r.han<>'' AND r.han<?)),0) nang FROM dv_rr r WHERE r.bo=0 AND r.tt<2", (dv_rr.CAO, dv_rr.CAO, hom_nay())))
    return _phan('rui_ro', 'Rủi ro, vấn đề', 'xam' if not r['mo'] else 'do' if r['nang'] else 'cam' if r['cao'] else 'la', r['mo'],
                 'Chưa ghi rủi ro nào' if not r['mo'] else f"{r['cao']} mục mức cao" + (f", {r['nang']} đã xảy ra hoặc quá hạn xử lý" if r['nang'] else '') if r['cao'] else 'Không có mục nào mức cao', '#rui-ro?tt=cao' if r['cao'] else '#rui-ro')


def _kpi(ds):
    do = [k for k in ds if k['muc_do'] != 'xam']
    kem, n = [k for k in do if k['muc_do'] == 'do'], sum(k['muc_do'] == 'la' for k in do)
    return _phan('kpi', 'Chỉ số tháng', 'xam' if not do else 'do' if len(kem) * 2 >= len(do) else 'la' if n == len(do) else 'cam', f'{n}/{len(do)}' if do else '–',
                 (f'Chậm: {", ".join(k["ten"] for k in kem[:2])}' + (f' và {len(kem) - 2} chỉ số khác' if len(kem) > 2 else '') if kem else 'Đúng tiến độ' if n == len(do) else 'Có chỉ số hơi chậm') if do else 'Chưa đặt mục tiêu hoặc chưa có kết quả' if ds else 'Chưa có chỉ số nào', '#kpi')


def _cd(ds):
    chay = [c for c in ds if c['tt'] == dv_cd.CHAY]
    xau = [c for c in chay if c['muc_do'] in ('do', 'cam')]
    return _phan('cd', 'Chiến dịch', 'xam' if not chay else 'do' if any(c['muc_do'] == 'do' for c in xau) else 'cam' if xau else 'la' if any(c['muc_do'] == 'la' for c in chay) else 'xam', len(chay),
                 f"{xau[0]['ten']}: {xau[0]['ly_do'][:1].lower() + xau[0]['ly_do'][1:]}" if xau else 'đang chạy' if chay else 'Chưa có chiến dịch nào đang chạy', '#chien-dich')


def _bai(db, dk, a, tu, den):
    nay = hom_nay()
    r = one(db.execute(f"""SELECT COALESCE(SUM(b.ngay>=? AND b.ngay<=?),0) tuan, COALESCE(SUM(b.ngay>=? AND b.ngay<=? AND b.tt=5),0) dang, COALESCE(SUM(b.tt<4 AND b.ngay<>'' AND b.ngay>=? AND b.ngay<=?),0) gap,
        COALESCE(SUM(b.tt<5 AND b.ngay<>'' AND b.ngay<?),0) tre FROM dv_bai b WHERE {dk}""", (tu, den, tu, den, nay, cong_ngay(nay, dv_bai.NHAC), nay, *a)))
    chu = [f"{r['tre']} bài quá ngày chưa đăng"] * bool(r['tre']) + [f"{r['gap']} bài sắp đăng chưa duyệt"] * bool(r['gap'])
    return r, _phan('bai', 'Bài tuần này', 'do' if r['tre'] else 'cam' if r['gap'] else 'la' if r['tuan'] else 'xam', f"{r['dang']}/{r['tuan']}", ', '.join(chu) or ('đã đăng, còn lại đúng lịch' if r['tuan'] else 'Tuần này chưa có bài nào'), '#lich-noi-dung?tt=tre' if r['tre'] else '#lich-noi-dung?tt=gap' if r['gap'] else '#lich-noi-dung')


def _tuan(nay):
    d = dt.date.fromisoformat(nay)
    t2 = d - dt.timedelta(days=d.weekday())
    return t2.isoformat(), (t2 + dt.timedelta(days=6)).isoformat()


def thang_cua(tu):
    """Tháng của một tuần (thứ Hai `tu`) là tháng chứa thứ Năm, nên mỗi tuần chỉ nằm trong một báo cáo tháng."""
    return cong_ngay(tu, 3)[:7]


def thang_so(tu, nay):
    """Tháng lấy chỉ số cho báo cáo tuần: đúng tháng của tuần đó. Tháng ấy chưa tới thì lấy tháng này."""
    return min(thang_cua(tu), nay[:7])


def _cd_mo(x, gioi=30):
    dk, a = dv_cd.pham_vi(x)
    return dv_cd.day_du(x, rows(x.db.execute(f"SELECT c.id,c.ten,c.muc_tieu,c.kenh,c.tu,c.den,c.lam_id,c.tt,c.ngan_sach,c.da_chi,c.updated FROM dv_cd c WHERE {dk} AND c.tt<3 ORDER BY c.tt<>1,c.den='',c.den,c.id LIMIT ?", (*a, gioi))))


def tinh(x, t):
    """t: kết quả dv.tong. Trả {muc, chu, phan[], viec[], bai[] tuần này, cd[], kpi[]}. Không xem cả dự án thì chỉ có bài và chiến dịch của mình, không chấm sức khỏe."""
    db, nay = x.db, hom_nay()
    tu, den = _tuan(nay)
    kq = {'muc': None, 'chu': '', 'phan': [], 'viec': [], 'bai': [], 'cd': [], 'kpi': [], 'tu': tu, 'den': den}
    dkb, ab = dv_bai.pham_vi(x)
    so_bai = {}
    if x.co('lich-noi-dung'):
        so_bai, phan_bai = _bai(db, dkb, ab, tu, den)
        kq['bai'] = dv_bai.trang_thai(x, rows(db.execute(f'SELECT b.id,b.ten,b.kenh,b.viet_id,b.duyet_id,b.boi,b.ngay,b.gio,b.tt,b.dt,b.soan FROM dv_bai b WHERE {dkb} AND b.ngay>=? AND b.ngay<=? ORDER BY b.ngay,b.gio,b.id LIMIT 60', (*ab, tu, den))))
    if x.co('chien-dich'):
        cd = _cd_mo(x)
        kq['cd'] = [c for c in cd if c['tt'] == dv_cd.CHAY][:4]
    if x.co('kpi'):
        kpi = dv_kpi.thang(db, nay[:7], nay)
        kq['kpi'] = [{k: v for k, v in i.items() if k in ('id', 'ten', 'don_vi', 'thuc', 'muc', 'dat', 'can', 'muc_do', 'chu', 'nguoc')} for i in kpi][:8]
    if not x.co('xem_het'):
        return kq
    phan = [*(_ke_hoach(t) if t['tong'] else ()), _cho_duyet(db)]
    if x.co('kpi'):
        phan.append(_kpi(kpi))
    if x.co('chien-dich'):
        phan.append(_cd(cd))
    if so_bai:
        phan.append(phan_bai)
    if x.co('rui-ro'):
        phan.append(_rui_ro(db))
    do, cam = [p for p in phan if p['muc'] == 'do'], [p for p in phan if p['muc'] == 'cam']
    muc = 'do' if len(do) > 1 or any(p['khoa'] == 'tien_do' for p in do) else 'cam' if do or cam else 'la' if any(p['muc'] == 'la' for p in phan if p['khoa'] != 'cho') else 'xam'
    nang = [f"{p['ten']}: {p['ly_do'] if p['khoa'] == 'cd' else p['ly_do'][:1].lower() + p['ly_do'][1:]}" for p in (do + cam)[:3]]
    kq |= {'phan': phan, 'muc': muc, 'chu': {'do': 'Cần can thiệp', 'cam': 'Cần để ý', 'la': 'Đang tốt', 'xam': 'Chưa đủ số liệu để đánh giá'}[muc], 'vi_sao': nang}
    kq['viec'] = _viec(x, t, so_bai, kq, kpi if x.co('kpi') else [])
    return kq


def _viec(x, t, b, kq, kpi):
    """Việc cần làm ngay, xếp theo mức chặn dự án. Mỗi dòng bấm tới đúng chỗ xử lý."""
    cao = next((p for p in kq['phan'] if p['khoa'] == 'rui_ro' and p['muc'] in ('do', 'cam')), None)
    rr_cao = int(cao['ly_do'].split()[0]) if cao else 0
    thieu = sorted({w for k in kpi for w in k['thieu']})
    chua_muc = sum(k['muc'] is None for k in kpi)
    giao = x.co('hm_giao')
    ds = [(t['tre'], 'hạng mục trễ hạn', 'Dời hạn hoặc thúc người làm', 'dong_ho', '#ke-hoach?tt=tre', 'Xem'), (t['vuong'], 'hạng mục đang vướng', 'Người làm chờ được gỡ', 'canh', '#ke-hoach?tt=vuong', 'Gỡ'),
          (b.get('tre', 0), 'bài quá ngày chưa đăng', 'Đăng, hoặc dời ngày', 'lich', '#lich-noi-dung?tt=tre', 'Xem'), (b.get('gap', 0), 'bài sắp đăng chưa duyệt', f'Còn không quá {dv_bai.NHAC} ngày', 'sua', '#lich-noi-dung?tt=gap', 'Xem'),
          (t['chua_giao'] if giao else 0, 'hạng mục chưa có người làm', 'Chưa ai nhận thì chưa chạy', 'nguoi', '#ke-hoach?tt=mo&lam=chua', 'Giao người'), (t['chua_han'] if giao else 0, 'hạng mục chưa có hạn', 'Không có hạn thì không biết trễ hay đúng', 'lich', '#ke-hoach?tt=khong_han', 'Đặt hạn'),
          (rr_cao, 'rủi ro, vấn đề mức cao', cao['ly_do'].split(', ', 1)[-1] if cao and ', ' in cao['ly_do'] else 'Cần người xử lý và hạn', 'canh', '#rui-ro?tt=cao', 'Xử lý'), (len(thieu), 'tuần chưa nhập chỉ số', f"Tuần {', '.join(map(str, thieu))} của tháng này", 'bieudo', '#kpi', 'Nhập'),
          (chua_muc if giao else 0, 'chỉ số chưa có mục tiêu', 'Chưa có mục tiêu thì chưa biết đạt hay không', 'dich', '#kpi', 'Đặt')]
    return [dict(so=n, ten=ten, phu=phu, icon=i, href=h, nut=nut) for n, ten, phu, i, h, nut in ds if n][:7]


def tuan(x, tu, den, khach):
    """Phần marketing của báo cáo tuần. Bản gửi khách không có rủi ro, ngân sách, tên người làm."""
    db, nay, sau = x.db, hom_nay(), cong_ngay(den, 7)

    def bai(dk, *a, xep='ngay,gio,id'):
        return {'so': db.execute(f'SELECT COUNT(*) FROM dv_bai WHERE bo=0 AND {dk}', a).fetchone()[0], 'ds': rows(db.execute(f'SELECT id,ten,kenh,ngay,gio,tt,link,dang_ngay{"" if khach else ",viet_id"} FROM dv_bai WHERE bo=0 AND {dk} ORDER BY {xep} LIMIT 60', a))}
    cd = [c for c in _cd_mo(x) if c['tt'] == dv_cd.CHAY]
    r = [] if khach else rows(db.execute(f"SELECT r.id,r.loai,r.ten,r.kha,r.anh,r.xl_id,r.boi,r.han,r.tt,r.cach FROM dv_rr r WHERE r.bo=0 AND r.tt<2 AND {dv_rr.DIEM}>=? ORDER BY {dv_rr.DIEM} DESC,r.id LIMIT 20", (dv_rr.CAO,)))
    th = thang_so(tu, nay)
    kpi = [{k: v for k, v in i.items() if k in ('id', 'ten', 'don_vi', 'thuc', 'muc', 'dat', 'muc_do', 'chu')} for i in dv_kpi.thang(db, th, nay) if i['thuc'] is not None]
    return {'cd': [{k: c[k] for k in ('id', 'ten', 'tu', 'den', 'dat', 'thoi_gian', 'muc_do', 'ly_do', 'hm', 'hm_xong', 'bai', 'bai_dang', 'kpi')} for c in cd], 'bai_dang': bai('tt=5 AND dang_ngay>=? AND dang_ngay<=?', tu, den, xep='dang_ngay,id'),
            'bai_toi': bai('tt<5 AND ngay>? AND ngay<=?', max(den, cong_ngay(nay, -1)) if den >= nay else den, sau), 'bai_tre': {'so': 0, 'ds': []} if khach else bai("tt<5 AND ngay<>'' AND ngay<?", nay), 'kpi': kpi, 'thang': th, 'rr': dv_rr.them(x, r)}
