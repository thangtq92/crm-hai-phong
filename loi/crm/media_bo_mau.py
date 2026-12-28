"""Dữ liệu mẫu của Phòng Media: mau=1, tên có (mẫu), link bịa ở example.com, chữ trung tính theo loại dự án."""
import json

from . import du_an, media_kb, media_ke, media_nghe, media_soi, media_viec
from . import media as M
from .core import bay_gio, chen, cong_ngay, hom_nay, one

MAU = (  # tên, của ai, đối thủ, dạng lời kịch bản, điểm học, không chép
    ('Video mở bằng câu hỏi', 'doi_thu', 'Đối thủ A', 'Bạn có đang gặp chuyện này không?\nMình từng thử nhiều cách mà vẫn vướng.\nRồi mình đổi sang cách làm này.\nĐây là phần mình thấy rõ nhất.\nNhắn tin để được tư vấn.', ['Vào thẳng nỗi đau trong 2 giây đầu', 'Chữ to, mỗi cảnh một ý'], ['Câu mở đầu nguyên văn']),
    ('Video trước và sau', 'tham_khao', '', 'Đây là lúc chưa làm.\nCòn đây là sau khi làm xong.\nCùng một góc quay, cùng một ánh sáng.\nXem kỹ từng chỗ khác nhau.', ['Giữ nguyên góc máy để người xem tin'], ['Nhạc nền của họ']),
    ('Video cũ của mình', 'minh', '', 'Hôm nay mình chỉ bạn ba bước.\nBước một, xem lại thứ đang có.\nBước hai, chọn đúng loại.\nBước ba, làm thử một lần.\nLưu lại để dùng khi cần.', ['Chia ba bước rõ, dễ nhớ'], []))
BAI = (  # tên, bước, hạn sau mấy ngày, kênh, giây, mục tiêu
    ('Trả lời câu khách hay hỏi nhất', M.DE, 12, 'tiktok', 30, 'nhan_biet'), ('Ba lỗi hay gặp khi chọn', M.DE, 15, 'reels', 30, 'tin_nhan'),
    ('Một ngày cùng sản phẩm', M.KB, 9, 'tiktok', 25, 'tin_nhan'), ('So sánh hai cách làm', M.KB, 10, 'fb_tin', 30, 'tin_nhan'),
    ('Cận cảnh phần khách quan tâm', M.DKB, 7, 'reels', 25, 'tin_nhan'), ('Hướng dẫn dùng lần đầu', M.LAM, 5, 'tiktok', 30, 'huong_dan'), ('Giới thiệu trong 20 giây', M.LAM, 4, 'shorts', 20, 'nhan_biet'),
    ('Chọn đúng trong một phút', M.XEM, 3, 'reels', 30, 'tin_nhan'), ('Ba cách dùng nên thử', M.DANG, 1, 'tiktok', 25, 'nhan_biet'),
    *((ten, M.XONG, -3 * i, 'tiktok', 30, 'tin_nhan') for i, ten in enumerate(('Bạn đang chọn theo cách nào', 'Vì sao hay phải làm lại', 'Điều nên hỏi trước khi mua', 'Chỗ nhiều người bỏ qua', 'Làm thử ngay tại chỗ', 'Xem gần từng chi tiết'), 1)))
SO = (  # số của các video mẫu đã đăng: kiểu mở đầu, xem, còn xem sau 3 giây %, xem hết %, bấm, tin nhắn, đơn, chi
    ('cau_hoi', 18400, 46.5, 17.2, 420, 38, 6, 900000), ('cau_hoi', 12100, 43, 15.8, 300, 27, 4, 700000), ('cau_hoi', 9300, 41.2, 14.1, 210, 19, 3, 600000), ('cau_hoi', 15700, 44.8, 16, 350, 31, 5, 800000), ('cau_hoi', 7600, 39.5, 12.9, 160, 12, 2, 500000),
    ('van_de', 6200, 28.4, 9.5, 90, 6, 1, 500000))
