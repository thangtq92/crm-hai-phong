"""Lịch chăm sóc sau bán theo mốc mỗi dự án tự khai (moc_cskh): đúng tên, đúng ngày, không trùng, báo cáo dùng cùng bộ mốc."""
from datetime import date, timedelta


def ng(n):
    return (date.today() + timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql = t.ok, t.ql
    moc = {int(k): v for k, v in ql.get('me')[1]['moc_cskh'].items()} if 'moc_cskh' in ql.get('me')[1] else None
    if moc is None:
        from crm.core import MOC_CSKH as moc
    lich = lambda c: t.sql("SELECT milestone,title,due,order_id FROM tasks WHERE customer_id=? AND kind='cskh' AND status IN('cho','tam_dung') ORDER BY milestone", c)
    can = lambda oid, tu=0, bo=(): [(k, v, ng(tu + k), oid) for k, v in sorted(moc.items()) if k not in bo]

    c = t.khach()
    o1 = t.don(c)[1]['id']
    ok('đơn chưa giao thì chưa có lịch sau bán', lich(c) == [], lich(c))
    t.giao(o1)
    ok('giao xong: đủ mốc dự án khai, đúng tên, đúng ngày', lich(c) == can(o1), (lich(c), can(o1)))

    dau = min(moc)
    v = next(x for x in t.viec(c, 'cskh') if x['milestone'] == dau)
    t.ghi(c, 'Đã nói chuyện', task_id=v['id'])
    ok('làm xong mốc đầu: các mốc sau giữ nguyên ngày', lich(c) == can(o1, bo=(dau,)), lich(c))
    ok('lần gọi ghi đúng mốc', t.sql("SELECT milestone FROM tasks WHERE id=? AND status='xong'", v['id']) == [(dau,)])

    o2 = t.don(c)[1]['id']
    t.giao(o2)
    ok('mua lại: lịch chạy theo đơn mới, không còn mốc của đơn cũ', lich(c) == can(o2), lich(c))

    c = t.khach()
    o = t.don(c)[1]['id']
    t.giao(o)
    t.ql.post('don/trang_thai', id=o, status='Hoàn hàng', reason='khách trả')
    ok('hoàn hàng thì bỏ hết mốc sau bán', lich(c) == [], lich(c))

    m = ql.get('bao_cao/hieu_qua', tu=ng(-6), den=ng(0))[1].get('moc') or []
    ok('báo cáo hiệu quả dùng đúng các mốc này', [x['khoa'] for x in m] == [*(k for k in sorted(moc) if k), None], m)
