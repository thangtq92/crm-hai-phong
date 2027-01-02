"""Tôn trọng giờ nghỉ: tin nội bộ gửi ngoài ca của người nhận vẫn vào chuông, vẫn đếm, chỉ không kêu và không đẩy ra màn hình tới đầu ca sau. Đầu ca báo gộp một lần.

Cột tb_tin.im: '' tin kêu bình thường; 'cho' đang im, chờ đầu ca; 'xong' đã nằm trong tin gộp đầu ca, không kêu riêng nữa.
Im nhầm hại hơn kêu nhầm, nên: loại nào không có trong IM thì luôn kêu, mức Gấp luôn kêu, không biết ca của ai thì người đó luôn nhận chuông như thường."""
import datetime as dt
import logging
import threading

from . import cai_dat_ht, nen
from . import ns_nen as N
from .nen import ghi, rows

# Chỉ tin nội bộ. KHÔNG thêm vào đây: khách, đơn, quảng cáo, dự án dịch vụ (im là mất khách), sự cố hệ thống, máy lạ, nhắc chấm công và điểm danh
IM = frozenset(('nhac_ten', 'viec_chat', 'viec_moi', 'viec_han', 'viec_kq', 'viec_duyet', 'hoi_dap', 'tro_ly', 'mt_ra', 'mt_duyet', 'mt_tin',
                'don_kq', 'don_cho', 'phieu_luong', 'luong_cho', 'hop_dong', 'tom_tat', 'cuoi_ngay', 'cong_ty', 'khen', 'noi_chuyen', 'nguoi_moi', 'hoi_tham', 'diem', 'cho_ca', 'yc_moi', 'yc_giao', 'yc_kq', 'ban_len', 'dv_tc'))
TU_KEU = ('thu:', 'dau-ca:')  # khóa của chuông thử và tin gộp đầu ca
THEM_GIO, DAI_NHAT = 4, 10    # đã bấm Bắt đầu mà chưa Kết thúc: coi là còn làm tới 4 giờ sau giờ tan, hoặc 10 giờ từ lúc bấm
_khoa_gop = threading.Lock()  # vòng nền và lúc bấm tắt cùng báo gộp thì phải lần lượt, kẻo báo đôi


def bat():
    """Công tắc chung ở Cài đặt hệ thống. Tắt thì coi như không ai ngoài ca: mọi tin kêu ngay."""
    return bool(cai_dat_ht.lay()['gio_nghi'])


def im_duoc(loai, muc, khoa=''):
    """Tin loại này, mức này có được im ngoài ca không."""
    return loai in IM and muc != 'gap' and not str(khoa or '').startswith(TU_KEU)


# ---------- Ai đang ngoài ca ----------
def khung_ca(lich, don):
    """(phút đầu, phút cuối) phải làm trong ngày, tính cả nghỉ trưa vào giữa. None nếu cả ngày nghỉ. Làm ngoài văn phòng vẫn là đang làm."""
    con = [(a, b) for ten, a, b, _ in N.buoi_cua(lich) if not any(N.LOAI_DON[i['loai']].get('nghi') and N._trung(i, ten) for i in don)]
    if not con:
        return None
    vao = [N.phut(i['gio_vao']) for i in don if i['loai'] == 'muon' and i['gio_vao']]
    ra = [N.phut(i['gio_ra']) for i in don if i['loai'] == 'som' and i['gio_ra']]
    return max([con[0][0], *vao]), min([con[-1][1], *ra])


def _con_lam(cham, het, luc):
    """Đã bấm Bắt đầu và chưa bấm Kết thúc. Quên bấm Kết thúc thì không tính mãi. het: giờ tan của ngày đó, None nếu là ngày nghỉ."""
    if not cham or cham[-1]['loai'] != 'vao':
        return False
    moc = dt.datetime.fromisoformat(cham[-1]['luc']) + dt.timedelta(hours=DAI_NHAT)
    return luc < max(moc, het + dt.timedelta(hours=THEM_GIO)) if het else luc < moc


def ngoai_ca(ids, luc=None):
    """Tập tài khoản biết chắc là đang ngoài ca. Không hồ sơ, không phải chấm công, chưa vào làm, ca khai lạ, đọc lỗi, hoặc công tắc đang tắt: không có trong tập, tức là vẫn kêu."""
    try:
        return _ngoai_ca(sorted(set(ids)), luc or N.gio()) if bat() else set()
    except Exception:  # noqa: BLE001 - thà kêu thừa còn hơn im nhầm
        logging.exception('Không tính được giờ nghỉ')
        return set()


def _ngoai_ca(ids, luc):
    if not ids:
        return set()
    d, o, ngay = N.db(), ','.join('?' * len(ids)), luc.date().isoformat()
    nv = [n for n in rows(d.execute(f'SELECT * FROM nhan_vien WHERE cham=1 AND nghi_viec=0 AND tai_khoan_id IN({o})', ids)) if N.dang_lam(n, ngay)]
    ca = N.lich_ca()
    if not nv or not ca:
        return set()
    o, ma = ','.join('?' * len(nv)), [n['id'] for n in nv]
    qua = (luc.date() - dt.timedelta(days=1)).isoformat()
    don, cham = {}, {}
    for r in rows(d.execute(f"SELECT * FROM don WHERE trang_thai='duyet' AND tu<=? AND den>=? AND nv_id IN({o})", (ngay, ngay, *ma))):
        don.setdefault(r['nv_id'], []).append(r)
    for r in d.execute(f'SELECT nv_id,ngay,luc,loai FROM cham WHERE bo=0 AND ngay IN(?,?) AND luc<=? AND nv_id IN({o}) ORDER BY luc,id', (qua, ngay, luc.isoformat(), *ma)):
        cham.setdefault((r['nv_id'], r['ngay']), []).append(r)
    le, kq, p = d.execute('SELECT 1 FROM ngay_le WHERE ngay=?', (ngay,)).fetchone(), set(), luc.hour * 60 + luc.minute
    for n in nv:
        lich = N.lich_ngay(N.ca_cua(n, ca), ngay)
        if lich and N.phut(lich['ra']) <= N.phut(lich['vao']):  # ca qua đêm: chưa có luật, coi như không biết
            continue
        khung = khung_ca(lich, don.get(n['id'], [])) if lich and not le else None
        if khung and khung[0] <= p < khung[1]:
            continue
        het = dt.datetime.combine(luc.date(), dt.time()) + dt.timedelta(minutes=khung[1]) if khung else None
        if not _con_lam(cham.get((n['id'], ngay)), het, luc) and not _con_lam(cham.get((n['id'], qua)), None, luc):
            kq.add(n['tai_khoan_id'])
    return kq


