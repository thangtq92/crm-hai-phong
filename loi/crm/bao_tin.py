"""Việc cần báo của dự án, Trung tâm hỏi mỗi phút (GET /noi-bo/bao-tin) rồi đưa vào chuông từng người. Chỉ đọc, không ghi gì.

Hai kiểu tin:
- tin: việc ĐANG mở (đơn giao lỗi, tới giờ gọi...). Mỗi lần hỏi đều trả đủ, kèm ids để Trung tâm biết có gì mới. Hết việc thì không trả nữa, tin trên chuông tự hết.
- su_kien: chuyện vừa xảy ra kể từ moc lần hỏi trước (vừa được chia khách). Tin cùng gop (không khai thì lấy đầu câu nhieu) mà chưa đọc thì cộng dồn. Chưa có moc thì chỉ trả mốc, không dội chuyện cũ.
Không trả tên, số điện thoại, địa chỉ khách. Dự án có tin riêng thì viết hàm bao_tin trong luat.py (xem du_an/msmile/bao_tin.py).
Thêm loại mới: khai ở LOAI của trung_tam/thong_bao.py trước, loại lạ bị Trung tâm bỏ qua."""
import datetime as dt
import logging

from . import ban_giao, cho_hang, cho_khach, cuu_don, du_an, loi_lo, quyen, rules, tu_lam
from .core import bay_gio, hom_nay, rows, tien as tien_vn
from .doanh_so import CHUA_LEN
from .nguon import cau_hinh, dc_theo, pancake as pc

CHO_NHAN = 15    # phút: khách chờ lâu hơn mới báo quản lý
NGAY_NHAN = 3    # chỉ nhắc khách mới vào mấy ngày gần đây, khách tồn từ lâu đã có ở màn Việc hôm nay
DUNG_POS = 30    # phút không lấy được đơn thì báo
TRUOC_HEN = 10   # phút nhắc trước giờ hẹn
TOI_DA = 500     # số mã việc nhiều nhất gửi kèm một tin
NGHI_LECH = 1200  # đơn lệch với POS Cake: gộp một tin, mỗi ngày nhiều nhất một lần
NGHI_QL = 60     # quản lý: cùng một loại, ít nhất chừng này phút mới báo lại


class Nguoi:
    """Ai đang hoạt động, giữ quyền gì."""
    def __init__(self, db):
        vai = {}
        self.q, self.ql = {}, []  # ql: quản lý dự án, Trung tâm cho đặt luật thông báo của dự án này
        for u in db.execute('SELECT id,role FROM users WHERE active=1'):
            if u['role'] not in vai:
                vai[u['role']] = quyen.cua(db, u['role'])
            self.q[u['id']] = vai[u['role']]
            self.ql += [u['id']] * (u['role'] == 'quanly')

    def co(self, *khoa):
        """Người có ĐỦ các quyền này."""
        return [i for i, q in self.q.items() if all(k in q for k in khoa)]


def mo(khoa, loai, ai, ids, tieu, nd='', duong='', nut='', nghi=0, chu=False):
    """Một việc đang mở. khoa: tên riêng của dòng tin trong dự án. nghi: báo lại cách nhau ít nhất mấy phút. chu=True: gửi cả Chủ hệ thống."""
    return dict(khoa=khoa, loai=loai, ai=list(ai), ids=[str(i) for i in list(ids)[:TOI_DA]], tieu=tieu, nd=nd, duong=duong, nut=nut, nghi=nghi, chu=chu)


