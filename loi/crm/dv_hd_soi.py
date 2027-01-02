"""Chỗ dễ bỏ sót của hợp đồng: hạn báo trước, phạm vi, người giữ, kỳ chưa ghi, chờ nghiệm thu, làm vượt, phụ lục chưa rà, đợt thanh toán. Chỉ đọc. Gọi qua dv_hd.diem_mu."""
from . import dv_hd as D, dv_hd_ky as K, dv_vuot
from .core import cong_ngay, hom_nay, ngay_vn, rows

GAN = 30          # còn chừng này ngày tới hạn báo trước thì đưa vào chỗ dễ bỏ sót, xa hơn chỉ hiện ở dòng hợp đồng
NHAP_LAU = 30     # bản nháp để quá chừng này ngày thì hỏi lại
KE_TEN = 2        # kể tên chừng này mục, còn lại chỉ đếm


def _ke(ds):
    ten = [f'"{d["ten"]}"' for d in ds[:KE_TEN]]
    return ', '.join(ten) + (f' và {len(ds) - KE_TEN} mục khác' if len(ds) > KE_TEN else '')


def _hop_dong(hd, dk, da_ra, nay):
    """hd: hợp đồng chưa thanh lý; dk: điều khoản đang hiệu lực; da_ra: mã phụ lục đã rà."""
    goc = {}
    for d in dk:
        goc.setdefault(d['goc_id'], []).append(d)
    for h in hd:
        mo = f"#hop-dong?mo={h['id']}"
        con, het, _ = D.con_ngay(h, nay)
        if h['tt'] == K.NHAP:
            if h['tu'] and h['tu'] <= cong_ngay(nay, -NHAP_LAU):
                yield 'cam', f'"{h["ten"]}" ghi bắt đầu từ {ngay_vn(h["tu"])} mà vẫn là bản nháp', mo
            continue
        if K.lac_goc(h):
            yield 'cam', f'Phụ lục "{h["ten"]}" vẫn ghi {K.TT[h["tt"]].lower()} trong khi hợp đồng gốc {"còn là bản nháp" if h["cha_tt"] == K.NHAP else "đã hết hạn, thanh lý"}', mo
            continue
        if con is not None and h['tt'] == K.HIEU_LUC and h['loai'] != 'bb':
            if het < 0:
                yield 'do', f'"{h["ten"]}" đã hết hạn {-het} ngày mà vẫn để hiệu lực. Gia hạn hoặc thanh lý', mo
            elif con < 0:
                yield 'do', f'"{h["ten"]}" đã qua hạn báo trước {-con} ngày, còn {het} ngày là hết', mo
            elif con <= GAN or h['loai'] == 'hd' and het <= D.GIA_HAN:
                yield 'cam', f'"{h["ten"]}" còn {con} ngày để báo gia hạn hoặc dừng', mo
        if h['tt'] != K.HIEU_LUC:
            continue
        if h['loai'] == 'pl':
            if h['id'] not in da_ra:
                yield 'cam', f'Phụ lục "{h["ten"]}" chưa rà điều khoản cũ bị ảnh hưởng', mo
            if h['den'] and h['cha_den'] and h['den'] > h['cha_den']:
                yield 'cam', f'Phụ lục "{h["ten"]}" kéo dài tới {ngay_vn(h["den"])} nhưng hợp đồng gốc ghi hết {ngay_vn(h["cha_den"])}', mo
        if h['loai'] != 'hd':
            continue
        co = {d['nhom'] for d in goc.get(h['id'], [])}
        if 'pham_vi' not in co:
            yield 'do', f'"{h["ten"]}" chưa có điều khoản phạm vi, không biết việc nào là ngoài hợp đồng', mo
        if thieu := [K.NHOM[n].lower() for n in D.NEN_CO if n not in co]:
            yield 'cam', f'"{h["ten"]}" chưa ghi điều khoản {", ".join(thieu)}', mo
        if trong := [t for k, t in (('ky', 'ngày ký'), ('den', 'ngày hết hạn'), ('link', 'link bản đã ký'), ('lam_id', 'người theo dõi')) if not h[k]]:
            yield 'cam', f'"{h["ten"]}" chưa có {", ".join(trong)}', mo


