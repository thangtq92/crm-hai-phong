"""Phép kiểm Đồng bộ POS, Kho và giá, và phần khai sản phẩm còn thiếu. Đơn không sang, mất đồng bộ, số tồn lấy từ hàm đang dùng cho chuông và màn Kho hàng."""
import datetime as dt
import json

from .. import bao_tin, du_an
from ..core import cong_ngay, hom_nay, ngay_vn, rows, tien
from ..doanh_so import CHUA_LEN, CON_HIEU_LUC, DON
from ..nguon import cau_hinh, pancake as pc
from . import ChuaNguon, phep
from ._don import dong, gon, lay, so_ngay

TRU_KHO = 9  # từ bước Chờ hãng lấy, POS Cake đã trừ kho cho đơn


# ---------- Đồng bộ ----------
@phep('khong_sang', 'Đơn không sang được POS Cake hoặc bị kẹt', 'pos', 'nguy', vi_sao='Kho làm theo POS Cake: đơn không sang thì không ai đóng hàng, lệnh hủy không sang thì hàng vẫn đi.', cach_sua='Mở đơn đọc lý do rồi bấm gửi lại.',
      man='dong-bo', duong='#dong-bo', nguon='pancake_day', theo_nguoi=True, nguong={'gio': 1})
def khong_sang(db, ng):
    loi = {int(i) for t in bao_tin._khong_sang(db, bao_tin.Nguoi(db)) for i in t['ids']}  # cùng danh sách với chuông
    truoc = (dt.datetime.now() - dt.timedelta(hours=ng['gio'])).isoformat(timespec='seconds')
    ds = lay(db, f"""(v.tt='loi' AND o.id IN(SELECT value FROM json_each(?)) OR v.tt<>'loi' AND v.luc<>'' AND v.luc<? AND (o.status=? OR v.viec='huy') OR v.tt='loi' AND v.viec='huy')
            AND (v.viec<>'huy' OR COALESCE(p.tt_goc,0) NOT IN({','.join(str(k) for k, t in pc.TT.items() if t == pc.HUY)}))""", (json.dumps(sorted(loi)), truoc, pc.CHO), ', v.viec, v.tt, v.loi, v.luc',
             """JOIN (SELECT order_id,viec,tt,loi,luc FROM pos_day WHERE tt IN('loi','cho','dang') UNION ALL SELECT order_id,'di',tt,loi,luc FROM pos_di WHERE tt IN('loi','cho','dang','cho_ma')) v ON v.order_id=o.id
             LEFT JOIN don_pos p ON p.order_id=o.id""", 'v.luc, o.id')
    viec, kq = {'huy': 'Lệnh hủy', 'di': 'Lệnh gửi hãng', 'sua': 'Bản sửa'}, {}
    for r in ds:
        ct = f"{viec.get(r['viec'], 'Đơn')} {'bị từ chối' if r['tt'] == 'loi' else 'đang kẹt'}" + (f": {r['loi'][:150]}" if r['loi'] else '')
        if r['id'] in kq:  # vừa vướng đẩy đơn vừa vướng gửi hãng
            kq[r['id']]['ct'] += '. ' + ct
        else:
            kq[r['id']] = dong(r, ct)
    return gon(list(kq.values()))


@phep('pos_dung', 'POS Cake ngừng đồng bộ', 'pos', 'nguy', vi_sao='Đơn mới, trạng thái giao và số tồn đang đứng yên, mọi số trên CRM đều cũ dần.', cach_sua='Mở Kết nối xem lỗi, khóa hỏng thì dán khóa mới.', man='ket-noi', duong='#ket-noi', nguon='pancake')
def pos_dung(db, ng):
    return [dict(khoa='pos:' + t['ids'][0], ten=t['tieu'], ct=t['nd'], tien=0, chu=None, duong=t['duong'], dau=t['ids'][0]) for t in bao_tin._pos_dung(db, bao_tin.Nguoi(db))]


@phep('pos_lech_ngay', 'Số đơn, tiền trong ngày lệch với POS Cake', 'pos', 'nguy', vi_sao='Hai nơi nói hai doanh số khác nhau: có đơn chưa về hoặc sửa một bên.', cach_sua='Mở Đối chiếu POS đúng ngày đó, xem từng đơn lệch.',
      man='pos-doi-chieu', duong='#pos-doi-chieu', nguon='pancake', nguong={'ngay': 30})