LOI = {'mo': 'Bạn cũng đang vướng chỗ này phải không?', 'van_de': 'Nhiều người thử rồi bỏ dở giữa chừng.', 'giai_phap': 'Làm theo cách này gọn hơn hẳn.', 'bang_chung': 'Đây là hình quay thật tại chỗ.', 'keu_goi': 'Nhắn tin để được tư vấn.'}
CHU = {'mo': 'Bạn có gặp không?', 'van_de': 'Dễ bỏ dở', 'giai_phap': 'Làm gọn lại', 'bang_chung': 'Hình thật', 'keu_goi': 'Nhắn tin ngay'}


def co(db):
    return db.execute('SELECT (SELECT COUNT(*) FROM md_bai WHERE mau=1)+(SELECT COUNT(*) FROM md_mau WHERE mau=1)').fetchone()[0]


def tao(db, uid, nguoi=()):
    """uid: người tạo. nguoi: mã nhân viên mẫu để chia người giữ. Trả số video mẫu."""
    if co(db):
        return 0
    luc, nay, nguoi = bay_gio(), hom_nay(), list(nguoi) or [uid]
    chung = dict(boi=uid, created=luc, updated=luc, mau=1)
    mau = [chen(db, 'md_mau', dict(ten=f'{ten} (mẫu)', loai='kich_ban', cua=cua, doi_thu=dt, loi=loi, link=f'https://example.com/video-mau/{i}', nen='khac', ma_video=f'example.com/video-mau/{i}', chang=json.dumps(media_soi.chang(loi), ensure_ascii=False),
                                   hoc=json.dumps(hoc, ensure_ascii=False), khong_chep=json.dumps(kc, ensure_ascii=False), **chung)) for i, (ten, cua, dt, loi, hoc, kc) in enumerate(MAU, 1)]
    sp = 'Gói dịch vụ chính' if du_an.DV else 'Sản phẩm chủ lực'
    so = iter(SO)
    for i, (ten, buoc, han, kenh, giay, mt) in enumerate(BAI):
        d = dict(ten=f'{ten} (mẫu)', san_pham=sp, muc_tieu=mt, khach='Người đang tìm hiểu, xem điện thoại buổi tối', noi_dau='Thử nhiều cách mà chưa ưng', thong_diep='Làm đúng cách thì gọn và đỡ tốn công', bang_chung='Hình quay thật tại chỗ', kenh=kenh,
                 kho=media_nghe.KENH[kenh]['kho'][0], giay=giay, han=cong_ngay(nay, han), tran_chi=0, nguyen_lieu=json.dumps([media_nghe.NGUYEN_LIEU[0][0]]), nganh=M.rieng().get('nganh') or '', giu_id=nguoi[i % len(nguoi)], buoc=buoc, buoc_luc=luc, **chung)
        g = media_nghe.goi_y({**d, 'nguyen_lieu': [media_nghe.NGUYEN_LIEU[0][0]], 'ma': 'mau'}, M.rieng(), [])
        k = next((s for s in g if not media_viec.skill(s['skill_dung']).get('ton_tien')), None)
        d.update(dang=k['dang'] if k else next(iter(media_nghe.DANG)), skill=k['skill_dung'] if k else 'tu_lam')
        b = one(db.execute('SELECT * FROM md_bai WHERE id=?', (chen(db, 'md_bai', d),)))
        db.execute('INSERT INTO md_bai_mau(bai_id,mau_id) VALUES(?,?)', (b['id'], mau[i % len(mau)]))
        media_ke.lap(db, b)
        M.nk(db, b['id'], uid, 'Tạo video')
        if buoc >= M.KB:
            _kich_ban(db, b, uid, buoc, next(so) if buoc == M.XONG else None)
    return len(BAI)


