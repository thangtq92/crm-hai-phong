"""Ô Tìm chức năng hỏi cả hệ thống (YC-172): chức năng này ở màn nào, dự án nào, mở thẳng ở đâu, chưa mở được thì vì sao.
Chỉ nói về dự án người hỏi tham gia. Màn quản trị chỉ nhắc với người có phần quản trị, và chỉ màn mà vai khác Chủ hệ thống cũng mở được; nhân viên hỏi thì không biết có màn đó."""
from . import goi_thue, huong_dan_quyen, man_du_an as M, nen, ns_nen, phan_luong, so_yeu_cau, tai_khoan, tim_chi_muc
from .nen import Loi, route, rows

DAI, MUC, DONG, KEM = 120, 8, 24, .25  # độ dài câu hỏi; số chức năng, số dòng tối đa mỗi lần trả; kém kết quả đầu quá nhiều thì bỏ
CAN_HO_SO = {'phieu-luong', 'ho-so-toi', 'noi-chuyen', 'cham-cong', 'don-tu'}  # có hồ sơ nhân viên mới có
MO, CHUA, TAT, KHONG, HONG = 'mo', 'chua', 'tat', 'khong', 'hong'


def du_an_toi(u):
    """Dự án người này biết tới: đang tham gia. Chủ hệ thống thì mọi dự án. vao: 1 vào làm việc được, 2 chỉ xem số tổng quan, 0 chưa tham gia."""
    ds = rows(nen.db().execute("""SELECT d.ma,d.ten,d.bat,v.nguoi_id,COALESCE(v.mo,0) vao FROM du_an d LEFT JOIN thanh_vien v ON v.du_an_id=d.id AND v.tai_khoan_id=?
        WHERE v.mo IN(1,2) OR ? ORDER BY d.thu_tu,d.id""", (u['id'], u['vai_he_thong'] == 'chu')))
    khai = {ma: k for ma, _, _, k in M.cac_du_an()}
    return [d | {'khai': khai[d['ma']]} for d in ds if d['ma'] in khai]


def _quyen_man(man, noi, d):
    return M.DU_QUYEN.get(man) or set(noi.get(d['ma'], noi.get(M.loai(d['khai']), ())))


def o_du_an(e, noi, d, q, chu):
    """(trạng thái, vì sao) của một chức năng ở một dự án, None khi dự án không có. q: câu trả lời của huong_dan_quyen.quyen_da."""
    tt, vi = M.trang_thai(e['man'], noi, d['ma'], d['khai'])
    if tt != M.BAT:
        return (TAT, vi) if tt == M.TAT else None
    if not d['bat']:
        return TAT, f"Dự án {d['ten']} đang tạm dừng"
    if d['vao'] != 1 or d['nguoi_id'] is None:
        return CHUA, f"Bạn chỉ xem số tổng quan của dự án {d['ten']}, chưa vào làm việc ở đó" if d['vao'] == 2 else f"Tài khoản của bạn chưa được thêm vào dự án {d['ten']}, thêm ở màn Tài khoản" if chu else f"Hồ sơ của bạn ở dự án {d['ten']} chưa nối xong, hỏi quản lý dự án"
    if not isinstance(q, dict):
        return HONG, f"Dự án {d['ten']} chưa trả lời nên chưa biết bạn có được mở không. Thử lại sau ít phút"
    vai = q['vai'].get(str(d['nguoi_id']))
    co, can = set(q['quyen'].get(vai, ())), _quyen_man(e['man'], noi, d)
    if can and not (can <= co if e['man'] in M.DU_QUYEN else can & co):
        return CHUA, f"Màn này có ở dự án {d['ten']} nhưng tài khoản của bạn chưa được mở, hỏi quản lý dự án."
    if e['quyen'] and not (vai == 'quanly' if e['quyen'] == 'quanly' else e['quyen'] in co):
        return CHUA, f"Bạn mở được màn {e['duoi']} ở dự án {d['ten']} nhưng phần này chưa được mở, hỏi quản lý dự án."
    return MO, ''


