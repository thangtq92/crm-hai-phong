"""Phòng Media, tự nối bước sau khi người duyệt bấm: kịch bản duyệt xong thì có sẵn lệnh làm video; video duyệt xong thì có sẵn bài NHÁP ở Lịch nội dung (dự án Dịch vụ).

Cổng giữ nguyên: lệnh tốn tiền vẫn nằm ở Chờ duyệt chi, bài nháp vẫn phải duyệt riêng, không có gì tự đăng. Nối không được thì lời duyệt vẫn có hiệu lực, lý do ghi ở Lịch sử của video.
Thứ CRM tự tạo mang dấu tu=1, lich_tu=1 tới khi có người dùng tới. Còn dấu thì người dùng đổi ý được, không phải hủy tay."""
from . import du_an, dv_mkt, media_kq, media_viec
from . import media as M
from .core import Loi, bay_gio, one, sua


def sau_kich_ban(x, v, kb_id):
    """Gọi khi kịch bản vừa được duyệt. Không gửi trần chi, nên công cụ tốn tiền luôn vào Chờ duyệt chi dù người duyệt có quyền chi."""
    try:
        i = media_viec.tao(x, dict(id=v['id'], kb_id=kb_id, viec='dung'))['id']
    except Loi as e:
        return M.nk(x.db, v['id'], None, 'Chưa tự tạo được lệnh làm video', e.msg)
    sua(x.db, 'md_lenh', i, dict(tu=1, boi=v['giu_id'] or v['boi']))  # đứng tên người giữ video để họ hủy được, như lệnh tự tay tạo


def lay_tu(db, bai_id, kb_id, viec):
    """Lệnh CRM tự tạo mà chưa ai dùng tới, cùng kịch bản cùng việc."""
    return one(db.execute("SELECT * FROM md_lenh WHERE bai_id=? AND kb_id=? AND viec=? AND tu=1 AND tt IN('cho_duyet_chi','dang_lam') ORDER BY id DESC LIMIT 1", (bai_id, kb_id, viec)))


def bo_lenh(db, bai_id):
    """Video đã duyệt thì lệnh CRM tự tạo mà chưa ai dùng không còn việc gì để làm."""
    db.execute("UPDATE md_lenh SET tt='huy',tu=0,bao='Video đã duyệt nên không cần nữa',updated=? WHERE bai_id=? AND tu=1 AND tt IN('cho_duyet_chi','cho_tram','dang_lam')", (bay_gio(), bai_id))


def _nguoi_dua(x, v):
    """Bài nháp đứng tên người giữ video nếu họ mở được Lịch nội dung, để người duyệt còn duyệt được bài đó; không thì tên người duyệt, cũng phải đủ hai quyền đó. Không ai đủ thì ném Loi."""
    for u in dict.fromkeys((v['giu_id'], v['boi'], x.user['id'])):
        if u:
            try:
                return dv_mkt.nguoi_goi(x.db, u, 'lich-noi-dung', 'ghi')
            except Loi:
                continue
    raise Loi('Người giữ video và người duyệt chưa được mở Lịch nội dung. Nhờ người có quyền bấm Đưa vào lịch đăng')


def sau_video(x, v, k):
    """Gọi khi phiên bản video vừa được duyệt. Dự án bán lẻ phải chọn kênh đăng nên người dùng vẫn bấm Đưa vào lịch đăng. -> câu báo khi chưa tự tạo được, '' là ổn."""
    if not du_an.DV or k['lich_id']:
        return ''
    try:
        media_kq.tao_bai(_nguoi_dua(x, v), one(x.db.execute('SELECT * FROM md_kq WHERE id=?', (k['id'],))), v, {})
    except Loi as e:
        M.nk(x.db, v['id'], None, 'Chưa tự tạo được bài nháp', e.msg)
        return f'Chưa tự tạo được bài nháp: {e.msg}'
    sua(x.db, 'md_kq', k['id'], dict(lich_tu=1))
    return ''


def rut_bai(x, v, k):
    """Rút lời duyệt video thì bỏ luôn bài nháp CRM tự tạo. Có người sửa, gửi duyệt bài rồi thì không rút nữa."""
    if not k['lich_id']:
        return
    b = one(x.db.execute('SELECT * FROM dv_bai WHERE id=?', (k['lich_id'],))) if du_an.DV and k['lich_tu'] else None
    if not b or not b['bo'] and (b['tt'] >= 3 or b['thiet_ke'] != k['link'] or b['updated'] != b['created']):
        raise Loi('Video này đã vào lịch đăng và bài đó đã có người làm tiếp. Bỏ bài ở lịch trước rồi mới rút lời duyệt', 409)
    sua(x.db, 'dv_bai', b['id'], dict(bo=1, updated=bay_gio()))
    dv_mkt.nk(x.db, 'bai', b['id'], x.user['id'], 'Bỏ bài nháp', 'Video bị rút lời duyệt')
    sua(x.db, 'md_kq', k['id'], dict(lich_id=None, lich_luc='', lich_tu=0))
