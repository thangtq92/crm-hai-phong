"""Bấm lưu lại sau khi mạng rớt: cùng mã lượt X-Lan thì máy chủ trả kết quả cũ, không ghi thêm."""
from concurrent.futures import ThreadPoolExecutor


def kiem(t):
    c = t.khach()
    dem = lambda chu: t.sql('SELECT COUNT(*) FROM activities WHERE customer_id=? AND content=?', c, chu)[0][0]  # noqa: E731
    luu = lambda chu, ma, ai=t.s1: ai.goi('POST', '/api/khach/ghi_chu', {'id': c, 'note': chu}, dau={'X-Lan': ma} if ma else {})  # noqa: E731
    a, b = luu('lần một', 'maluot000001'), luu('lần một', 'maluot000001')
    t.ok('bấm lại cùng mã: trả đúng kết quả cũ', a[0] == b[0] == 200 and a[1] == b[1], (a, b))
    t.ok('và chỉ ghi một lần', dem('lần một') == 1, dem('lần một'))
    luu('lần một', 'maluot000002')
    t.ok('mã mới thì ghi tiếp', dem('lần một') == 2)
    with ThreadPoolExecutor(6) as p:
        kq = list(p.map(lambda _: luu('cùng lúc', 'maluot000003')[0], range(6)))
    t.ok('sáu lượt cùng mã tới một lúc chỉ ghi một lần', kq == [200] * 6 and dem('cùng lúc') == 1, (kq, dem('cùng lúc')))
    luu('không mã', ''), luu('không mã', '')
    t.ok('không có mã thì chạy như trước', dem('không mã') == 2)
    st, _ = luu('', 'maluot000004')
    t.ok('lượt bị từ chối không được nhớ là đã lưu', st == 400 and luu('sửa lại', 'maluot000004')[0] == 200 and dem('sửa lại') == 1)
