"""Đo các tiêu chí chấm điểm nhân sự từ dữ liệu CRM đã có. Chỉ đọc, mỗi tiêu chí một hai câu hỏi cho cả danh sách, không hỏi trong vòng lặp.
Trả điểm 0 tới 100 kèm câu nói rõ điểm từ đâu ra. Không đủ dữ liệu thì trả None, không bao giờ coi là 0.
Không lấy lời khen (loi_khen.py), việc ghi trong ngày (viec_ngay.py), buổi nói chuyện riêng (noi_chuyen.py) để chấm: ba nơi đó cố ý không xếp hạng. Không đọc lời tin nhắn."""
import bisect
import datetime as dt
import sqlite3

from . import nen, ns_diem_danh, su_dung, viec_phan_hoi
from . import ns_nen as N

IT_NGAY, IT_VIEC, IT_LUOT, IT_NHAC = 3, 3, 3, 5  # ít hơn từng này thì chưa đủ để chấm
DUYET_GIO, CHAT_GIO, NHAC_DONG = 48, 24, 5       # giờ để duyệt, giờ để trả lời; tin nhắc trên từng này người thì bỏ qua (gọi cả nhóm)
GIAY_MAN = 60                                     # mở một màn từ từng này giây mới tính là có dùng
# khóa: tên, biểu tượng, trọng số đề xuất, cách tính, việc nên làm khi điểm thấp
TC = {
    'chuyen_can': ('Chuyên cần', 'dong_ho', 20, 'Ngày đủ công trên số ngày phải làm. Đi trễ, về sớm trừ 3 điểm mỗi lần, lỡ điểm danh trừ 5. Ngày nghỉ có đơn không tính.', 'Bấm giờ đủ hai đầu, có việc bận thì gửi đơn trước.'),
    'hieu_qua': ('Làm việc hiệu quả', 'dich', 20, 'Bảy phần là việc xong đúng hạn, ba phần là việc đạt ngay lần đầu, không bị trả lại. Chỉ tính việc người khác giao.', 'Việc khó kịp thì xin lùi hạn sớm, soát lại theo câu Xong khi trước khi gửi.'),
    'nhanh': ('Giao và xử lý việc nhanh', 'hai_chieu', 15, 'Nhận hoặc trả lời việc được giao trong hạn phản hồi, và duyệt bài người khác gửi trong 48 giờ.', 'Có việc mới thì bấm nhận hoặc hỏi lại ngay, duyệt bài trong hai ngày.'),
    'chat': ('Phối hợp qua chat', 'chat', 10, 'Được nhắc đích danh thì trả lời hoặc thả biểu tượng trong 24 giờ, Chủ nhật không tính. Chỉ đếm lượt, không đọc lời tin.', 'Chưa có câu trả lời thì thả một biểu tượng để người hỏi biết bạn đã xem.'),
    'nhom': ('Làm việc nhóm', 'nguoi', 10, 'Số việc phối hợp cùng người khác đã xong, cộng số chỗ vướng bạn gỡ giúp, so với mốc tháng.', 'Nhận thêm một việc phối hợp, gỡ giúp một chỗ đồng đội đang vướng.'),
    'sang_kien': ('Sáng kiến', 'nao', 10, 'Mỗi ý gửi vào Sổ yêu cầu được 20 điểm, tính nhiều nhất hai ý. Mỗi ý được duyệt hoặc đã làm được 50 điểm. Nhiều nhất 100.', 'Gửi một ý cải tiến cụ thể: đang vướng gì, nên sửa thế nào.'),
    'phan_mem': ('Khai thác phần mềm', 'may', 10, 'Bảy phần là số ngày làm có thao tác thật trên CRM, ba phần là số màn có dùng so với mốc.', 'Ghi việc, cập nhật tiến độ ngay trên CRM trong ngày.'),
    'cham_chi': ('Chăm chỉ', 'viec', 5, 'Số việc được giao đã xong trong tháng, so với mốc tháng.', 'Chốt xong các việc nhỏ đang mở, bấm Xong đúng ngày.'),
}
MOC = {'nhom': 4, 'cham_chi': 12, 'phan_mem': 6}  # mốc đủ 100 điểm: lượt phối hợp, việc xong, số màn