def _kich_ban(db, b, uid, buoc, so=None):
    canh = [dict(tu=k['tu'], den=k['den'], hinh=k['viec'], loi=LOI.get(k['vai'], ''), chu=CHU.get(k['vai'], ''), am='', lieu='', vai=k['vai'], vi_tri='giua', meo=k['meo']) for k in media_nghe.khung(b['dang'], b['giay'], M.rieng())]
    i = media_kb._ghi(db, b, 'A', canh, uid, mo=so[0] if so else 'cau_hoi')
    if buoc == M.KB:
        return
    db.execute('UPDATE md_kb SET tt=? WHERE id=?', (media_kb.CHO if buoc == M.DKB else media_kb.DUYET, i))
    if buoc >= M.LAM:
        kb = one(db.execute('SELECT * FROM md_kb WHERE id=?', (i,)))
        tt = {M.LAM: 'dang_lam', M.XEM: 'cho_xem'}.get(buoc, 'xong')
        l_ = chen(db, 'md_lenh', dict(bai_id=b['id'], kb_id=i, viec='dung', skill=b['skill'], cach='chep', ton_tien=0, tran_chi=0, tt=tt, phan_tram=0 if tt == 'dang_lam' else 100, boi=uid, created=bay_gio(), updated=bay_gio(), chu=media_viec.soan(db, b, 'dung', kb, b['skill'], 0)))
    if buoc >= M.XEM:
        _video(db, b, uid, buoc, i, l_, kb['mo'], so)


def _video(db, b, uid, buoc, kb_id, lenh_id, mo, so):
    d = dict(bai_id=b['id'], lenh_id=lenh_id, kb_id=kb_id, phien=1, link=f"https://example.com/video-cua-minh/{b['id']}", dang=b['dang'], skill=b['skill'], mo=mo, boi=uid, created=bay_gio())
    if buoc >= M.DANG:
        d.update(tt=1, nguon=json.dumps(dict(hinh='tu_quay', nhac='kho', giong='nguoi', nguoi_that='khong', ai='khong', that=True)), duyet_boi=uid, duyet_luc=bay_gio())
    if so:
        d.update(zip(('xem', 'giu3', 'xem_het', 'bam', 'tin', 'don', 'chi'), so[1:], strict=True), so_luc=bay_gio())
    k = chen(db, 'md_kq', d)
    if buoc == M.XEM:
        db.executemany('INSERT INTO md_gop(kq_id,giay,nd,boi,luc) VALUES(?,?,?,?,?)', [(k, g, nd, uid, bay_gio()) for g, nd in ((2, 'Chữ mở đầu nhỏ quá, tăng cỡ chữ'), (14.5, 'Cảnh này dừng lâu, cắt bớt một giây'))])


def xoa(db):
    """Xóa mọi dòng mẫu. Video thật có tham chiếu mẫu thì chỉ mất tham chiếu."""
    v = '(SELECT id FROM md_bai WHERE mau=1)'
    lich = f'(SELECT lich_id FROM md_kq WHERE lich_id>0 AND bai_id IN {v})'  # bài đã đưa sang lịch đăng từ video mẫu cũng xóa theo
    if du_an.DV:
        db.execute(f'UPDATE dv_bai SET bo=1 WHERE id IN {lich}')
    else:
        db.execute(f'DELETE FROM mkt_dang WHERE bai_id IN(SELECT id FROM mkt_bai WHERE mau=1 AND id IN {lich})')
        db.execute(f'DELETE FROM mkt_bai WHERE mau=1 AND id IN {lich}')
    db.execute(f'DELETE FROM md_gop WHERE kq_id IN(SELECT id FROM md_kq WHERE bai_id IN {v})')
    for bang in ('md_bai_mau', 'md_ngu_canh', 'md_buoc', 'md_phieu', 'md_kb', 'md_lenh', 'md_kq', 'md_ai', 'md_nk'):
        db.execute(f'DELETE FROM {bang} WHERE bai_id IN {v}')
    db.execute('DELETE FROM md_bai_mau WHERE mau_id IN(SELECT id FROM md_mau WHERE mau=1)')
    db.execute('DELETE FROM md_ai WHERE mau_id IN(SELECT id FROM md_mau WHERE mau=1)')
    db.execute('DELETE FROM md_bai WHERE mau=1')
    db.execute('DELETE FROM md_mau WHERE mau=1')
