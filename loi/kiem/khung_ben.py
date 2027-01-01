"""Menu trái kéo rộng được, tên dự án không gãy giữa chữ, tên khách và nhân viên đậm như nhau."""
import os
import re

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _doc(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


def _khoi(css, ten):
    """Nội dung trong ngoặc của luật đầu tiên có bộ chọn đúng như ten."""
    return css.split(ten + ' {', 1)[1].split('}', 1)[0] if ten + ' {' in css else ''


def kiem(t):
    ok = t.ok
    chung, ten, js = _doc('loi', 'web', 'css', 'chung.css'), _doc('loi', 'web', 'css', 'ten-gon.css'), _doc('loi', 'web', 'js', 'khoi-dong.js')
    man = lambda f: _doc('loi', 'web', 'js', f + '.js')  # noqa: E731

    # ---- Kéo rộng menu ----
    ok('độ rộng menu lấy từ biến, chưa kéo thì 224', 'grid-template-columns: var(--rong-ben, 224px)' in _khoi(chung, '\n.khung'))
    ok('kéo từ 200 tới 320, mức đầu 224', 'NHO: 200, TO: 320, DAU: 224' in js)
    ok('vùng bắt chuột ít nhất 8px', int((re.search(r'width: (\d+)px', _khoi(chung, '} .ben-keo')) or [0, 0])[1]) >= 8)
    ok('nhớ độ rộng theo từng dự án', "nho.dat('rong-ben'" in js and "nho.lay('rong-ben')" in js)
    ok('dùng được bằng bàn phím và trình đọc màn hình', all(x in js for x in ('role="separator"', 'tabindex="0"', 'aria-valuenow', 'ArrowLeft', 'ArrowRight', 'Home', 'End')))
    ok('bấm đúp về mức đầu', "'dblclick', () => { dat(this.DAU)" in js)
    ok('thu gọn thì không có mép kéo', '.gon .ben-keo { display: none; }' in chung)
    ok('mép kéo nằm trong menu: màn nào ẩn menu (điện thoại, toàn màn hình, màn chat, khi in) thì ẩn theo', '${KeoBen.o()}</nav>' in js)
    ok('thu gọn vẫn còn 64px', 'grid-template-columns: 64px' in _khoi(chung, '\n.khung.gon'))
    ok('Trung tâm chưa kéo được, giữ 224', 'rong-ben' not in _doc('trung_tam', 'web', 'js', 'khoi-dong.js'))

    # ---- Cuộn menu không nhấp nháy, khung nổi không cao hết màn trên iPhone (chủ dự án báo 30/12/2026) ----
    loi = man('core')
    ok('đang cuộn menu thì mục lướt qua dưới con trỏ không sáng', '.ben.dang-cuon a.muc:hover:not([aria-current]) { background: none;' in chung and "b.classList.add('dang-cuon')" in loi and "b.classList.remove('dang-cuon')" in loi)
    ok('khung nổi cao theo nội dung', ':where([popover]) { height: auto; }' in chung)
    b = _khoi(_doc('loi', 'web', 'css', 'chuong.css'), '.bm-hop:popover-open')
    ok('thẻ báo nổi và nút trong thẻ không giãn theo khung', 'align-content: start' in b, b)

    # ---- Điện thoại: vuốt xuống ở đầu trang thì tải lại (chủ dự án yêu cầu 30/12/2026) ----
    keo = man('keo-tai')
    ok('vuốt để tải lại: chỉ máy cảm ứng mới tải tệp, Trung tâm có phát tệp', "camUng() && co()) taiJs('/tt/js/keo-tai.js')" in man('chuong') and "'keo-tai'" in _doc('trung_tam', 'tep.py'))
    ok('chỉ nhận khi đang ở đầu trang', 'scrollY <= 0' in keo)
    ok('còn chữ chưa lưu, đang tích chọn, đang mở hộp thì không tải lại', all(x in keo for x in ('x.value !== x.defaultValue', '.bang input:checked', "$('dialog[open]')", 'activeElement?.matches(GO)')))
    ok('không giành cử chỉ của khung chat, cảnh 3D, khung tự cuộn', all(x in keo for x in ('.cnb', 'canvas', "touchAction === 'none'", 'scrollHeight > n.clientHeight')))

    # ---- Nút Chat góc trên, ô tài khoản đứng yên, menu trượt trên điện thoại (chủ dự án yêu cầu 30/12/2026) ----
    ap, acss, tt = man('khung-app'), _doc('loi', 'web', 'css', 'khung-app.css'), _doc('trung_tam', 'web', 'js', 'khoi-dong.js')
    for ten_, ma in (('dự án', js), ('Trung tâm', tt)):
        ok(f'{ten_}: nút thu gọn nằm cạnh ô tài khoản, trong phần đứng yên cuối menu', bool(re.search(r'<div class="toi"><button type="button" data-ttk>.*?</button><button class="nut-icon" id="gon"', ma)) and ma.count('id="gon"') == 1)
        ok(f'{ten_}: khung gọi phần dùng chung ngay sau khi vẽ', 'App.khungApp();' in ma)
    b = _khoi(acss, '\n.toi')
    ok('ô tài khoản dính đáy menu, có nền riêng nên không lẫn chữ cuộn phía sau', 'position: sticky' in b and 'bottom: 0' in b and 'background: var(--ben-2)' in b, b)
    ok('nút Chat chỉ có khi người đó mở được Chat', '$(\'[data-nav="chat-nb"]\', g)' in ap and 'if (coChat)' in ap)
    ok('nút Lùi đóng ngăn menu chứ không rời màn', 'App.nganMo?.()' in loi and 'App.ngan(false)' in loi and 'setTimeout(lopHop' in ap)
    ok('ngăn mở thì phía sau không bấm trúng', 'p.inert = mo' in ap)
    # ---- Dự án trên máy tính bỏ thanh trên cùng, lối tìm và thêm khách nằm ở đầu menu (chủ dự án yêu cầu 01/01/2027) ----
    may = acss.split('@media (min-width: 861px) {', 1)[1].split('\n}', 1)[0]
    ok('máy tính: dự án không có thanh trên, màn dùng hết chiều cao', '.bo-tren { --cao-tren: 0px; } .bo-tren .tren { display: none; }' in may and "classList.add('bo-tren')" in js and 'bo-tren' not in tt, may)
    dau = js.split('<div class="ben-khach">', 1)[1].split('</div>', 1)[0]
    ok('đầu menu có Tìm khách, Thêm khách; vai không được xem khách thì không có', '${coKhach ? html`<div class="ben-khach">' in js and 'data-mo-tim' in dau and '${sua ? html`<button type="button" data-them-khach' in dau, dau)
    ok('bấm Tìm khách thì ô tìm hiện nổi', '.bo-tren .tren:has(> .tim.mo-ra) { display: block; position: fixed;' in may)
    ok('bỏ thanh trên vẫn còn lối tải lại và số tin chat chưa đọc khi nhóm menu đang gập', 'MUC_TAI_LAI' in js and 'a.muc[data-nav=chat-nb]:has(em:not(:empty)) { display: flex; }' in acss)
    ok('màn Khách hàng có nút Thêm khách', 'data-khach-moi' in man('khach'))
    ok('nút Chat trên điện thoại đủ rộng để bấm', 'width: 44px; min-height: 44px' in _khoi(acss, '.tren .nut-chat'))
    ok('Trung tâm có phát tệp khung', "'khung-app.js'" in _doc('trung_tam', 'tep.py') and "'khung-app.css'" in _doc('trung_tam', 'tep.py'))

    b = _khoi(chung, '\n.trang')
    ok('màn rộng: nội dung không dồn về trái, lề hai bên bằng nhau', 'margin-inline: auto' in b and int((re.search(r'max-width: (\d+)px', b) or [0, 0])[1]) >= 2560, b)

    # ---- Tên dự án ----
    b = _khoi(chung, '.ben-dau .o-du-an b')
    ok('tên dự án không cắt giữa từ, chữ từ 13 tới 14,5px', 'overflow-wrap: normal' in b and 'anywhere' not in b and 'clamp(13px,' in b and '14.5px)' in b, b)

    # ---- Tên người in đậm ----
    luat = next((x for x in ten.splitlines() if x.startswith(':root :is(.ten-nguoi') and 'font-weight: 700' in x), '')
    ok('một luật chung cho tên đứng sau ảnh đại diện, cạnh nút gọi, và tên đứng riêng', all(x in luat for x in ('.ten-nguoi', '.ten-goi > :first-child', '.dd + b', '.dd + span', '.dd + div')), luat)
    ok('không bám vào khung .co-dd vì khung đó còn bọc sản phẩm', '.co-dd' not in luat)
    ok('chữ phụ nằm trong tên giữ mảnh', bool(re.search(r':root :is\(\.ten-nguoi.*\) small \{ font-weight: 400; \}', ten)))
    thieu = [f for f in ('khach', 'viec', 'lich', 'cho-hang', 'pos-hoan', 'so-khieu-nai') if 'ten-nguoi' not in man(f)]
    ok('các màn có tên đứng riêng đều gắn ten-nguoi', not thieu, thieu)
    dam = [d for f in ('khach', 'lich', 'cho-hang') for d in re.findall(r'<[^<>]*ten-nguoi[^<>]*>Chưa giao', man(f))]
    ok('Chưa giao không in đậm như tên người', not dam, dam)


kiem.dich_vu = True  # khung và cách in tên có ở mọi loại dự án