def _o(ds):
    return ','.join('?' * len(ds))


def _pt(a, b):
    return max(0.0, min(100.0, 100 * a / b))


def _sau(luc, gio):
    """luc cộng số giờ, khoảng chờ rơi vào Chủ nhật thì thêm một ngày."""
    a = dt.datetime.fromisoformat(luc)
    b = a + dt.timedelta(hours=gio)
    cn = any((a.date() + dt.timedelta(i)).isoweekday() == 7 for i in range((b.date() - a.date()).days + 1))
    return (b + dt.timedelta(days=int(cn))).isoformat(timespec='seconds')


def _chuyen_can(ds, lam):
    kq = {}
    for n in ds:
        i, o = n['id'], lam.get(n['id'])
        if n['cham'] and o and o['so_ngay_phai_lam'] >= IT_NGAY:
            lech = o['lan_muon'] + o['lan_som']
            chu = f"Đủ công {o['ngay_du']}/{o['so_ngay_phai_lam']} ngày" + (f', trễ hoặc về sớm {lech} lần' if lech else '') + (f", lỡ điểm danh {o['dd_lo']} lần" if o['dd_lo'] else '')
            kq[i] = (max(0, _pt(o['ngay_du'], o['so_ngay_phai_lam']) - 3 * lech - 5 * o['dd_lo']), chu)
    return kq


def _vang(ds, tu, den):
    """{tài khoản: tập ngày không đi làm}: nghỉ trọn ngày có đơn đã duyệt, trước ngày vào, sau ngày nghỉ việc. Việc, lời nhắc rơi vào các ngày này thì không tính là trễ."""
    tk, ngay = {n['id']: n['tai_khoan_id'] for n in ds}, N.cac_ngay(tu, den)
    nghi = [k for k, v in N.LOAI_DON.items() if v.get('nghi')]
    kq = {n['tai_khoan_id']: {i for i in ngay if not N.dang_lam(n, i)} for n in ds}
    for r in N.db().execute(f"SELECT nv_id,tu,den FROM don WHERE trang_thai='duyet' AND buoi='' AND loai IN({_o(nghi)}) AND tu<=? AND den>=? AND nv_id IN({_o(ds)})", (*nghi, den, tu, *tk)):
        kq[tk[r['nv_id']]] |= {i for i in ngay if r['tu'] <= i <= r['den']}
    return kq


def _viec_toi_han(d, tks, tu, den, nay, vang):
    """{tk: [tới hạn, đúng hạn, không bị trả]}. Đúng hạn tính theo lúc người làm báo xong, không bắt họ chịu thời gian chờ duyệt."""
    kq = {}
    for r in d.execute(f"""SELECT v.ai,v.han,(v.tt>=2 AND substr(COALESCE((SELECT MAX(luc) FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec IN('gui','xong')),v.xong_luc),1,10)<=v.han) dung,
            (v.tt>=2 AND NOT EXISTS(SELECT 1 FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec='tra')) dat FROM giao_viec v
            WHERE v.bo=0 AND v.ai IN({_o(tks)}) AND v.giao<>v.ai AND v.han BETWEEN ? AND ? AND (v.tt>=2 OR v.han<?) AND v.id NOT IN(SELECT phieu_id FROM viec_ngay_vuong)""", (*tks, tu, den, nay)):
        _cong(kq, r['ai'], r, vang)
    for r in d.execute(f"""SELECT tk_id,han,(xong<>'' AND xong<=han||':59') dung,(xong<>'') dat FROM tc_viec WHERE viec_id IS NULL AND tk_id IN({_o(tks)}) AND boi<>tk_id
            AND han BETWEEN ? AND ? AND (xong<>'' OR han<?)""", (*tks, tu, den + 'T99', nay)):  # việc giao trong chat chưa mở phiếu
        _cong(kq, r['tk_id'], r, vang)
    return kq


