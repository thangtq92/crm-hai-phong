"""Dữ liệu bịa cho các bài bán hàng: việc của Nhân viên mẫu A, chính sách giảm giá, hội thoại ở màn Tin nhắn khách. Chỉ chèn thêm.
Page để bat=0 và không có khóa nên máy mẫu không gọi ra ngoài."""
import datetime
import json
import os
import re
import sqlite3

PK = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), 'loi', 'crm', 'nguon', 'pk_chat.py')


def _chen(c, bang, **d):
    return c.execute(f'INSERT INTO {bang}({",".join(d)}) VALUES({",".join("?" * len(d))})', tuple(d.values())).lastrowid


def _dat(c, khoa, v):
    c.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


def viec(tep):
    c = sqlite3.connect(tep)
    uid = c.execute("SELECT id FROM users WHERE name='Nhân viên mẫu A'").fetchone()
    if uid and not c.execute("SELECT 1 FROM customers WHERE phone='0900000171'").fetchone():
        nay = datetime.datetime.now()
        ngay = lambda n: (nay + datetime.timedelta(days=n)).date().isoformat()
        for i, (ten, tt, loai, viec_, han, gio) in enumerate((
                ('Khách mẫu 71', 'Data mới', 'goi', 'Gọi lần đầu', 0, ''), ('Khách mẫu 72', 'Đã liên hệ', 'goi', 'Khách hẹn gọi lại', 0, '20:00'),
                ('Khách mẫu 73', 'Đã liên hệ', 'goi', 'Gọi lại, lần trước không nghe máy', -1, ''), ('Khách mẫu 74', 'Đang Follow', 'follow', 'Gửi thông tin', 0, ''),
                ('Khách mẫu 75', 'Đang Follow', 'follow', 'Giải đáp băn khoăn', -2, ''), ('Khách mẫu 76', 'Data mới', 'goi', 'Gọi lần đầu', 0, '')), 1):
            luc = (nay - datetime.timedelta(days=4, minutes=i * 7)).isoformat(timespec='seconds')
            k = _chen(c, 'customers', name=ten, phone=f'090000017{i}', source='Facebook Ads', status=tt, owner_id=uid[0], created=luc, updated=luc, mau=1)
            _chen(c, 'tasks', customer_id=k, owner_id=uid[0], kind=loai, title=viec_, due=ngay(han), gio=gio, created=luc)
    _dat(c, 'giam_toi_da_sale', 20000)
    _dat(c, 'chinh_sach_uu_dai', 'Mua combo 3 món: miễn phí giao hàng. Khách mua lần 2: tặng 1 phần dùng thử.')
    _dat(c, 'chinh_sach_doi_tra', 'Đổi trong 7 ngày nếu hàng lỗi hoặc giao sai. Khách giữ nguyên hộp và mã đơn.')
    _dat(c, 'chinh_sach_giao_hang', 'Giao toàn quốc 2 đến 4 ngày. Khách được xem hàng trước khi trả tiền.')
    c.commit()
    c.close()


THE = [['1', 'Hỏi giá', '#2563eb'], ['2', 'Đã gửi mẫu', '#16a34a'], ['3', 'Hẹn mua sau', '#d97706'], ['4', 'Khách cũ', '#7c3aed']]
MAU = [['chao', 'Em chào chị, chị đang quan tâm mẫu nào để em gửi ảnh và giá ạ?', [], 0], ['ship', 'Bên em giao toàn quốc 2 đến 4 ngày, chị được xem hàng trước khi trả tiền ạ.', [], 0],
       ['size', 'Chị cho em xin chiều cao và cân nặng để em chọn size vừa cho mình ạ.', [], 0]]
# tên, số, Page, loại, mức, điểm, dấu hiệu, thẻ, người phụ trách, đang chờ, [(phút trước, bên, chữ)]
HOI = (
    ('Khách mẫu 81', '0900000181', 1, 'INBOX', 'nong', 95, ['so', 'chot', 'size', 'gia'], ['Hỏi giá', 'Đã gửi mẫu'], None, 1, [
        (52, 'khach', 'Shop ơi mẫu MAU01 giá bao nhiêu ạ?'), (49, 'shop', 'Dạ mẫu áo 01 giá 359.000đ, bên em có Xanh, Đen, Hồng, Be ạ.'), (46, 'khach', 'Mình cao 1m58 nặng 52kg thì mặc size gì?'),
        (43, 'shop', 'Dạ chị mặc size M là vừa ạ. Chị thích màu nào để em giữ hàng?'), (12, 'khach', 'Lấy cho mình 1 áo màu xanh size M nhé'), (11, 'khach', 'Số mình 0900000181. Mấy ngày thì nhận được hàng?')]),
    ('Khách mẫu 82', '', 2, 'INBOX', 'am', 40, ['gia', 'size', 'giao'], ['Hỏi giá'], None, 1, [(25, 'khach', 'Mẫu này còn size L không shop, giao về tỉnh mất bao lâu?')]),
    ('Khách mẫu 83', '0900000183', 1, 'INBOX', 'am', 45, ['so', 'hang'], ['Hẹn mua sau'], 3, 0, [
        (190, 'khach', 'Để mình hỏi thêm người nhà rồi nhắn lại nhé'), (184, 'shop', 'Dạ vâng ạ, chiều mai em nhắn lại chị nhé.')]),
    ('Khách mẫu 84', '0900000184', 2, 'INBOX', 'nong', 70, ['so', 'chot'], ['Khách cũ'], 3, 1, [
        (300, 'shop', 'Dạ bên em mới về thêm màu Be, em gửi chị xem ạ.'), (7, 'khach', 'Màu be đẹp đấy, cho mình thêm 2 áo như lần trước')]),
    ('Khách mẫu 85', '', 1, 'COMMENT', 'am', 25, ['gia', 'hang'], [], None, 1, [(66, 'khach', 'Giá bao nhiêu vậy shop?')]),
    ('Khách mẫu 86', '', 2, 'INBOX', 'nguoi', 5, ['qc'], [], None, 0, [(480, 'khach', 'Mình xem thôi nhé'), (470, 'shop', 'Dạ vâng, chị cần gì cứ nhắn em ạ.')]),
    ('Khách mẫu 87', '0900000187', 1, 'INBOX', 'am', 35, ['so'], ['Đã gửi mẫu'], 2, 0, [(560, 'khach', 'Shop gửi mình ảnh thật với'), (552, 'shop', 'Dạ em gửi chị ảnh khách mặc ạ.')]),
)


