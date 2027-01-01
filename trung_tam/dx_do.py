"""Số đo làm chứng cứ cho phần Đề xuất làm tiếp. Chỉ đọc: số đo Sức khỏe, Sổ lỗi, cấu trúc mã, Sổ yêu cầu, bài học. Không gọi mạng, không gọi AI.

do() trả {mã: {so, vd}}; nguồn nào đọc không được thì các mã của nguồn đó vắng mặt, màn ghi là chưa đo được chứ không coi là 0."""
import collections
import datetime as dt
import logging

from . import cau_truc, kinh_nghiem as K, nen, so_loi, so_yeu_cau as S, suc_khoe, tri_thuc_bai as B, yc_duyet as Y, yc_tl_ghi
from .nen import bay_gio, lui_ngay, rows
from .tri_thuc import gon, nguyen_nhan

NGAY, IT_LUOT, HONG_IT, HONG_PT, LAU, QUA = 7, 30, 3, 2, 1440, 2  # số ngày nhìn lại; đường ít lượt hơn thì chưa kết luận chậm; lượt hỏng, phần trăm hỏng bắt đầu tính; phút coi là lâu; ngày việc nằm chờ
KY = f'{NGAY} ngày qua'
VD = 4

# mã: (tên, kỳ đo, có từ chừng này là vượt mốc, từ chừng này là nặng, vì sao lấy mốc đó, nguồn, link)
SO_DO = {
    'hong': ('Chức năng có lượt gọi bị hỏng', KY, 1, 5, f'Tính khi hỏng từ {HONG_IT} lượt và từ {HONG_PT}% số lượt, cùng mốc với Kiểm soát lỗi ban đêm', 'Số đo Sức khỏe hệ thống', 'suc-khoe'),
    'loi_mo': ('Lỗi chưa sửa trong Sổ lỗi', KY, 1, 10, 'Lỗi nào cũng nên được sửa hoặc ghi lý do bỏ qua', 'Sổ lỗi', 'so-loi'),
    'loi_nang': ('Lỗi có từ 3 người gặp, hoặc đã sửa mà gặp lại', KY, 1, 1, 'Cùng mốc đỏ của Kiểm soát lỗi ban đêm', 'Sổ lỗi', 'so-loi'),
    'cham': ('Chức năng chậm hơn 0,8 giây', KY, 1, 10, f'95 trong 100 lượt phải nhanh hơn 0,8 giây, chỉ tính chức năng có từ {IT_LUOT} lượt', 'Số đo Sức khỏe hệ thống', 'suc-khoe'),
    'rat_cham': ('Chức năng chậm hơn 2 giây', KY, 1, 3, f'Cùng mốc đỏ của Sức khỏe hệ thống, chỉ tính chức năng có từ {IT_LUOT} lượt', 'Số đo Sức khỏe hệ thống', 'suc-khoe'),
    'canh_bao_lap': ('Cảnh báo lặp lại từ hai lần', KY, 1, 3, 'Lặp lại nghĩa là lần trước chưa xử lý tận gốc', 'Giám sát máy chủ', 'suc-khoe?the=on-dinh'),
    'tu_choi': ('Chức năng từ chối từ 2 nhân viên trở lên', KY, 1, 5, 'Một người có thể bấm nhầm, hai người trở lên là giao diện mời bấm sai', 'Bảo mật hôm nay', 'suc-khoe'),
    'loi_man': ('Lỗi màn hình chưa sửa', KY, 1, 5, 'Không tính lỗi do mạng của người dùng chập chờn', 'Sổ lỗi, phần trình duyệt', 'so-loi'),
    'loi_man_nhieu': ('Lỗi màn hình có từ 3 người gặp', KY, 1, 1, 'Ba người cùng gặp thì không còn là chuyện riêng của một máy', 'Sổ lỗi, phần trình duyệt', 'so-loi'),
    'hay_loi': ('Tệp đã phải sửa lỗi từ 5 lần', 'Cả lịch sử mã', 1, 10, 'Cùng mốc với Cấu trúc mã', 'Cấu trúc mã, lịch sử Git', 'cau-truc'),
    'chua_kiem': ('Đường gọi chưa có phép kiểm', 'Bản đang chạy', 1, 20, 'Đường nào cũng phải có phép kiểm', 'Cấu trúc mã', 'cau-truc'),
    'nong': ('Tệp quá 300 dòng mà sửa từ 12 lần', 'Cả lịch sử mã', 1, 10, 'Quy tắc dự án: tệp không quá 300 dòng', 'Cấu trúc mã, lịch sử Git', 'cau-truc'),
    'dai': ('Tệp quá 300 dòng', 'Bản đang chạy', 1, 50, 'Quy tắc dự án: tệp không quá 300 dòng', 'Cấu trúc mã', 'cau-truc'),
    'vong': ('Nhóm tệp gọi vòng nhau', 'Bản đang chạy', 1, 5, 'Quy tắc dự án: các lớp chỉ gọi một chiều', 'Cấu trúc mã', 'cau-truc'),
    'nguoc': ('Chỗ nghiệp vụ gọi ngược ra màn', 'Bản đang chạy', 1, 15, 'Quy tắc dự án: các lớp chỉ gọi một chiều', 'Cấu trúc mã', 'cau-truc'),
    'lap': ('Tệp có hỏi dữ liệu trong vòng lặp', 'Bản đang chạy', 1, 30, 'Quy tắc dự án: không hỏi dữ liệu trong vòng lặp', 'Cấu trúc mã', 'cau-truc'),
    'nhieu_ghi': ('Bảng có từ 5 tệp cùng ghi', 'Bản đang chạy', 1, 10, 'Cùng mốc với Cấu trúc mã', 'Cấu trúc mã', 'cau-truc'),
    'mo_lau': (f'Việc đã duyệt nằm quá {QUA} ngày chưa xong', 'Ngay lúc này', 1, 10, 'Phần lớn việc trong Sổ xong trong ngày', 'Sổ yêu cầu, Duyệt việc', 'so-yeu-cau?tab=duyet'),
    'lau': ('Việc mất hơn một ngày mới xong', KY, 1, 10, 'Phần lớn việc trong Sổ xong trong ngày', 'Sổ yêu cầu', 'so-yeu-cau'),
    'cho': ('Việc phải chờ kiểm, chờ phiên khác, chờ duyệt', KY, 5, 20, 'Vài việc phải chờ là bình thường, nên bắt đầu tính từ 5', 'Sổ yêu cầu', 'so-yeu-cau'),
    'sai_gd': ('Việc phải làm lại vì giao diện chưa ưng', 'Từ đầu Sổ', 2, 8, 'Một lần là chuyện thường, từ hai lần là thiếu bước', 'Sổ yêu cầu', 'suc-khoe?the=tri-thuc&phan=lenh'),
    'chua_chan': ('Bài học máy chưa tự chặn được', 'Mọi bài đã ghi', 1, 10, 'Quy tắc dự án: cố để máy tự chặn', 'Bài học', 'phong-lap-trinh?the=kinh-nghiem'),
    'hoc_lap': ('Bài học đã gặp lại từ hai ngày khác nhau', 'Mọi bài đã ghi', 1, 3, 'Gặp lại nghĩa là cách chặn cũ chưa đủ', 'Bài học', 'phong-lap-trinh?the=kinh-nghiem'),
}