def _cong(kq, tk, r, vang):
    if r['dung'] or r['han'][:10] not in vang[tk]:
        o = kq.setdefault(tk, [0, 0, 0])
        o[0] += 1
        o[1] += r['dung'] or 0
        o[2] += r['dat'] or 0


def _duyet(d, tks, tu, den, luc, vang):
    """{tk: [lượt chờ người này duyệt, xem trong 48 giờ]}."""
    kq = {}
    for r in d.execute(f"""SELECT v.giao tk,b.luc,(SELECT MIN(s.luc) FROM giao_viec_buoc s WHERE s.viec_id=b.viec_id AND s.id>b.id AND s.viec IN('duyet','tra','gui')) xem
            FROM giao_viec v JOIN giao_viec_buoc b ON b.viec_id=v.id AND b.viec='gui' WHERE v.bo=0 AND v.giao IN({_o(tks)}) AND v.ai<>v.giao AND b.luc BETWEEN ? AND ?""", (*tks, tu, den + 'T99')):
        han = _sau(r['luc'], DUYET_GIO)
        kip = bool(r['xem']) and r['xem'] <= han
        if kip or (r['xem'] or han < luc) and r['luc'][:10] not in vang[r['tk']]:
            o = kq.setdefault(r['tk'], [0, 0])
            o[0] += 1
            o[1] += kip
    return kq


def _tra_loi(d, tks, tu, den, luc, vang):
    """{tk: [lần được nhắc đích danh, lần có trả lời hoặc thả biểu tượng trong 24 giờ]}. Lần chưa hết giờ thì chưa tính."""
    nhac = d.execute(f"""SELECT n.tk_id,t.id,t.phong_id,t.luc,(SELECT MIN(i.luc) FROM tc_icon i WHERE i.tin_id=t.id AND i.tk_id=n.tk_id) tha FROM tc_nhac n JOIN tc_tin t ON t.id=n.tin_id
        WHERE n.tk_id IN({_o(tks)}) AND t.xoa='' AND t.kieu='tin' AND t.tk_id IS NOT NULL AND t.tk_id<>n.tk_id AND t.luc BETWEEN ? AND ?
        AND (SELECT COUNT(*) FROM tc_nhac x WHERE x.tin_id=t.id)<=?""", (*tks, tu, den + 'T99', NHAC_DONG)).fetchall()
    if not nhac:
        return {}
    noi = {}
    for r in d.execute(f'SELECT phong_id,tk_id,luc FROM tc_tin WHERE id>? AND tk_id IN({_o(tks)}) ORDER BY id', (min(r['id'] for r in nhac), *tks)):
        noi.setdefault((r['phong_id'], r['tk_id']), []).append(r['luc'])
    kq = {}
    for r in nhac:
        ds, han = noi.get((r['phong_id'], r['tk_id']), []), _sau(r['luc'], CHAT_GIO)
        i = bisect.bisect_left(ds, r['luc'])
        som = min(filter(None, (r['tha'], ds[i] if i < len(ds) else '')), default='')
        kip = bool(som) and som <= han
        if kip or (som or han < luc) and r['luc'][:10] not in vang[r['tk_id']]:
            o = kq.setdefault(r['tk_id'], [0, 0])
            o[0] += 1
            o[1] += kip
    return kq


def _dem(d, cau, ts):
    return {r[0]: r[1] for r in d.execute(cau, ts)}


