"""Menu ghim: tối đa 6, mỗi người một danh sách ở từng dự án, vai trò có danh sách mặc định do Quản lý đặt, không mở thêm quyền nào."""


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    toi = lambda m: m.get('me')[1]['user']  # noqa: E731
    vai = toi(s1)['role']
    ok('chưa ghim thì chưa có gì', 'ghim' not in toi(s1)['tuy_chon'] and toi(s1)['ghim_vai'] == [])
    s1.post('tuy_chon', dong=20)
    ok('ghim được, đúng thứ tự, giữ tùy chọn khác', s1.post('tuy_chon/ghim', ds=['viec', 'dashboard'])[0] == 200 and toi(s1)['tuy_chon'] == {'dong': 20, 'ghim': ['viec', 'dashboard']}, toi(s1)['tuy_chon'])
    ok('không dính sang người khác', 'ghim' not in toi(s2)['tuy_chon'])
    ok('đúng 6 được, 7 thì báo', s1.post('tuy_chon/ghim', ds=list('abcdef'))[0] == 200 and s1.post('tuy_chon/ghim', ds=list('abcdefg'))[0] == 400)
    xau = ['viec', {}, 5, [1], ['viec', 'viec'], ['<b>'], ['Viec'], [''], ['a' * 41], ['viec\n'], [None]]
    ok('danh sách bậy bị từ chối, không đổi gì', all(s1.post('tuy_chon/ghim', ds=v)[0] == 400 for v in xau) and s1.post('tuy_chon/ghim')[0] == 400 and toi(s1)['tuy_chon']['ghim'] == list('abcdef'))
    q = toi(s1)['quyen']
    s1.post('tuy_chon/ghim', ds=['cai-dat', 'phan-quyen'])
    ok('ghim màn không có quyền thì quyền vẫn như cũ', toi(s1)['quyen'] == q and s1.get('vai_tro')[0] == 403)
    ok('chưa đăng nhập thì bị chặn', t.la.post('tuy_chon/ghim', ds=[])[0] == 401 and t.la.get('vai_tro/ghim')[0] == 401)
    # Mặc định theo vai trò
    ok('chỉ Quản lý xem, đặt mặc định của vai trò', s1.get('vai_tro/ghim')[0] == 403 and s1.post('vai_tro/ghim', vai=vai, ds=['don'])[0] == 403)
    ok('Quản lý đặt cho vai trò, người trong vai thấy', ql.post('vai_tro/ghim', vai=vai, ds=['viec', 'khach'])[0] == 200 and toi(s2)['ghim_vai'] == ['viec', 'khach'] and toi(ql)['ghim_vai'] == [])
    ok('danh sách vai trò trả đúng', {v['id']: v['ghim'] for v in ql.get('vai_tro/ghim')[1]['ds']}[vai] == ['viec', 'khach'])
    ok('vai lạ, danh sách bậy', ql.post('vai_tro/ghim', vai='la', ds=[])[0] == 404 and ql.post('vai_tro/ghim', vai={}, ds=[])[0] == 404 and ql.post('vai_tro/ghim', vai=vai, ds=list('abcdefg'))[0] == 400 and ql.post('vai_tro/ghim', vai=vai)[0] == 400)
    ok('người đã tự ghim giữ của mình', toi(s1)['tuy_chon']['ghim'] == ['cai-dat', 'phan-quyen'])
    ok('bỏ hết khác với về mặc định', s1.post('tuy_chon/ghim', ds=[])[0] == 200 and toi(s1)['tuy_chon']['ghim'] == [] and s1.post('tuy_chon/ghim', ds=None)[0] == 200 and toi(s1)['tuy_chon'] == {'dong': 20}, toi(s1)['tuy_chon'])
    ok('có ghi nhật ký', bool(t.sql("SELECT 1 FROM nhat_ky WHERE viec='Ghim menu cho vai trò'")))
    ql.post('vai_tro/ghim', vai=vai, ds=[])
    ok('xóa mặc định của vai', toi(s2)['ghim_vai'] == [])


kiem.dich_vu = True