class _TrungTam:
    """Màn ở Trung tâm: của mình thì mở, màn quản trị người khác vai mở được thì nói vì sao mình chưa có."""
    def __init__(self, u):
        self.u, self.co, self.qt = u, set(tai_khoan.man_tt(u)), u['vai_he_thong'] != 'thanh_vien'
        self.ns, self.cm = ns_nen.cua_toi(u), tim_chi_muc.lay()
        # Màn chỉ người giao việc có: chỉ nói với Chủ hệ thống khác, và chỉ khi đúng là thiếu vì thế
        self.doi = set(tai_khoan.man_tt({**u, 'ten_dang_nhap': so_yeu_cau.NGUOI_XEM[0]})) - self.co if u['vai_he_thong'] == 'chu' and not goi_thue.LA_KHACH else set()
        self.biet = {m for v in ('lanh_dao', 'ke_toan', 'nhan_su') for m in tai_khoan.man_tt({**u, 'vai_he_thong': v})} if self.qt else set()

    def _the(self, q):
        """Cùng luật với hàm duoc ở js/chuc-nang.js."""
        v = self.u['vai_he_thong']
        return not q or (q[4:] in self.co if q.startswith('man:') else self.ns['hr'] if q == 'qt-hr' else v in ('chu', 'lanh_dao') or self.ns['ql'] if q == 'ql' else v in ('chu', q))

    def o(self, e):
        m = e['man']
        if m in self.co:
            return (MO, '') if self._the(e['quyen']) and (self.qt or m in self.cm['nd']) else None
        if not goi_thue.loc_man([m]):  # công ty thuê không có màn này
            return None
        if vi := self._rieng(m):
            return CHUA, vi
        if m in self.doi:
            return CHUA, 'Chỉ người giao việc cho đội phát triển mở được màn này'
        # Màn có ở cả hai khu thì không chắc thiếu vì đâu, nên không nêu
        return (CHUA, 'Màn này ở khu Quản trị nhưng tài khoản của bạn chưa được mở, hỏi Chủ hệ thống.') if m in self.biet and m in self.cm['qt'] - self.cm['nd'] else None

    def _rieng(self, m):
        """Màn của riêng từng người: thiếu vì hồ sơ nhân viên hoặc vì vai, cùng luật với ns_nen.man và noi_chuyen.man. '' khi không phải vì thế."""
        if m == 'phieu-luong' and self.u['vai_he_thong'] == 'chu':
            return 'Tài khoản Chủ hệ thống không có phiếu lương riêng.' + (' Lương của mọi người xem ở màn Bảng lương.' if 'bang-luong' in self.co else '')
        if m == 'ho-so-toi' and self.ns['hr']:
            ai = 'Tài khoản Chủ hệ thống' if self.u['vai_he_thong'] == 'chu' else 'Tài khoản phụ trách nhân sự'
            return ai + ' không có màn này. Hồ sơ của mọi người, kể cả của bạn, xem ở màn Nhân viên.'
        return 'Tài khoản của bạn chưa gắn với hồ sơ nhân viên nào nên chưa có màn này, hỏi người phụ trách nhân sự.' if m in CAN_HO_SO and not self.ns['nv_id'] else ''

    def khu(self, m):
        """Màn có ở cả hai khu thì người quản trị mở ở Quản trị; khoi-dong.js tự chuyển nếu khu đó không hợp."""
        return ('Quản trị', '/admin#') if self.qt and m in self.cm['qt'] else ('Trang làm việc', '/?o=1#')


def tra(u, cau):
    """Câu hỏi -> các dòng kết quả, chức năng khớp nhất trước, trong mỗi chức năng thì nơi mở được trước."""
    khop, bang, da, chu = tim_chi_muc.tim(cau), M.bang(), du_an_toi(u), u['vai_he_thong'] == 'chu'
    can = [d['ma'] for d in da if d['bat'] and d['vao'] == 1] if any(e['khu'] == 'da' for _, e in khop) else []
    q, tt, ra, so, tach = phan_luong.hoi(can, huong_dan_quyen.quyen_da, huong_dan_quyen.CHO + 1, 'Tìm chức năng') if can else {}, _TrungTam(u), [], 0, []
    dau, da_noi = 0, set()  # màn đã nói lý do chưa mở ở dự án đó thì các phần trong màn không nhắc lại
    for diem, e in khop:
        if diem < KEM * dau:
            break
        chung = {'ten': e['ten'], 'duoi': e['duoi'], 'icon': e['icon'], 'man': e['man']}
        duong, o = e['man'] + ('?' + e['the'] if e['the'] else ''), []
        if e['khu'] == 'tt':
            if kq := tt.o(e):
                noi, goc = tt.khu(e['man'])
                o = [chung | {'noi': noi, 'da': '', 'tt': kq[0], 'vi': kq[1], 'duong': goc + duong if kq[0] == MO else ''}]
        else:
            noi = {k: v for k, v in bang[e['man']].items() if k != 'tt'}
            o = [chung | {'noi': d['ten'], 'da': d['ma'], 'tt': kq[0], 'vi': kq[1], 'duong': f"/{d['ma']}/#{duong}" if kq[0] == MO else ''} for d in da if (kq := o_du_an(e, noi, d, q.get(d['ma']), chu))]
            if not o and set(noi) & set(M.CHUNG) and not e['the']:  # màn riêng của dự án khác thì không nhắc tới
                tach.append(chung | {'noi': '', 'da': '', 'tt': KHONG, 'vi': 'Không có ở dự án bạn đang tham gia.' if da else 'Bạn chưa tham gia dự án nào.', 'duong': ''})
        o = [r for r in o if r['tt'] == MO or (r['man'], r['da'], r['vi']) not in da_noi]
        da_noi |= {(r['man'], r['da'], r['vi']) for r in o if r['tt'] != MO}
        if o:
            dau = dau or diem
            ra += sorted(o, key=lambda r: r['tt'] != MO)
            so += 1
            if so >= MUC or len(ra) >= DONG:
                break
    return (ra or tach[:3])[:DONG]


@route('GET', '/tt/api/cua-toi/chuc-nang')
def tim(x):
    """?q= câu hỏi lời thường, 2 tới 120 chữ cái -> {ds: [{ten, duoi, man, icon, noi, da: mã dự án hoặc '', tt: mo|chua|tat|khong|hong, vi, duong}]}, nhiều nhất 24 dòng."""
    cau = nen.chuoi(x.q.get('q'), DAI + 1)
    if len(cau) > DAI:
        raise Loi(f'Câu hỏi dài quá, gõ tối đa {DAI} chữ cái')
    return {'ds': tra(x.user, cau) if len(cau) > 1 else []}