def pos_lech_ngay(db, ng):
    d = cau_hinh(db, pc.NGUON + '_doi')
    if not d.get('luc'):
        raise ChuaNguon('Chưa có lượt đối chiếu đêm nào với POS Cake')
    # Mỗi đêm so lại các ngày gần nhất và ghi đè, nên ngày cách lượt cuối từ 2 ngày mà còn lệch là đã lệch ít nhất hai đêm, không phải đơn vừa đổi trong đêm
    # Ngày cũ hơn đợt so lại thì giữ số lúc còn lệch dù hai bên đã khớp, nên không tin được. Đơn lệch thật để lâu đã có chuông Đối chiếu nhắc theo từng đơn
    tu, den = max(cong_ngay(hom_nay(), -ng['ngay']), cong_ngay(d['luc'], -pc.QUET)), cong_ngay(d['luc'], -2)
    return [dict(khoa='ngay:' + r['ngay'], ten=f"Ngày {ngay_vn(r['ngay'])}", ct=f"POS Cake {r['so_pos']} đơn {tien(r['tien_pos'])}, CRM {r['so_crm']} đơn {tien(r['tien_crm'])}", tien=abs(r['tien_pos'] - r['tien_crm']), chu=None,
                 duong=f"#pos-doi-chieu?ky=chon&tu={r['ngay']}&den={r['ngay']}") for r in d.get('ds', []) if tu <= r['ngay'] <= den and (r['so_pos'], r['tien_pos']) != (r['so_crm'], r['tien_crm'])]


@phep('pos_chua_doc', 'Đơn POS Cake mà CRM chưa đọc được', 'pos', 'nguy', vi_sao='Đơn có thật nhưng CRM không thấy: thiếu doanh số và không ai chăm khách.', cach_sua='Mở Kết nối, mục Cần xử lý, điền số điện thoại hoặc sửa ở POS Cake.',
      man='ket-noi', duong='#ket-noi?tab=can', nguon='pancake')
def pos_chua_doc(db, ng):
    ds = rows(db.execute("SELECT shop,ma_ngoai,so,loi FROM nguon_don WHERE nguon=? AND loi NOT IN('',?) ORDER BY luc DESC", (pc.NGUON, pc.BO_QUA)))
    return gon([dict(khoa=f"pos:{r['shop']}:{r['ma_ngoai']}", ten=f"Đơn POS {r['so'] or r['ma_ngoai']}", ct=r['loi'][:200], tien=0, chu=None, duong='#ket-noi?tab=can') for r in ds])


# ---------- Giá ----------
@phep('ban_duoi_von', 'Bán dưới giá vốn', 'kho', 'nguy', vi_sao='Mỗi món bán ra là lỗ ngay, chưa kể phí giao và quảng cáo. So với giá vốn đang khai, không phải giá vốn lúc bán.', cach_sua='Xem lại giá bán, giá vốn của mã. Xả hàng có chủ ý thì bấm Đúng là vậy.',
      man='san-pham', duong='#san-pham', quyen=('cd_gia',), theo_nguoi=True, nguong={'ngay': 30})
def ban_duoi_von(db, ng):
    kq = {}
    for r in lay(db, f'{DON} AND o.created>=? AND d.tang=0 AND d.gia>0 AND s.gia_von>d.gia', (cong_ngay(hom_nay(), -ng['ngay']),), ', d.ma, d.gia, s.gia_von, d.so_luong-d.tra sl', 'JOIN don_dong d ON d.order_id=o.id JOIN san_pham s ON s.ma=d.ma', 'o.id DESC, d.id'):
        g = kq.setdefault(r['id'], dong(r, '', 0))
        g['tien'] += (r['gia_von'] - r['gia']) * max(r['sl'], 0)
        g['ct'] += ('; ' if g['ct'] else '') + f"{r['ma']} bán {tien(r['gia'])}, vốn {tien(r['gia_von'])}"
    return gon(sorted(kq.values(), key=lambda d: -d['tien']))


@phep('gia_khac_pos', 'Giá bán CRM khác giá POS Cake', 'kho', 'goi_y', vi_sao='Lên đơn ở hai nơi ra hai giá. Hai bên cùng tính theo mẫu có giá cao nhất của mã, đúng cách CRM lấy giá về.', cach_sua='Cố ý đặt giá riêng ở CRM thì bấm Đúng là vậy, không thì sửa cho khớp.',
      man='san-pham', duong='#san-pham', quyen=('cd_gia',), nguon='pancake')