def _truoc(phut):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def _phut(tu):
    try:
        return max(0, int((dt.datetime.now() - dt.datetime.fromisoformat(tu)).total_seconds() // 60))
    except ValueError:
        return 0


def cho_lau(phut):
    return f'{phut} phút' if phut < 60 else f'{phut // 60} giờ' if phut < 1440 else f'{phut // 1440} ngày'


def _theo_nguoi(ds, cot):
    kq = {}
    for r in ds:
        kq.setdefault(r[cot], []).append(r)
    return kq


# ---------- Khách ----------
def _khach_moi(db, moc):
    """Khách vừa được giao, đọc từ nhật ký của khách nên bắt được mọi cách giao: giao tay, chia đợt, nhập tệp, POS Cake.
    Người tự nhận, tự thêm, tự lên đơn thì không báo cho chính họ."""
    cuoi = db.execute('SELECT COALESCE(MAX(id),0) FROM activities').fetchone()[0]
    if not isinstance(moc, int) or moc > cuoi:  # lần đầu, hoặc vừa khôi phục bản sao cũ
        return cuoi, []
    ds = {}
    for r in db.execute("""SELECT a.customer_id kh, a.user_id boi, c.owner_id chu FROM activities a JOIN customers c ON c.id=a.customer_id
            WHERE a.id>? AND a.id<=? AND a.type='he_thong' AND c.trong_kho=0 AND c.owner_id IS NOT NULL
            AND (a.content LIKE 'Giao cho %' OR a.content LIKE 'Nhập từ tệp%' OR a.content IN('Thêm khách mới','Thêm từ đơn POS Cake'))""", (moc, cuoi)):
        ds.setdefault((r['kh'], r['chu']), set()).add(r['boi'])
    kq = {}
    for (kh, chu), boi in ds.items():
        if chu in boi:
            continue
        if boi == {None} and db.execute(f'SELECT 1 FROM orders o WHERE o.customer_id=? AND o.user_id=? AND NOT {CHUA_LEN}', (kh, chu)).fetchone():
            continue
        kq[chu] = kq.get(chu, 0) + 1
    return cuoi, [dict(loai='khach_moi', ai=[u], n=n, nhieu='Bạn được chia {n} khách mới', nd='', duong='#khach?xep=moi', nut='Xem khách') for u, n in kq.items()]


def _chua_nhan(db, ng):
    ds = rows(db.execute('SELECT id,created FROM customers WHERE owner_id IS NULL AND trong_kho=0 AND dnc=0 AND created>=? AND created<=? ORDER BY created', (_truoc(NGAY_NHAN * 1440), _truoc(CHO_NHAN))))
    if ds:
        yield mo('chua_nhan', 'chua_nhan', ng.co('khach_giao'), [r['id'] for r in ds], f'{len(ds)} khách mới chưa có ai nhận', f"Khách chờ lâu nhất {cho_lau(_phut(ds[0]['created']))}.",
                 '#khach?owner=0', 'Chia khách', NGHI_QL)


def _so_khach(viec):
    """Một khách có hai việc hẹn giờ vẫn là một khách."""
    return len({r['customer_id'] for r in viec})


def _toi_gio(db, ng):
    toi = dt.datetime.now() + dt.timedelta(minutes=TRUOC_HEN)
    if toi.date().isoformat() != hom_nay():
        return
    ds = rows(db.execute("SELECT id,owner_id,customer_id,gio FROM tasks WHERE status='cho' AND due=? AND gio<>'' AND gio<=? AND owner_id IS NOT NULL ORDER BY gio", (hom_nay(), toi.strftime('%H:%M'))))
    for u, v in _theo_nguoi(ds, 'owner_id').items():
        yield mo('toi_gio', 'toi_gio', [u], [f"{r['id']}:{r['gio']}" for r in v], f'{_so_khach(v)} khách tới giờ hẹn', f"Giờ hẹn {'' if len(v) == 1 else 'sớm nhất '}{v[0]['gio']}.", '#viec', 'Mở việc')
    for u, v in ban_giao.hen_ca(db, toi.strftime('%H:%M')).items():
        yield mo('toi_gio_ca', 'toi_gio', [u], [f"{r['id']}:{r['gio']}" for r in v], f'{_so_khach(v)} khách của ca trước tới giờ hẹn', f"Giờ hẹn {'' if len(v) == 1 else 'sớm nhất '}{v[0]['gio']}.", '#ban-giao', 'Mở phiếu')


def _dau_ngay(db, ng):
    """Trung tâm chỉ dùng một lần mỗi sáng, vào ngày người đó đi làm."""
    for r in db.execute(f"SELECT owner_id u, SUM(due<?) qua, SUM(due=?) nay FROM tasks WHERE status='cho' AND due<=? AND owner_id IS NOT NULL AND NOT ({rules.MOC_GOP}) GROUP BY 1", (hom_nay(),) * 5):
        if r['u'] in ng.q:
            yield dict(loai='toi_gio', ai=[r['u']], tieu=f"Hôm nay bạn có {r['nay']} việc" if r['nay'] else f"Bạn còn {r['qua']} việc quá hạn",
                       nd=f"Còn {r['qua']} việc quá hạn từ hôm trước." if r['nay'] and r['qua'] else '', duong='#viec' if r['nay'] else '#viec?muc=qua_han', nut='Mở việc')


def _phieu_cham(db, ng):
    for u, v in _theo_nguoi(rows(db.execute("SELECT id,user_id FROM scores WHERE seen_at=''")), 'user_id').items():
        yield mo('phieu_cham', 'phieu_cham', [u], [r['id'] for r in v], f'Có {len(v)} phiếu chấm cuộc gọi mới', '', '#cham-diem?ky=thang', 'Xem góp ý')


def _ban_giao(db, ng):
    for u, loai, pid, n in ban_giao.tin(db):
        if u in ng.q and loai == 'cho':
            yield mo(f'ban_giao_{pid}', 'ban_giao', [u], [pid], 'Có phiếu bàn giao ca chờ bạn nhận', f'{n} mục cần làm tiếp.' if n else 'Ca trước có lời dặn cho bạn.', '#ban-giao', 'Xem và nhận')
        elif u in ng.q:
            yield mo(f'ban_giao_{pid}', 'ban_giao', [u], [f'x{pid}'], 'Phiếu bàn giao ca bị từ chối', 'Giao lại cho người khác trước khi về.', '#ban-giao', 'Mở phiếu')


def _loi_lo(db, ng):
    """Nhiều khách cùng báo một lỗi ở một sản phẩm. Mỗi khách báo thêm thì mã đổi nên chuông nhắc lại."""
    ds = [g for g in loi_lo.nhom(db) if g['bao']]
    if ds:
        g = ds[0]
        lo = g['bao']['lo'][0]['lo']
        yield mo('loi_lo', 'loi_lo', ng.co('su_co_xong', 'xem_het'), [f"{g['khoa']}:{g['bao']['den_id']}" for g in ds],
                 f"{g['bao']['khach']} khách cùng báo {g['loai'][0].lower()}{g['loai'][1:]}" if len(ds) == 1 else f'{len(ds)} sản phẩm có nhiều khách báo cùng một lỗi',
                 f"{g['ten']}{f', lô {lo}' if lo else ''}. Xem và quyết có dừng bán không.", '#so-khieu-nai', 'Mở sổ', chu=True)


# ---------- Đơn ----------
def _don_vuong(db, ng):
    """Đơn hãng giao chưa được và đơn đang quay về. Hãng đang tự giao lại thì chưa cần gọi."""
    from .nguon.pk_hanh_trinh import CUU, VE
    ds = rows(db.execute(f"SELECT o.id, c.owner_id u, CASE WHEN {VE} THEN 've' ELSE 'cuu' END l FROM don_pos d JOIN orders o ON o.id=d.order_id JOIN customers c ON c.id=o.customer_id WHERE ({CUU}) OR ({VE})"))

    def tin(khoa, ai, v, nghi):
        cuu, ve = (sum(r['l'] == k for r in v) for k in ('cuu', 've'))
        return mo(khoa, 'don_vuong', ai, [f"{r['l']}{r['id']}" for r in v], (f'{cuu} đơn giao chưa được' if cuu else f'{ve} đơn đang hoàn về'),
                  ('Gọi khách hôm nay còn kịp giao lại.' + (f' Thêm {ve} đơn đang hoàn về.' if ve else '')) if cuu else 'Hàng đang trên đường quay lại kho.',
                  '#pos-hoan' + ('' if cuu else '?tab=ve'), 'Gọi cứu đơn' if cuu else 'Xem đơn', nghi)
    ql = set(ng.co('don', 'khach_giao'))
    for u, v in _theo_nguoi(ds, 'u').items():
        if u in ng.q and u not in ql and 'don' in ng.q[u]:
            yield tin('don_vuong', [u], v, 10)
    if ds:
        yield tin('don_vuong', ql, ds, NGHI_QL)


def _khong_sang(db, ng):
    """Đơn lên ở CRM mà POS Cake hoặc hãng không nhận: để đó thì không ai đóng hàng."""
    from .nguon import day_bat
    if not day_bat(db):
        return
    ds = rows(db.execute("""SELECT o.id, COALESCE(v.nguoi,o.user_id) u FROM (SELECT order_id,nguoi FROM pos_day WHERE tt='loi' AND loi NOT LIKE 'Phải gọi xác nhận%' UNION SELECT order_id,nguoi FROM pos_di WHERE tt='loi') v
        JOIN orders o ON o.id=v.order_id WHERE o.status='Chờ giao'"""))
    ql = ng.co('don', 'khach_giao')
    nhom = {}
    for r in ds:
        for u in {r['u']} & ng.q.keys() or ql:  # người lên đơn đã nghỉ thì báo quản lý
            nhom.setdefault(u, set()).add(r['id'])
    for u, v in nhom.items():
        yield mo('khong_sang', 'khong_sang', [u], sorted(v), f'{len(v)} đơn chưa sang được POS Cake', 'Mở đơn để xem lý do rồi gửi lại, nếu không kho sẽ không đóng hàng.',
                 f'#don?q={min(v)}' if len(v) == 1 else '#don?status=' + pc.CHO.replace(' ', '%20'), 'Xem đơn')


def _hang_ve(db, ng):
    """Món khách chờ đã về, chỉ tính phần đã chia vừa đủ số tồn. Số tồn đã cũ thì chưa báo."""
    if not db.execute("SELECT 1 FROM cho_hang WHERE tt='cho' LIMIT 1").fetchone():
        return
    ds, th = cho_hang.xep(db)
    ds = [] if th['cu'] or not th['bat'] else [w for w in ds if w['duoc']]
    ql, nhom = ng.co('don', 'khach_giao'), {}
    for w in ds:
        for u in {w['owner_id']} & ng.q.keys() or ql:  # khách chưa ai phụ trách, người phụ trách đã nghỉ: báo quản lý
            nhom.setdefault(u, []).append(w)
    for u, v in nhom.items():
        n = len({w['customer_id'] for w in v})
        yield mo('hang_ve', 'hang_ve', [u], [w['id'] for w in v], f'Hàng về cho {n} khách đang chờ', 'Gọi lần lượt từ trên xuống, ai chờ trước đứng trước.', '#pos-kho?tab=cho', 'Xem khách cần gọi', 30)


def _pos_dung(db, ng):
    ch = cau_hinh(db, pc.NGUON)
    if not ch.get('bat'):
        return
    r = db.execute("SELECT MAX(xong) FROM nguon_chay WHERE nguon=? AND loi='' AND xong<>''", (pc.NGUON,)).fetchone()[0]
    # Lượt êm không có đơn mới bị dọn bớt khỏi nguon_chay, nên lấy cả mốc giờ của lượt tốt gần nhất
    tot = max(r or '', dt.datetime.fromtimestamp(ch['moc']).isoformat(timespec='seconds') if isinstance(ch.get('moc'), (int, float)) else '', str(ch.get('moc_bat') or '')[:19])  # vừa nối thì tính từ lúc nối
    lau = _phut(tot) if tot else 0
    if not ch.get('dung') and lau < DUNG_POS:
        return
    yield mo('pos_dung', 'pos_dung', ng.co('cd_du_lieu'), ['khoa' if ch.get('dung') else 'dung'], f'POS Cake ngừng đồng bộ {cho_lau(lau)}' if lau else 'POS Cake ngừng đồng bộ',
             'Khóa kết nối không dùng được nữa, cần dán khóa mới.' if ch.get('dung') else 'Đơn mới có thể chưa về CRM.', '#ket-noi', 'Mở kết nối', chu=True)


def _pos_lech(db, ng):
    """Đơn lệch với POS Cake để quá lâu mà chưa ai xử lý xong. Chỉ báo người vừa xem được số cả đội vừa sửa được."""
    ds = dc_theo.qua_lau(db)
    if not ds:
        return
    dau, tien, so_moi = ds[0]['ngay'], sum(abs(r['tien']) for r in ds), sum(r['tt'] == 'moi' for r in ds)
    cuoi = min(ds[-1]['ngay'], (dt.date.fromisoformat(dau) + dt.timedelta(days=30)).isoformat())  # màn Đối chiếu xem mỗi lần tối đa 31 ngày
    yield mo('pos_lech', 'pos_lech', ng.co('bc_hieu_qua', 'xem_het', 'ghi'), [r['khoa'] for r in ds], f'{len(ds)} đơn lệch với POS Cake quá {dc_theo.LAU} ngày',
             (f'Chênh {tien_vn(tien)}. ' if tien else '') + (f'{so_moi} đơn chưa ai nhận xử lý.' if so_moi else 'Đã có người nhận, chưa xong.'), f'#pos-doi-chieu?ky=chon&tu={dau}&den={cuoi}&xl=mo', 'Xem đơn lệch', NGHI_LECH)


def _tu_lam(db, ng):
    """Việc CRM vừa tự hạ về mức 1 vì sai nhiều."""
    from .tu_lam._do import vua_ha
    for d in vua_ha(db):
        yield mo('tu_lam_' + d['ma'], 'tu_lam', ng.co('xem_het', 'ghi'), [d['ha_luc']], f"CRM ngừng tự làm: {d['ten']}", f"Đã về mức 1 vì {d['ha_ly_do']}. Từ giờ phải có người bấm mới chạy.", '#tu-lam', 'Xem số đo', chu=True)


PHAN = (_chua_nhan, _toi_gio, _phieu_cham, _ban_giao, _loi_lo, *(() if du_an.DV else (_tu_lam,)))
PHAN_POS = (_don_vuong, _hang_ve, _khong_sang, _pos_dung, _pos_lech)  # chỉ dự án nối POS Cake mới có các bảng này


def _thu(fn, mac):
    """Một phần hỏng thì các phần khác vẫn báo."""
    try:
        return fn()
    except Exception:  # noqa: BLE001
        logging.exception('Tin báo bị lỗi')
        return mac


def tat_ca(db, moc):
    """moc: thứ hàm này trả lần trước, {} ở lần đầu. hong: phần nào tính lỗi, Trung tâm giữ nguyên tin cũ thay vì coi là hết việc."""
    ng, hong = Nguoi(db), []
    co = lambda *k: ng.co(*k)  # noqa: E731
    kq = {'moc': {}, 'tin': [], 'su_kien': [], 'dau_ngay': [], 'nhan': {'_ql': ng.ql,
        'khach_moi': co('khach', 'nhan_khach'), 'toi_gio': co('viec', 'nhan_khach'), 'phieu_cham': co('cham-diem', 'nhan_khach'), 'chua_nhan': co('khach_giao'), 'ban_giao': co('viec', 'ghi'), 'loi_lo': co('su_co_xong', 'xem_het'),
        'tom_tat': co('khach_giao', 'bc_doanh_so')} | ({'tu_lam': co('xem_het', 'ghi')} if tu_lam.SO else {})}
    pos = du_an.D['ket_noi'].get('pancake') is not None
    if pos:
        kq['nhan'] |= {'don_vuong': sorted({*co('don', 'nhan_khach'), *co('don', 'khach_giao')}), 'hang_ve': co('don', 'nhan_khach'), 'khong_sang': co('don_tao'), 'pos_dung': co('cd_du_lieu'), 'pos_lech': co('bc_hieu_qua', 'xem_het', 'ghi')}
        c = _thu(lambda: cuu_don.chua_goi(db, ng), None)
        if c is None:
            hong.append('cuu')
        else:  # Trung tâm biết ai trong ca nên tự tính 2 giờ làm việc rồi báo trưởng nhóm
            kq['cuu'] = c
            kq['nhan']['cuu_tre'] = c['truong']
    m = _thu(lambda: _khach_moi(db, moc.get('nk')), None)
    kq['moc']['nk'] = m[0] if m else moc.get('nk')
    kq['su_kien'] += m[1] if m else []
    for fn in PHAN + (PHAN_POS if pos else ()):
        ds = _thu(lambda: list(fn(db, ng)), None)
        if ds is None:
            hong.append(fn.__name__.strip('_'))
        else:
            kq['tin'] += ds
    if 'chat' in du_an.D['ket_noi']:  # khách nhắn đang chờ: Trung tâm biết ai trong ca nên tự tính phút và chọn người báo
        c = _thu(lambda: cho_khach.dang_cho(db, ng), None)
        if c is None:
            hong.append('cho')
        else:
            kq['cho'] = c
            kq['nhan'] |= {'cho_tra_loi': sorted({*c['sale'], *c['truong']}), 'cho_lau': c['truong'], 'cho_ca': c['truong'], 'cho_truc': c['sale']}
    kq['dau_ngay'] = _thu(lambda: list(_dau_ngay(db, ng)), [])
    r = _thu(lambda: du_an.luat().bao_tin(db, moc.get('rieng') or {}, ng), None)
    if r is None:
        hong.append('rieng')
        kq['moc']['rieng'] = moc.get('rieng') or {}
    else:
        kq['moc']['rieng'] = r.get('moc') or {}
        kq['tin'] += r.get('tin') or []
        kq['su_kien'] += r.get('su_kien') or []
        kq['nhan'] |= r.get('nhan') or {}
    return kq | {'hong': hong, 'luc': bay_gio()}