def im_voi(ai, loai, muc, khoa=''):
    """Trong những người nhận này, ai chưa nên bị chuông làm phiền lúc này."""
    return ngoai_ca(ai) if im_duoc(loai, muc, khoa) else set()


def can_ghi(ai, mo):
    """Người cần có tin ở chuông: ai không mở CRM, và ai đang mở nhưng ngoài ca. Người đang mở, trong ca thì chat tự kêu."""
    ai, dang = set(ai), set(ai) & set(mo)
    return ai - (dang - ngoai_ca(dang))


# ---------- Nhắc lại, báo gộp ----------
def dat_lai(d, ids):
    """Tin được nhắc lại, gọi trong ghi(): người đang trong ca thì kêu, người ngoài ca thì im tới đầu ca."""
    ds = rows(d.execute(f"SELECT id,tai_khoan_id tk,loai,muc FROM tb_tin WHERE doc='' AND id IN({','.join('?' * len(ids))})", list(ids)))
    nghi = ngoai_ca({r['tk'] for r in ds if im_duoc(r['loai'], r['muc'])})
    d.executemany('UPDATE tb_tin SET im=? WHERE id=?', [('cho' if r['tk'] in nghi and im_duoc(r['loai'], r['muc']) else '', r['id']) for r in ds])


def bao_gop():
    """Vòng của thong_bao gọi mỗi phút: ai đã vào ca, hoặc bấm Bắt đầu, mà còn tin im thì báo gộp đúng một lần. Tin đã đọc trong lúc nghỉ thì không nhắc nữa."""
    with _khoa_gop:
        _bao_gop()


def vua_tat():
    """Vừa tắt công tắc: tin đang im được báo gộp ngay. Lỗi thì vòng nền làm lại sau một phút, công tắc vẫn đã tắt."""
    try:
        bao_gop()
    except Exception:  # noqa: BLE001
        logging.exception('Chưa báo gộp được lúc tắt giờ nghỉ')


def _bao_gop():
    from . import thong_bao
    ds = rows(nen.db().execute("SELECT id,tai_khoan_id tk,muc,tieu,doc,luc FROM tb_tin WHERE im='cho' ORDER BY id"))
    if not ds:
        return
    nghi, nguoi = ngoai_ca({r['tk'] for r in ds}), {}
    for r in ds:
        if r['tk'] not in nghi:
            nguoi.setdefault(r['tk'], []).append(r)
    for tk, v in nguoi.items():
        chua = [r for r in v if not r['doc']]
        if chua:
            nd = '\n'.join(r['tieu'] for r in chua[:3]) + (f'\nvà {len(chua) - 3} tin nữa' if len(chua) > 3 else '')
            # Báo trước, đánh dấu sau: máy chủ tắt giữa chừng thì lần sau làm lại, khóa chặn báo đôi. Khóa có giờ, vì tin đã báo gộp có thể bị nhắc lại vào tối khác
            khoa, muc = f"dau-ca:{v[-1]['id']}:{max(r['luc'] for r in v)}", 'lam' if any(r['muc'] != 'biet' for r in chua) else 'biet'
            try:  # gọi _bao vì bao() nuốt lỗi: báo hỏng mà vẫn đánh dấu xong thì mất chuông
                thong_bao._bao('dau_ca', [tk], f'Có {len(chua)} tin tới lúc bạn nghỉ', nd, 'thong-bao', 'Xem tin', 'CRM', '', '', khoa, False, None, 1, False, muc)
            except Exception:  # noqa: BLE001 - người này để lượt sau, người khác vẫn được báo
                logging.exception('Chưa báo gộp được đầu ca')
                continue
        with ghi() as d:
            d.executemany("UPDATE tb_tin SET im='xong' WHERE id=? AND im='cho'", [(r['id'],) for r in v])


def da_doc_phong(uid, pid, tid):
    """Người đang mở phòng chat đã đọc tới tin này chưa, để khỏi ghi một dòng chuông cho tin họ vừa đọc."""
    return bool(nen.db().execute("SELECT 1 FROM tc_tv v JOIN tc_tin t ON t.id=? AND t.goc_id IS NULL WHERE v.phong_id=? AND v.tk_id=? AND v.doc_den>=?", (tid, pid, uid, tid)).fetchone())


def khoi_tao(d):
    if 'im' not in {r['name'] for r in d.execute('PRAGMA table_info(tb_tin)')}:
        d.execute("ALTER TABLE tb_tin ADD COLUMN im TEXT NOT NULL DEFAULT ''")
    d.execute("CREATE INDEX IF NOT EXISTS tb_im ON tb_tin(tai_khoan_id) WHERE im='cho'")