def gia_khac_pos(db, ng):
    ds = rows(db.execute('SELECT s.ma, s.gia, p.gia pos FROM san_pham s JOIN pos_sp p ON p.ma=s.ma WHERE s.dang_ban=1 AND p.dang_ban=1 AND s.gia>0 AND p.gia>0 AND s.gia<>p.gia ORDER BY ABS(s.gia-p.gia) DESC, s.ma'))
    return gon([dict(khoa='ma:' + r['ma'], ten=f"Mã {r['ma']}", ct=f"CRM {tien(r['gia'])}, POS Cake {tien(r['pos'])}", tien=0, chu=None) for r in ds])


# ---------- Tồn kho ----------
def _ton(db):
    """Các mẫu hàng còn bán mà khóa xem được số ở mọi kho. Chưa có số, hoặc cửa hàng chưa nhập tồn, thì là chưa có nguồn chứ không phải hết hàng."""
    from .. import api_pos_kho as kho
    th = kho._tinh_hinh(db)[0]
    if not th['co']:
        raise ChuaNguon('Chưa lấy được số tồn từ POS Cake')
    if th['chua_nhap']:
        raise ChuaNguon('POS Cake chưa nhập tồn kho cho sản phẩm nào')
    an = {r[0] for r in db.execute('SELECT DISTINCT bt FROM pos_ton WHERE an=1')}
    return [b for b in kho._bien_the(db) if b['biet'] and not b['ngung'] and b['id'] not in an]


def _ten(b):
    return ' '.join(t for t in (b['crm'] or b['ma_sp'] or b['ma'], b['mau'], b['size'], b['khac']) if t) or 'Mẫu không tên'


@phep('ton_am', 'Tồn kho âm', 'kho', 'canh', vi_sao='Đã bán nhiều hơn số có trong sổ: hoặc quên nhập kho, hoặc sắp phải báo khách hết hàng.', cach_sua='Kiểm hàng thật rồi nhập kho ở POS Cake.', man='pos-kho', duong='#pos-kho', nguon='pancake')
def ton_am(db, ng):
    return gon([dict(khoa='bt:' + b['id'], ten=_ten(b), ct=f"Âm {b['no']} cái", tien=0, chu=None) for b in sorted(_ton(db), key=lambda b: (-b['no'], b['id'])) if b['no'] > 0])


@phep('thieu_hang', 'Đơn chờ giao nhiều hơn hàng có trong kho', 'kho', 'nguy', vi_sao='Khách đã đặt mà kho không đủ để gửi, để lâu khách hủy.', cach_sua='Đặt thêm hàng, hoặc gọi khách đổi mẫu.', man='pos-kho', duong='#pos-kho?tt=het', nguon='pancake')
def thieu_hang(db, ng):
    luat, bt = du_an.luat(), du_an.D['bien_the']
    khai = {r['ma']: {k: json.loads(r[k] or '[]') for k in ('mau_sac', 'size')} for r in db.execute('SELECT ma,mau_sac,size FROM san_pham')}
    co = {}  # viết màu, size của POS Cake giống trên đơn, như màn Trợ lý xem tồn một mã
    for b in _ton(db):
        if b['crm'] in khai:
            g = co.setdefault((b['crm'], *(luat.chuan_bien_the(k, b[c], khai[b['crm']][k]) if b[c] and k in bt else '' for k, c in (('mau_sac', 'mau'), ('size', 'size')))), [0, 0])
            g[0] += b['that']  # hàng có thật: số bán được đã trừ sẵn các đơn đang chờ
            g[1] += b['ve']
    kq = []
    for r in db.execute(f"""SELECT d.ma, d.mau_sac, d.size, SUM(d.so_luong-d.tra) can, COUNT(DISTINCT o.id) so FROM orders o JOIN don_dong d ON d.order_id=o.id LEFT JOIN don_pos p ON p.order_id=o.id
            WHERE o.status=? AND NOT {CHUA_LEN} AND COALESCE(p.tt_goc,0)<>? GROUP BY 1,2,3""", (pc.CHO, TRU_KHO)):
        ton = co.get((r['ma'], r['mau_sac'], r['size']))
        if ton and r['can'] > max(ton[0], 0):
            kq.append((ton[0] - r['can'], dict(khoa=f"thieu:{r['ma']}|{r['mau_sac']}|{r['size']}", ten=' '.join(t for t in (r['ma'], r['mau_sac'], r['size']) if t), tien=0, chu=None,
                                               ct=f"{r['so']} đơn cần {r['can']} cái, kho có {ton[0]}" + (f", đang hoàn về {ton[1]}" if ton[1] > 0 else ''))))
    return gon([d for _, d in sorted(kq, key=lambda x: (x[0], x[1]['khoa']))])