def chat(tep):
    c = sqlite3.connect(tep)
    with open(PK, encoding='utf-8') as f:  # máy chậm thì lần mở đầu chưa kịp tạo bảng, nên tạo luôn theo đúng khuôn của phần mềm
        c.executescript(re.search(r'core\.SCHEMA \+= """(.*?)"""', f.read(), re.S)[1])
    if c.execute('SELECT 1 FROM chat_hoi').fetchone():
        return c.close()
    nay = datetime.datetime.now()
    luc = lambda phut: (nay - datetime.timedelta(minutes=phut)).isoformat(timespec='seconds')
    _dat(c, 'nguon_chat', {'bat': True})
    for i in (1, 2):
        _chen(c, 'chat_page', id=f'mau-page-{i}', ten=f'Page mẫu {i}', bat=0, luc=luc(1), the=json.dumps(THE, ensure_ascii=False), mau=json.dumps(MAU, ensure_ascii=False))
    ma = {t[1]: t for t in THE}
    for n, (ten, sdt, pg, loai, muc, diem, dau, the, uid, cho, tin) in enumerate(HOI, 1):
        hid, k, s = f'mau-hoi-{n}', [t for t in tin if t[1] == 'khach'], [t for t in tin if t[1] == 'shop']
        cho_tu = next((t[0] for t in k if not s or t[0] < s[-1][0]), None) if cho else None
        _chen(c, 'chat_hoi', id=hid, page_id=f'mau-page-{pg}', loai=loai, ten=ten, sdt=sdt, trich=tin[-1][2], goc_luc=luc(tin[0][0]), cap_nhat=luc(tin[-1][0]), can_tai=0,
              the=json.dumps([ma[t] for t in the], ensure_ascii=False), uid=uid, kh_id='mau', khach_luc=luc(k[-1][0]), shop_luc=luc(s[-1][0]) if s else '', cho_tu=luc(cho_tu) if cho_tu else '', dot_tu=luc(k[0][0]),
              diem=diem, muc=muc, dau=json.dumps(dau), da_xem=int(n == 1 or not cho), cuoi_shop=int(tin[-1][1] == 'shop'),
              ghi_chu=json.dumps([['g1', 'Khách thích màu xanh, hay mua buổi tối', 'Nhân viên mẫu C', luc(40)]], ensure_ascii=False) if n == 1 else '[]')
        for j, (p, ben, chu) in enumerate(tin):
            _chen(c, 'chat_tin', id=f'{hid}-{j}', hoi_id=hid, luc=luc(p), ben=ben, ten=ten if ben == 'khach' else 'Nhân viên mẫu C', chu=chu)
    _chen(c, 'chat_ai', hoi_id='mau-hoi-1', luc=luc(10), den_luc=luc(11), model='mau', kq=json.dumps(dict(
        muc='nong', tom_tat='Khách muốn mua 1 mẫu áo 01 màu Xanh size M, hỏi mấy ngày thì nhận được hàng.', chot=True, mon=[dict(ma='MAU01', mo_ta='Mẫu áo 01', mau_sac='Xanh', size='M', so_luong=1)],
        thieu=['Địa chỉ giao hàng'], ban_khoan='', goi_y='Dạ em giữ hàng cho chị rồi ạ. Hàng tới sau 2 đến 4 ngày. Chị cho em xin địa chỉ nhận hàng nhé.', tin_chung=[], tin_dia_chi='', gia_bao=359000), ensure_ascii=False))
    c.commit()
    c.close()


def gieo(du_lieu):
    viec(os.path.join(du_lieu, 'an-cung', 'crm.db'))
    chat(os.path.join(du_lieu, 'msmile', 'crm.db'))