def _kq(ds, vd):
    return {'so': len(ds), 'vd': [' '.join(str(vd(r)).split())[:160] for r in ds[:VD]]}


def _giay(ms):
    return f'{ms / 1000:.1f}'.replace('.', ',') + ' giây'


def suc_khoe_do(ten):
    """Số đo đường gọi, lượt từ chối, cảnh báo. ten: {mã dự án: tên}."""
    c, tu = suc_khoe.mo(), lui_ngay(NGAY)[:13]
    try:
        duong = [r for r in suc_khoe._toc(c, tu)['duong'] if 'Tệp giao diện' not in r['duong']]
        cam = rows(c.execute('SELECT duong,COUNT(DISTINCT tk) n,SUM(lan) lan FROM tu_choi WHERE gio>=? GROUP BY duong HAVING n>=2 ORDER BY n DESC,lan DESC,duong', (tu,)))
        bao = rows(c.execute('SELECT tieu,COUNT(*) lan,MAX(mo) cuoi FROM canh_bao WHERE mo>=? GROUP BY khoa HAVING lan>=2 ORDER BY lan DESC,khoa', (lui_ngay(NGAY),)))
    finally:
        c.close()
    noi = lambda r: f"{r['duong']} ({ten.get(r['ma'], r['ma'])})"  # noqa: E731
    hong = sorted((r for r in duong if r['hong'] >= HONG_IT and 100 * r['hong'] >= HONG_PT * r['lan']), key=lambda r: -r['hong'])
    cham = sorted((r for r in duong if r['lan'] >= IT_LUOT and (r['p95'] or 0) > suc_khoe.CHAM), key=lambda r: -r['p95'])
    chu_cham = lambda r: f"{noi(r)}: 5% lượt chậm nhất từ {_giay(r['p95'])}, {r['lan']} lượt"  # noqa: E731
    return {'hong': _kq(hong, lambda r: f"{noi(r)}: hỏng {r['hong']} trong {r['lan']} lượt"), 'cham': _kq(cham, chu_cham), 'rat_cham': _kq([r for r in cham if r['p95'] > suc_khoe.RAT_CHAM], chu_cham),
            'tu_choi': _kq(cam, lambda r: f"{r['duong']}: {r['n']} người, {r['lan']} lượt"), 'canh_bao_lap': _kq(bao, lambda r: f"{r['tieu']}: {r['lan']} lần")}


