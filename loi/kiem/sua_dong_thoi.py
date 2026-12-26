"""Hai người cùng sửa một hồ sơ, kể cả khi ô chọn nhiều (tình trạng tóc, màu thích...) lưu khác thứ tự chuẩn."""
import json


def kiem(t):
    o = next((o for o in t.truong.values() if o['kieu'] == 'nhieu' and len(o.get('lua_chon') or {}) >= 3), None)
    if not o:
        return  # dự án không có ô chọn nhiều
    k, ds = o['khoa'], list(o['lua_chon'])[:3]
    c = t.khach(**{k: ds[:2]})
    t.sql(f'UPDATE customers SET {k}=? WHERE id=?', json.dumps(ds[1::-1], ensure_ascii=False), c)
    st, d = t.s1.post('khach/luu', id=c, **{k: ds[:1]}, goc={k: ds[1::-1]})
    t.ok('ô chọn nhiều lưu khác thứ tự vẫn sửa được', st == 200, d)
    st, d = t.s1.post('khach/luu', id=c, **{k: ds[2:]}, goc={k: ds[:2]})
    t.ok('người khác vừa sửa ô chọn nhiều thì báo, không ghi đè', st == 409, d)