def _dieu_khoan(db, dk, theo):
    tab = '#hop-dong?tab=dk&loc='
    mat = [d for d in theo.values() if d['thay_boi'] and d['hd_tt'] == K.HIEU_LUC and (m := theo[d['thay_boi']])['hd_tt'] != K.HIEU_LUC and not m['thay_boi']]
    if mat:
        yield 'do', f'{len(mat)} điều khoản không còn bản nào hiệu lực vì phụ lục thay nó đã dừng hoặc hết hạn: {_ke(mat)}', f"#hop-dong?dk={mat[0]['id']}"
    cho = [v for v in dv_vuot.tat(db, (dk, theo)) if not v['quyet']]
    vuot = {v['ma'] for v in cho if v['loai'] == 'ky'}  # đã quyết nhận, từ chối, báo phí thì thôi nhắc
    for loc, muc, ds, chu in (('thieu', 'do', [d for d in dk if d['chua_ghi']], 'cam kết có kỳ đã qua chưa ghi đã giao bao nhiêu'), ('thieu', 'do', [d for d in dk if d['thieu']], 'cam kết giao thiếu ở kỳ đã qua'),
                              ('cho_nt', 'cam', [d for d in dk if d['lau']], f'cam kết chờ nghiệm thu quá {K.CHO_NT} ngày làm việc. Không trả lời không phải là đã nghiệm thu'), ('khong_giu', 'cam', [d for d in dk if K.cam_ket(d) and K.thieu_nguoi(d)], 'cam kết chưa có người giữ'),
                              ('vuot', 'cam', [d for d in dk if d['id'] in vuot], 'cam kết đang làm vượt khối lượng, cần phụ lục hoặc bớt việc')):
        if ds:
            yield muc, f'{len(ds)} {chu}: {_ke(ds)}', tab + loc if loc == 'khong_giu' else '#hop-dong?tab=vuot' if loc == 'vuot' else f'#hop-dong?tab=ky&loc={loc}'
    pv = [d for d in dk if d['nhom'] == 'pham_vi' and d['ben'] != 'khach']
    if pv:
        co = {i for (i,) in db.execute('SELECT DISTINCT dk_id FROM dv_hm WHERE bo=0 AND dk_id IS NOT NULL')}
        if trong := [d for d in pv if not co & {c['id'] for c in K.chuoi_ban(d, theo, True)}]:
            yield 'cam', f'{len(trong)} điều khoản phạm vi chưa có hạng mục nào làm: {_ke(trong)}', tab + 'chua_viec'
        if n := sum(v['loai'] == 'hm' for v in cho):  # cùng điều kiện với tab Vượt phạm vi: bỏ việc khách làm, việc đã có người quyết
            yield 'cam', f'{n} hạng mục đang mở chưa gắn điều khoản, có thể đang làm ngoài hợp đồng', '#hop-dong?tab=vuot&loai=hm'


def _tien(db, dk, nay):
    """Không kèm con số tiền nào, chỉ nói chỗ lệch."""
    for r in rows(db.execute("""SELECT h.id,h.ten,h.tt,h.tien,COUNT(d.id) so,COALESCE(SUM(d.tien),0) tong,COALESCE(SUM(d.tien IS NULL),0) trong,COALESCE(SUM(d.xong='' AND d.han<>'' AND d.han<?),0) qua,COALESCE(SUM(d.xong='' AND d.han>=? AND d.han<=?),0) sap
            FROM dv_hd h LEFT JOIN dv_dot d ON d.hd_id=h.id AND d.bo=0 WHERE h.bo=0 AND h.tt IN(1,2,3) AND h.loai IN('hd','pl') GROUP BY h.id""", (nay, nay, cong_ngay(nay, GAN)))):
        den = f"#hop-dong?tab=tien&hd_id={r['id']}"
        if r['qua']:
            yield 'do', f'"{r["ten"]}" có {r["qua"]} đợt quá hạn chưa ghi thanh toán', den
        if r['tt'] == 3:  # đã thanh lý: tiền chưa về vẫn phải thu, như chuông; ba chỗ dưới không còn sửa được nữa
            continue
        if r['sap'] and any(d['cho_nt'] or d['thieu'] or d['chua_ghi'] for d in dk if d['hd_id'] == r['id'] or d['goc_id'] == r['id']):
            yield 'cam', f'"{r["ten"]}" sắp tới đợt thanh toán mà còn kỳ chưa nghiệm thu xong, dễ bị giữ tiền', den
        if r['tien'] and r['so'] and not r['trong'] and r['tong'] != r['tien']:
            yield 'cam', f'"{r["ten"]}": tổng các đợt thanh toán khác giá trị hợp đồng', den
        if r['tien'] and not r['so']:
            yield 'cam', f'"{r["ten"]}" có giá trị mà chưa chia đợt thanh toán', den


def diem_mu(db, tien=False):
    nay, hd = hom_nay(), D.dang_chay(db)
    if not any(h['tt'] == K.HIEU_LUC and h['loai'] == 'hd' for h in hd):
        viec = db.execute('SELECT COUNT(*) FROM dv_hm WHERE bo=0 AND tt<3').fetchone()[0]
        ds = [('cam', f'Đang làm {viec} hạng mục mà chưa ghi hợp đồng nào hiệu lực, không biết việc nào trong phạm vi', '#hop-dong')] if viec else []
    else:
        ds = []
    dk, theo, _ = K.tat(db)
    da_ra = {i for (i,) in db.execute("SELECT DISTINCT doi_id FROM dv_nk WHERE loai='hd' AND viec=?", (D.DA_RA,))}
    ds += [*_hop_dong(hd, dk, da_ra, nay), *_dieu_khoan(db, dk, theo), *(_tien(db, dk, nay) if tien else ())]
    return [dict(muc=m, chu=c, duong=d) for m, c, d in sorted(ds, key=lambda v: v[0] != 'do')]