def so_loi_do(ten):
    c = so_loi.mo()
    try:
        ds = so_loi.ds_loi(c, 'mo', '', lui_ngay(NGAY))
    finally:
        c.close()
    # Câu lỗi do máy người dùng gửi lên nên không đưa vào chứng cứ, chỉ nêu số trong Sổ lỗi, loại và chỗ gặp
    chu = lambda r: f"Lỗi số {r['id']}, {r['loai']}{' ở ' + r['noi'] if r['noi'] else ''} ({ten.get(r['ma'], r['ma'])}): {r['lan']} lần{', %d người' % r['nguoi'] if r['nguoi'] else ''}{', đã sửa mà gặp lại' if r['tt'] == 'tai_phat' else ''}"  # noqa: E731
    ds.sort(key=lambda r: (r['tt'] != 'tai_phat', -r['nguoi'], -r['lan'], r['id']))
    man = [r for r in ds if r['nguon'] == 'trinh-duyet' and r['loai'] not in so_loi.MANG and not so_loi._MANG.search(r['loi'])]
    may = [r for r in ds if r['nguon'] != 'trinh-duyet']
    return {'loi_mo': _kq(may, chu), 'loi_nang': _kq([r for r in may if r['nguoi'] >= 3 or r['tt'] == 'tai_phat'], chu), 'loi_man': _kq(man, chu), 'loi_man_nhieu': _kq([r for r in man if r['nguoi'] >= 3], chu)}


def ma_do(_):
    """Từ bản đồ mã đã có sẵn. Chưa đọc xong lần đầu thì vắng mặt, lần mở sau có."""
    d = cau_truc.doc()[0]
    if not d:
        return {}
    git = cau_truc.doc_git()
    bo = {k for k, can in (('hay_loi', 'tep'), ('nong', 'tep'), ('chua_kiem', 'kiem')) if not git.get(can)}  # gói mã thiếu lịch sử Git thì chưa biết, không phải bằng 0
    return {p['k']: {'so': p['so'], 'vd': [f"{r['tep']}{': ' + r['ct'] if r['ct'] else ''}"[:160] for r in p['ds'][:VD]]} for p in d['phep'] if p['k'] in SO_DO and p['k'] not in bo}


def so_do(_):
    tu, ds = lui_ngay(NGAY)[:10], [d for d in S.doc() if d['kieu'] != 'tu_hoc']
    viec = {}
    for d in ds:  # nhiều câu nhắc trong một đợt dùng chung kết quả thì là một việc
        viec.setdefault((d['phien'], d['ket_qua']), d)
    viec = sorted(viec.values(), key=lambda d: d['luc'], reverse=True)
    lau = [d for d in viec if d['xong_luc'] and d['xong_luc'][:10] >= tu and S._phut(d) > LAU]
    chu = lambda d: f"{d['id']}: {gon(d['hoi'], 110)}"  # noqa: E731
    het, moc = Y._da_xong() | yc_tl_ghi.ids(), (dt.datetime.fromisoformat(bay_gio()) - dt.timedelta(days=QUA)).isoformat()
    nam = [r for r in rows(nen.db().execute("SELECT id,tieu,hoi,doi FROM yc_muc WHERE tt IN('hang','gui') AND doi<>'' AND doi<? ORDER BY uu,doi,id", (moc,))) if r['id'] not in het]
    return {'lau': _kq(sorted(lau, key=S._phut, reverse=True), lambda d: f"{chu(d)} ({S._phut(d) // 60} giờ)"), 'cho': _kq([d for d in viec if d['loai_vd'] == 'cho' and d['luc'][:10] >= tu], chu),
            'sai_gd': _kq([d for d in viec if d['loai_vd'] == 'hieu' and nguyen_nhan(d['van_de']) == B.NGUYEN_NHAN[0][0]], chu),
            'mo_lau': _kq(nam, lambda r: f"{Y.ma(r['id'])}: {gon(r['tieu'] or r['hoi'], 90)}, từ {r['doi'][8:10]}/{r['doi'][5:7]}")}


def hoc_do(_):
    ds = K.doc()
    return {'chua_chan': _kq([d for d in ds if d['chan']['loai'] != 'kiem'], lambda d: d['loi']), 'hoc_lap': _kq([d for d in ds if len(set(d['lan'])) > 1], lambda d: f"{d['loi']} ({len(set(d['lan']))} ngày)")}


NGUON = (suc_khoe_do, so_loi_do, ma_do, so_do, hoc_do)


def do():
    ten = collections.ChainMap({'trung-tam': 'Trung tâm'}, dict(nen.db().execute('SELECT ma,ten FROM du_an').fetchall()))
    ra = {}
    for f in NGUON:
        try:
            ra |= f(ten)
        except Exception:  # một nguồn hỏng không được làm trắng cả màn; màn ghi là chưa đo được
            logging.warning('Chưa đọc được nguồn %s cho phần đề xuất', f.__name__, exc_info=True)
    return ra