def _nhom(d, tks, tu, den):
    """{tk: (việc phối hợp đã xong, chỗ vướng đã gỡ)}."""
    a = _dem(d, f"""SELECT p.ma,COUNT(*) FROM giao_viec_nguoi p JOIN giao_viec v ON v.id=p.viec_id AND v.bo=0 AND v.tt=3 WHERE p.loai='phoi' AND p.ma IN({_o(tks)}) AND p.ma<>v.ai
        AND v.xong_luc BETWEEN ? AND ? GROUP BY 1""", (*tks, tu, den + 'T99'))
    b = _dem(d, f"""SELECT w.go,COUNT(*) FROM viec_ngay_vuong w JOIN giao_viec v ON v.id=w.phieu_id AND v.bo=0 AND v.tt=3 WHERE w.go IN({_o(tks)}) AND w.go<>w.ai
        AND v.xong_luc BETWEEN ? AND ? GROUP BY 1""", (*tks, tu, den + 'T99'))
    return {i: (a.get(i, 0), b.get(i, 0)) for i in {*a, *b}}


def _xong(d, tks, tu, den):
    a = _dem(d, f"SELECT ai,COUNT(*) FROM giao_viec WHERE bo=0 AND tt=3 AND giao<>ai AND ai IN({_o(tks)}) AND xong_luc BETWEEN ? AND ? AND id NOT IN(SELECT phieu_id FROM viec_ngay_vuong) GROUP BY 1", (*tks, tu, den + 'T99'))
    b = _dem(d, f"SELECT tk_id,COUNT(*) FROM tc_viec WHERE viec_id IS NULL AND boi<>tk_id AND tk_id IN({_o(tks)}) AND xong BETWEEN ? AND ? GROUP BY 1", (*tks, tu, den + 'T99'))
    return {i: a.get(i, 0) + b.get(i, 0) for i in {*a, *b}}


def _sang_kien(d, tks, tu, den):
    """{tk: (ý đã gửi, ý được duyệt)}. Ý không làm, đã xóa thì không tính; lời hỏi trong chat không phải sáng kiến."""
    return {r[0]: (r[1], r[2] or 0) for r in d.execute(f"""SELECT nguoi,COUNT(*),SUM(tt IN('hang','gui','xong')) FROM yc_muc WHERE nguon='nv' AND khoa NOT LIKE 'nv:chat:%' AND tt NOT IN('loai','xoa')
        AND nguoi IN({_o(tks)}) AND luc BETWEEN ? AND ? GROUP BY 1""", (*tks, tu, den + 'T99'))}


def _phan_mem(tks, tu, den):
    """{tk: (ngày có thao tác, số màn có dùng)}."""
    try:
        c = su_dung.mo()
    except sqlite3.Error:
        return {}
    try:
        ngay = _dem(c, f'SELECT tk_id,COUNT(DISTINCT ngay) FROM dung WHERE ngay BETWEEN ? AND ? AND viec>0 AND tk_id IN({_o(tks)}) GROUP BY 1', (tu, den, *tks))
        man = _dem(c, f'SELECT tk_id,COUNT(*) FROM (SELECT tk_id,ma,man FROM dung WHERE ngay BETWEEN ? AND ? AND tk_id IN({_o(tks)}) GROUP BY 1,2,3 HAVING SUM(giay)>=?) GROUP BY 1', (tu, den, *tks, GIAY_MAN))
    finally:
        c.close()
    return {i: (ngay.get(i, 0), man.get(i, 0)) for i in {*ngay, *man}}


