"""Chỗ đang kẹt mà bốn nhóm chat đội AI phải báo, rút từ số thật của phần mềm: Phòng Công nghệ, Marketing, Media, Quảng cáo. Chỉ đọc, không gọi AI. nv_ai_giao.py đem giao cho người phụ trách.

Mỗi việc: khoa (cùng khóa là cùng một việc), ma (agent gợi ý cách làm, không phải người làm), ten (nói bằng số, không kèm tên dự án), cach, dich (đường mở), so (số đo), dem (so là số đếm; không thì so chỉ là có hay không), gap, da (mã dự án, trống là việc chung của đội), luc (giờ đo, trống là vừa đo).
Chỉ có chỗ kẹt thật. Việc gợi ý chung chung cho agent đang trống đã bỏ hẳn, chủ dự án dặn 02/01/2027.
so = 0 nghĩa là vừa đo và đã hết. KHÔNG đo được (dự án không trả lời, thiếu ngày, số cũ, vai chưa nạp) thì không sinh ra việc đó: khóa vắng mặt thì việc cũ giữ nguyên, không coi là đã xong."""
import datetime as dt

from . import doi_marketing, doi_media, doi_quang_cao, len_ban, nen, phong_claude as P, phong_marketing as PM, phong_quang_cao as PQ, nv_ai_ca_cn as CN

DOI = {'mkt': doi_marketing, 'media': doi_media, 'qc': doi_quang_cao}
VAI = {v['ma']: v | {'doi': k} for k, D in DOI.items() for v in D.VAI}
TRUONG = {'cn': 'truong', 'mkt': 'mkt-truong', 'media': 'media-truong', 'qc': 'qc-truong'}
SOAT = {'cn': ('pho-chat-luong', 'truong'), 'mkt': ('mkt-kiem-duyet', 'mkt-truong'), 'media': ('media-kiem-hinh', 'media-truong'), 'qc': ('qc-soat', 'qc-truong')}
HONG, CU = 3, 60  # nhánh hỏng giao mới tối đa; số GitHub cũ quá chừng này phút thì coi như chưa đo


def nguoi_soat(doi, ma):
    """Không ai tự soát việc mình."""
    a, b = SOAT[doi]
    return b if ma == a else a


def _v(khoa, ma, so, ten, cach, dich, gap=0, da='', luc=''):
    return {'khoa': khoa, 'ma': ma, 'so': int(so or 0), 'dem': not isinstance(so, bool), 'ten': ten, 'cach': cach, 'dich': dich, 'gap': gap, 'da': da, 'luc': luc}


def _vai(doi, da, so):
    """Lượt trợ lý của từng agent trong dự án: bản chờ duyệt, lượt hỏng."""
    o, co, ds = f'/{da}/#tro-ly-cm', so['vai'], []
    for v in DOI[doi].VAI:
        n = co.get(v['ma'])
        if not n:
            continue
        k = f"da:{da}:{v['ma']}:"
        ds += [_v(k + 'hong', v['ma'], n['hong'], f"{n['hong']} lượt chạy của {v['nguoi']} (AI) bị dừng trong 7 ngày", 'Mở ra xem lý do rồi chạy lại bước đó', o + '?tab=luot&tt=hong&cua=het', 1),
               _v(k + 'cho', v['ma'], n['cho'], f"{n['cho']} bản của {v['nguoi']} (AI) đang chờ người duyệt", 'Người có quyền đọc bản chốt, duyệt hoặc trả lại kèm góp ý', o + '?tab=duyet')]
    thieu = sum(v['ma'] not in co for v in DOI[doi].VAI)
    return ds + [_v(f'da:{da}:thieu', TRUONG[doi], thieu, f'Dự án còn thiếu {thieu} vai của đội', 'Vào Kho bối cảnh, bấm Nhập gói', o + '?tab=kho')]


def _mkt(da, so, kh):
    o, b = f'/{da}/#', so and so['bai']
    ds = [_v('kh:tre', 'mkt-cham-khach', kh['tre'], f"{kh['tre']} khách để lại tin quá một ngày chưa ai liên hệ", 'Gọi hoặc nhắn ngay, rồi đổi tình trạng', '/admin#khach-web', 1)]
    return ds + ([_v(f'da:{da}:bai-tre', 'mkt-bien-tap', so['tre'], f"{so['tre']} bài quá ngày đăng mà chưa đăng", 'Đăng bù hoặc dời ngày', o + 'lich-noi-dung', 1),
                  _v(f'da:{da}:bai-cho', 'mkt-kiem-duyet', b[3], f'{b[3]} bài đang chờ duyệt', 'Soát lỗi số liệu, lời hứa quá, rồi để người duyệt bấm', o + 'lich-noi-dung'),
                  _v(f'da:{da}:cd', 'mkt-chien-luoc', not so['cd'][1], 'Chưa có chiến dịch nào đang chạy', 'Mở Chiến dịch, tạo mới hoặc bấm bắt đầu', o + 'chien-dich'),
                  _v(f'da:{da}:lich', 'mkt-bien-tap', not b[4], 'Chưa có bài nào lên lịch đăng', 'Chọn ý trong Lịch nội dung, viết và đặt ngày', o + 'lich-noi-dung'),
                  _v(f'da:{da}:kpi', 'mkt-do-luong', so['kpi']['co'] - so['kpi']['dat'], f"{so['kpi']['co'] - so['kpi']['dat']} trên {so['kpi']['co']} chỉ số tháng này chưa đạt", 'Xem chỉ số nào hụt, nêu ba việc phải đổi', '/admin#phong-marketing')] if so else [])


