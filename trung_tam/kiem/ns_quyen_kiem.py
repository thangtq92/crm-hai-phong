import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from ns_chung import May
with May(8719) as m:
    for t, man in (('chu', ['cham-cong','don-tu','bang-cong','bang-luong','nhan-vien']), ('hr', ['cham-cong','don-tu','bang-cong','bang-luong','nhan-vien','phieu-luong']), ('gd', ['cham-cong','don-tu','bang-cong','bang-luong','ho-so-toi','phieu-luong']), ('tn', ['cham-cong','don-tu','bang-cong','ho-so-toi','phieu-luong']), ('a', ['cham-cong','don-tu','ho-so-toi','phieu-luong']), ('la', [])):
        u = m.nguoi(t); q = u.get('/tt/api/toi')[1]['user']['quyen']
        m.kt('màn của '+t, [i for i in q if i in ('cham-cong','don-tu','bang-cong','bang-luong','nhan-vien','ho-so-toi','phieu-luong')] == man, q)
        d = u.get('/tt/api/ns/chung')[1]
        m.kt('người '+t+' thấy', len(d['nv']) == {'chu':7,'hr':7,'gd':7,'tn':3,'a':1,'la':0}[t], [i['ten'] for i in d['nv']])
        m.kt('không lộ số điện thoại', 'sdt' not in str(d))
    m.kt('đếm', u.get('/tt/api/ns/dem') == (200, {'don':0,'ho_so':0,'luong':0,'viec':0}))
