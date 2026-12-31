"""Menu ghim ở Trung tâm (trung_tam/ghim.py): riêng từng người, từng khu, mặc định theo vai do Chủ hệ thống đặt. Chạy: python -X utf8 -B trung_tam/kiem/ghim_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May, Nguoi  # noqa: E402

G = '/tt/api/ghim'
with May(0) as m:
    kt = m.kt
    chu, gd, a, b = (m.nguoi(t) for t in ('chu', 'gd', 'a', 'b'))
    cua = lambda u: u.get('/tt/api/toi')[1]['user']['ghim']  # noqa: E731
    kt('chưa ghim', cua(a) == {'rieng': {}, 'vai': {'qt': [], 'nd': []}}, cua(a))
    kt('hai khu riêng nhau', chu.post(G, {'khu': 'qt', 'ds': ['tong-quan', 'suc-khoe']})[0] == 200 and chu.post(G, {'khu': 'nd', 'ds': ['chon']})[0] == 200 and cua(chu)['rieng'] == {'qt': ['tong-quan', 'suc-khoe'], 'nd': ['chon']}, cua(chu))
    kt('không dính sang người khác', cua(gd)['rieng'] == {})
    kt('nhiều nhất 6', a.post(G, {'khu': 'nd', 'ds': list('abcdef')})[0] == 200 and a.post(G, {'khu': 'nd', 'ds': list('abcdefg')})[0] == 400)
    kt('danh sách, khu bậy', all(a.post(G, {'khu': 'nd', 'ds': v})[0] == 400 for v in ('x', {}, [1], ['a', 'a'], ['<b>'])) and all(a.post(G, {'khu': k, 'ds': []})[0] == 400 for k in ('la', None, ['nd'])) and a.post(G, {'khu': 'nd'})[0] == 400 and cua(a)['rieng']['nd'] == list('abcdef'))
    kt('chưa đăng nhập', Nguoi(m.cong).post(G, {'khu': 'nd', 'ds': []})[0] == 401)
    kt('chỉ Chủ xem, đặt mặc định của vai', [u.get(G + '/vai?khu=nd')[0] for u in (chu, gd, a)] == [200, 403, 403] and [u.post(G + '/vai', {'khu': 'nd', 'vai': 'thanh_vien', 'ds': ['don-tu']})[0] for u in (gd, a)] == [403, 403])
    kt('đặt mặc định, người trong vai thấy, vai khác không', chu.post(G + '/vai', {'khu': 'nd', 'vai': 'thanh_vien', 'ds': ['don-tu']})[0] == 200 and cua(b)['vai'] == {'qt': [], 'nd': ['don-tu']} and cua(gd)['vai']['nd'] == [])
    kt('người đã tự ghim giữ của mình', cua(a)['rieng']['nd'] == list('abcdef'))
    kt('về mặc định', a.post(G, {'khu': 'nd', 'ds': None})[0] == 200 and cua(a)['rieng'] == {})
    kt('vai lạ', chu.post(G + '/vai', {'khu': 'nd', 'vai': 'la', 'ds': []})[0] == 404 and chu.post(G + '/vai', {'khu': 'nd', 'vai': [], 'ds': []})[0] == 404 and chu.post(G + '/vai', {'khu': 'nd', 'vai': 'chu', 'ds': list('abcdefg')})[0] == 400)
    kt('khu quản trị không có vai Thành viên', 'thanh_vien' not in [v['id'] for v in chu.get(G + '/vai?khu=qt')[1]['ds']])
    kt('có ghi nhật ký, không lộ trong Cài đặt', 'Ghim menu Trang làm việc' in str(chu.get('/tt/api/nhat-ky?moi=100')[1]) and 'ghim_vai' not in chu.get('/tt/api/cai-dat-ht')[1])