def _media(da, so):
    if not so:
        return []
    o, v = f'/{da}/#phong-media', so['video']
    b = v['buoc']
    return [_v(f'da:{da}:v-tre', 'media-dang-kenh', v['tre'], f"{v['tre']} video quá hạn đăng", 'Xem đang chờ ở bước nào, dời hạn hoặc làm gấp', o, 1),
            _v(f'da:{da}:v-chi', 'media-canh-ai', v['cho_chi'], f"{v['cho_chi']} lệnh tạo cảnh chờ duyệt chi", 'Người duyệt chi xem dự toán rồi duyệt hoặc hủy', o),
            _v(f'da:{da}:v-de', 'media-bien-kich', b[0] + b[1], f'{b[0] + b[1]} video đang ở bước đề bài, kịch bản', 'Viết nhiều câu mở đầu rồi gửi duyệt', o),
            _v(f'da:{da}:v-kb', 'media-dao-dien', b[2], f'{b[2]} kịch bản chờ duyệt', 'Soát phân cảnh, để người duyệt bấm', o),
            _v(f'da:{da}:v-lam', 'media-dung-phim', b[3], f'{b[3]} video đang làm', 'Lên bảng dựng, đủ phụ đề và khổ xuất', o),
            _v(f'da:{da}:v-xem', 'media-kiem-hinh', b[4], f'{b[4]} video chờ duyệt', 'Soát bản quyền, số liệu, chữ bị che', o),
            _v(f'da:{da}:v-trong', 'media-soi-kenh', not sum(b), 'Chưa có đề bài video nào', 'Chọn một mẫu đáng học, tạo đề bài đầu tiên', o)]


def _qc(ds):
    ra = []
    for o in ds:
        if o['loi']:
            continue
        v, a, k, n = o['viec'], o['nay'], f"qc:{o['ma']}:", len(ra)
        if v:
            ra.append(_v(k + 'duyet', 'qc-ke-hoach', v['cho_duyet'], f"{v['cho_duyet']} camp chờ duyệt kế hoạch", 'Đọc từng camp, người có quyền duyệt trong trần chi', o['dich_duyet']))
        if v or a:
            ra.append(_v(k + 'cu', 'qc-gan-ma', bool(o['cu']), 'số quảng cáo đã cũ', 'Lấy số mới trước khi quyết tăng hay tắt', o['dich']))
        if a and not o['cu']:  # số đã cũ thì không biết camp nào còn nên tắt, nên tăng
            ra.append(_v(k + 'thieu', 'qc-gan-ma', PQ.KY - o['du'], f"thiếu tiền chi của {PQ.KY - o['du']} trên {PQ.KY} ngày", 'Nhập hoặc lấy đủ tiền chi, chưa đủ thì đừng kết luận lãi lỗ', o['dich']))
        if a and not o['cu'] and o['du'] >= PQ.KY and a.get('chi') and a.get('hoa_von') and a.get('roas') is not None:
            ra.append(_v(k + 'hoa-von', 'qc-lai-that', a['roas'] < a['hoa_von'], 'quảng cáo 7 ngày dưới mức hòa vốn', 'Tìm mã hàng, camp kéo xuống, so với lãi sau hoàn', o['dich'], 1))
        if v and not o['cu']:
            ra += [_v(k + 'cat', 'qc-truc-so', v['nhom']['cat'], f"{v['nhom']['cat']} camp nên tắt hoặc giảm tiền", 'Đọc lý do từng camp, người giữ quảng cáo bấm', o['dich_viec'], 1),
                   _v(k + 'tang', 'qc-nhan-ban', v['nhom']['tang'], f"{v['nhom']['tang']} camp đáng tăng tiền", 'Tăng từng bước, xem lại trần chi trước', o['dich_viec'])]
        ra[n:] = [i | {'da': o['ma']} for i in ra[n:]]
    return ra


def _loi_mo():
    from . import so_loi
    c = so_loi.mo()
    try:
        return c.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi'").fetchone()[0]
    finally:
        c.close()