def do(ds, t, moc):
    """ds: dòng nhan_vien có tài khoản. {nv_id: {tiêu chí: (điểm hoặc None, câu giải thích)}} của tháng t. Tháng đang chạy thì mốc số lượng tính theo phần tháng đã qua."""
    tu, cuoi = N.dau_cuoi(t)
    nay, luc = N.nay(), N.gio().isoformat(timespec='seconds')
    den, tks, d = min(cuoi, nay), [n['tai_khoan_id'] for n in ds], nen.db()
    if not ds or tu > nay:
        return {}
    lam, vang = ns_diem_danh.hien_dien(ds, tu, den), _vang(ds, tu, den)
    cc, han, ph = _chuyen_can(ds, lam), _viec_toi_han(d, tks, tu, den, nay, vang), viec_phan_hoi.dem(tks, tu, den)
    dy, tl, nh, xg, sk, pm = _duyet(d, tks, tu, den, luc, vang), _tra_loi(d, tks, tu, den, luc, vang), _nhom(d, tks, tu, den), _xong(d, tks, tu, den), _sang_kien(d, tks, tu, den), _phan_mem(tks, tu, den)
    dai = int(cuoi[8:])
    kq = {}
    for n in ds:
        i, k = n['tai_khoan_id'], {}
        co_mat = int(den[8:]) - len(vang[i])  # ngày trong tháng người này có đi làm, mốc số lượng giảm theo
        phan = co_mat / dai
        can = {m: max(1, round(v * (phan if m != 'phan_mem' else 1))) for m, v in moc.items()}
        k['chuyen_can'] = cc.get(n['id'], (None, 'Không phải chấm công' if not n['cham'] else f'Chưa đủ {IT_NGAY} ngày công để chấm'))
        tong, dung, dat = han.get(i, (0, 0, 0))
        k['hieu_qua'] = (.7 * _pt(dung, tong) + .3 * _pt(dat, tong), f'{dung}/{tong} việc xong đúng hạn, {dat} việc đạt ngay lần đầu') if tong >= IT_VIEC else (None, f'Mới {tong} việc tới hạn, cần {IT_VIEC} việc')
        p, (cho, kip) = ph.get(i, {'dung': 0, 'cham': 0}), dy.get(i, (0, 0))
        a, b = p['dung'] + p['cham'] + cho, p['dung'] + kip
        k['nhanh'] = (_pt(b, a), f"Phản hồi việc đúng hạn {p['dung']}/{p['dung'] + p['cham']}" + (f', duyệt bài kịp {kip}/{cho}' if cho else '')) if a >= IT_LUOT else (None, f'Mới {a} lượt, cần {IT_LUOT} lượt')
        a, b = tl.get(i, (0, 0))
        k['chat'] = (_pt(b, a), f'Trả lời trong ngày {b}/{a} lần được nhắc tên') if a >= IT_NHAC else (None, f'Mới {a} lần được nhắc tên, cần {IT_NHAC} lần')
        a, b = nh.get(i, (0, 0))
        k['nhom'] = (_pt(a + b, can['nhom']), f"{a} việc phối hợp đã xong, gỡ {b} chỗ vướng. Mốc {can['nhom']}")
        a, b = sk.get(i, (0, 0))
        k['sang_kien'] = (min(100, 20 * min(a, 2) + 50 * b), f'Gửi {a} ý, {b} ý được duyệt' if a else 'Chưa gửi ý nào')
        (a, b), ngay = pm.get(i, (0, 0)), lam.get(n['id'], {}).get('so_ngay_phai_lam', 0)
        k['phan_mem'] = (.7 * _pt(a, ngay) + .3 * _pt(b, can['phan_mem']), f"Có thao tác {min(a, ngay)}/{ngay} ngày, dùng {b} màn. Mốc {can['phan_mem']} màn") if ngay >= IT_NGAY else (None, f'Chưa đủ {IT_NGAY} ngày làm để chấm')
        a = xg.get(i, 0)
        k['cham_chi'] = (_pt(a, can['cham_chi']), f"Xong {a} việc được giao. Mốc {can['cham_chi']}")
        if co_mat < IT_NGAY:
            k |= dict.fromkeys(('nhom', 'sang_kien', 'cham_chi'), (None, f'Chưa đủ {IT_NGAY} ngày làm để chấm'))
        kq[n['id']] = k
    # Cả công ty chưa ai có số ở một tiêu chí thì là CRM chưa có dữ liệu, không phải mọi người kém
    for m, co in (('chuyen_can', any(o['ngay_du'] for o in lam.values())), ('nhom', nh), ('sang_kien', sk), ('phan_mem', pm), ('cham_chi', xg)):
        if not co:
            for k in kq.values():
                if k[m][0] is not None:
                    k[m] = (None, 'Cả công ty chưa có dữ liệu trong tháng')
    return kq