@phep('hang_nam_lau', 'Hàng nằm kho lâu không bán được', 'kho', 'goi_y', vi_sao='Vốn nằm chết trong kho, càng để lâu càng khó bán. Tính theo cả mã: mã còn bán được một màu, size thì không báo. Gợi ý nhập tính theo từng màu, size nên số có thể khác.', cach_sua='Lên chương trình xả, ghép combo, hoặc ngừng bán mã đó.', man='pos-kho', duong='#pos-kho', nguon='pancake', nguong={'ngay': 60})
def hang_nam_lau(db, ng):
    con = {}
    for b in _ton(db):
        if b['crm'] and b['that'] > 0:
            con[b['crm']] = con.get(b['crm'], 0) + b['that']
    # Chỉ xét mã từng bán: mã chưa có đơn nào có thể là hàng mới về, CRM không ghi ngày tạo mã nên không phân biệt được
    cuoi = db.execute(f"""SELECT d.ma, MAX(o.created) luc FROM don_dong d JOIN orders o ON o.id=d.order_id JOIN san_pham s ON s.ma=d.ma WHERE s.dang_ban=1 AND s.ngay_ve<? AND o.{CON_HIEU_LUC} GROUP BY d.ma HAVING luc<?""",
                      (cong_ngay(hom_nay(), -ng['ngay']),) * 2)
    ds = [dict(khoa='ma:' + r['ma'], ten=f"Mã {r['ma']}", ct=f"Còn {con[r['ma']]} cái, đơn gần nhất {so_ngay(r['luc'])} ngày trước", tien=0, chu=None, dau='lau') for r in cuoi if r['ma'] in con]
    return gon(sorted(ds, key=lambda d: (-con[d['khoa'][3:]], d['khoa'])))


# ---------- Khai sản phẩm còn thiếu ----------
def _ma(db, dk, ct):
    return gon([dict(khoa='ma:' + r[0], ten=f'Mã {r[0]}', ct=ct, tien=0, chu=None) for r in db.execute(f'SELECT ma FROM san_pham WHERE {dk} ORDER BY thu_tu, ma')])


@phep('thieu_gia_von', 'Mã đang bán chưa có giá vốn', 'cau_hinh', 'canh', vi_sao='Thiếu giá vốn thì lãi, điểm hòa vốn quảng cáo và phép Bán dưới giá vốn đều bỏ sót mã này.', cach_sua='Mở Sản phẩm, điền giá vốn.', man='san-pham', duong='#san-pham?loc=ban', quyen=('cd_gia',))
def thieu_gia_von(db, ng):
    return _ma(db, 'dang_ban=1 AND COALESCE(gia_von,0)=0', 'Chưa có giá vốn')


@phep('gia_chua_duyet', 'Mã đang bán có giá chưa duyệt', 'cau_hinh', 'canh', vi_sao='Sale không lên đơn được mã chưa duyệt giá.', cach_sua='Mở Sản phẩm, xem giá rồi bấm duyệt.', man='san-pham', duong='#san-pham?loc=chua_duyet', quyen=('cd_gia',))
def gia_chua_duyet(db, ng):
    from ..api_san_pham import LOC_SP
    return _ma(db, LOC_SP['chua_duyet'], 'Giá chưa được duyệt')


@phep('sp_chua_khop', 'Mẫu hàng POS Cake chưa khớp mã CRM', 'cau_hinh', 'canh', vi_sao='Đơn có mẫu này vẫn vào CRM nhưng thiếu dòng món, nên báo cáo sản phẩm thiếu.', cach_sua='Mở Kết nối, mục Sản phẩm, chọn mã CRM hoặc chọn Không theo dõi.',
      man='ket-noi', duong='#ket-noi?tab=sp', nguon='pancake')
def sp_chua_khop(db, ng):
    return gon([dict(khoa='sp:' + r['ma_ngoai'], ten=r['ten'] or f"Mẫu {r['ma_ngoai']}", ct='Chưa chọn mã CRM', tien=0, chu=None) for r in db.execute("SELECT ma_ngoai,ten FROM sp_ngoai WHERE nguon=? AND ma='' ORDER BY ten, ma_ngoai", (pc.NGUON,))])