def _cn():
    from . import pl_github
    d, o = nen.db(), '/admin#'
    yc = P.yeu_cau()  # cùng số với Phòng Claude: việc sổ đã ghi xong hay đang có người làm thì không tính
    moi, hang, kd, loi = yc['moi'], yc['duyet'], d.execute("SELECT COUNT(*) FROM kd_muc WHERE tt='chu'").fetchone()[0], _loi_mo()
    (gl, vuong), s = P.golive_nay(P.cac_ban()), pl_github.da_biet()
    ds = []
    if len_ban.tinh_trang():
        ds += [_v(f"gl:{gl['cho']}", 'dua-len', bool(gl['cho']), f"Bản {gl['cho']} đã kiểm xong, chờ Chủ hệ thống duyệt đưa lên", 'Đọc ghi chú bản rồi bấm Duyệt', o + 'suc-khoe', 1),
               _v('gl:vuong', 'dua-len', bool(vuong), 'Lần đưa lên gần nhất đang vướng', 'Mở Sức khỏe hệ thống xem vướng ở bước nào', o + 'suc-khoe', 1)]
        ds += [_v(r[0], 'dua-len', False, '', '', '') for r in d.execute("SELECT khoa FROM ai_ca WHERE doi='cn' AND khoa GLOB 'gl:[0-9]*' AND tt IN('lam','soat')") if r[0] != ds[0]['khoa']]  # bản cũ đã lên
    ds += [_v('yc:moi', 'phan-tich-nghiep-vu', moi, f'{moi} yêu cầu đang chờ duyệt', 'Đọc, gộp việc trùng, để Chủ hệ thống duyệt', o + 'so-yeu-cau?tab=duyet'), _v('yc:hang', 'dieu-phoi', hang, f'{hang} việc đã duyệt, chờ đội nhận', 'Xếp thứ tự, giao đội theo mức gấp', o + 'phong-lap-trinh?the=dau-vao'),
           _v('kd:chu', 'pho-chat-luong', kd, f'{kd} lỗi soi ban đêm chờ duyệt sửa', 'Xem từng mục, chọn rồi bấm Giao sửa', o + 'phong-lap-trinh?the=kiem-dem&tt=chu'), _v('loi:mo', 'kiem-thu', loi, f'{loi} lỗi thật đang mở trong Sổ lỗi', 'Làm lại từng lỗi, xếp lỗi nhiều người gặp lên trước', o + 'so-loi')]
    ds += CN.them(_v)
    if s.get('loi') or (luc := s.get('kiem_luc', '')) < (dt.datetime.now() - dt.timedelta(minutes=CU)).isoformat():
        return ds
    ds += [v | {'luc': luc} for v in CN.nhanh(_v, s, pl_github._nhanh(s))]
    # Nhánh đang chạy kiểm lại thì chưa biết kết quả. gap -1: chỉ theo việc đã giao, không giao mới
    hong = 0
    for k, n in sorted(pl_github._nhanh(s).items(), key=lambda r: r[1]['luc'], reverse=True):
        if n['kq'] in ('dat', 'hong'):
            hong += n['kq'] == 'hong'
            m = k.removeprefix('viec/')
            ds.append(_v(f'nh:{m}', 'kiem-thu', n['kq'] == 'hong', f'Nhánh {m} kiểm chưa đạt trên GitHub', 'Đọc phép kiểm hỏng, trả lại người viết', o + 'phong-lap-trinh', 1 if hong <= HONG and n['luc'] >= nen.lui_ngay(3) else -1, luc=luc))
    return ds


def nha():
    """Dự án của đội Marketing, Media, luôn là một: dự án NHA; chưa có thì dự án Dịch vụ lập sớm nhất."""
    ds = PM.cac_du_an()
    return next((x for x in ds if x['ma'] == PM.NHA), None) or min(ds, key=lambda x: x['id'], default=None)


def _nha():
    """(dự án nhà, số). Không trả lời thì thôi, không lấy dự án khác thế vào."""
    da = nha()
    return (da, PM._hoi(da['ma'])[0] if da['trang_thai'] == 'chay' else None) if da else (None, None)


def do(doi):
    """Mọi việc vừa đo được, kể cả việc đã hết (so = 0). Gọi ngoài ghi() vì có hỏi sang dự án."""
    if doi == 'cn':
        return _cn()
    da, so = _nha()
    ma = da['ma'] if da else ''
    ds = _vai(doi, ma, so) if so else []
    if doi == 'mkt':
        ds += _mkt(ma, so, PM.khach(da['id'] if da else 0))
    elif doi == 'media' and da:
        ds += _media(ma, so)
    return [v | {'da': ma} for v in ds] + (_qc(PQ.so()) if doi == 'qc' else [])
