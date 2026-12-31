"""Phần sau khi mã đã kiểm đạt: chép lên, chuyển bản đúng một lần, xác nhận, ghi lịch sử. Phần quay lại ở ph_quay.py. Gọi từ phat_hanh.py."""
import contextlib
import fnmatch
import hashlib
import os
import re
import sys
import tarfile
import time

import ph_git
import ph_so
import viec as V

H = os.path.dirname(os.path.abspath(__file__))
KHONG_MANG = ('*/lich-su/*', '*/hinh/*', '*/du_an.json', '*/kich_ban.json', '*.db', '*.db-*', '*.log', '*.xlsx', '*.csv')


SO_THU = 'trung_tam/thu-tan-cong.json'  # chot.py ghi kết quả thử tấn công của chính lượt kiểm vào gói, nên khác bản trong git
SO_THU_IT = 79  # 58 phép Bảo mật và 21 phép Tấn công, bằng IT_NHAT trong phat_hanh.py


def so_thu_dung(b):
    """Tệp số liệu trong gói đúng bằng thứ ket_qua.py dựng từ hai bộ thử gần nhất, đủ phép và không phép nào lọt."""
    sys.path.insert(0, os.path.join(H, 'ra-soat'))
    try:
        import ket_qua
    finally:
        sys.path.pop(0)
    d = ket_qua.gop()
    return bool(d) and d['hong'] == 0 and d['dat'] >= SO_THU_IT and b == ket_qua._chu(d).encode()


def soi_goi(goi, ma):
    """Gói phải giống từng byte với cây git đã kiểm: bài kiểm nào lỡ ghi vào mã thì lộ ra ở đây. Trả danh sách tệp lệch."""
    cay = {}
    for d in V.git('ls-tree', '-r', ma, '--', 'chay.py', 'loi', 'trung_tam', 'du_an').splitlines():
        dau, _, ten = d.partition('\t')
        cay[ten.strip('"')] = dau.split()[2]
    co, lech = set(), []
    with tarfile.open(goi) as t:
        for m in t:
            ten = m.name.removeprefix('./')
            if not m.isfile() or ten.startswith('trung_tam/web/huong-dan/'):  # trang hướng dẫn được dựng lúc đóng gói
                continue
            b = t.extractfile(m).read()
            co.add(ten)
            if hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest() != cay.get(ten) and not (ten == SO_THU and ten in cay and so_thu_dung(b)):
                lech.append(ten)
    return lech + ['thiếu ' + x for x in cay if x not in co and x.isascii() and not any(fnmatch.fnmatch('/' + x, k) for k in KHONG_MANG) and not x.startswith('trung_tam/web/huong-dan/')]


def lam_o_viec(t):
    """Các lần sửa làm ngay trên nhánh việc t, đọc từ nhật ký nhánh của git. Không tính thứ có sẵn trong bản chính lúc mở việc hay lúc gộp main vào:
    nếu tính, phần lạ của việc khác sẽ lọt lên mà không ai gọi tên. Mất nhật ký nhánh thì trả rỗng, tức là đòi gọi tên hết."""
    ds = V.git('log', '-g', '--format=%H %gs', f'viec/{t}', '--', ok=False).stdout.splitlines()
    return {x[:40] for x in ds if re.match(r'(commit|cherry-pick|revert|rebase)\b', x[41:])}


def lan_truoc(thu_so):
    return (ph_so._doc(os.path.join(thu_so, 'da-len.json')) or {}).get('muc')


def cho_khoe(may, ban, giay=120):
    """Chờ máy chủ chạy đúng bản và /healthz trả 200. Ngay sau khi chuyển, 503 vài giây tới vài chục giây là bình thường."""
    bd = time.time()
    while True:
        ht = may.hien_trang()
        if ht['ban'] == ban and ht['khoe'] or time.time() - bd > giay:
            return ht
        may.ngu(3)


def xem_tep_mo(ht, noi):
    mo = [f'{a} trong {b}' if b else str(a) for a, b in ht['tep']]
    noi('số tệp đang mở của từng tiến trình: ' + (', '.join(mo) or 'không đọc được'))
    if any(b and a > b * .6 for a, b in ht['tep']):
        noi('LƯU Ý: có tiến trình mở quá 60% số tệp cho phép (từng làm trang chính hết chỗ ngày 28/12), xem ngay')


def theo_luot(may, luot, ban, cu, noi, tt):
    """Theo tới khi rõ kết quả. Trả True nếu máy chủ đã chạy bản `ban`; chưa lên mà rõ ràng thì dừng, và nhớ là lượt đó đã khép."""
    kq, ma = may.theo_doi(luot)
    if kq == 'XONG' and ma == 0:
        return True
    if kq == 'CHUA':
        return False
    noi('LƯU Ý: kịch bản trên máy chủ ' + ('dừng ngang' if kq == 'DUT' else f'trả mã {ma}') + ', hỏi lại xem máy chủ đang ở bản nào')
    ht = may.cho_ro()
    if ht['ban'] == ban and ht['khoe']:
        may.canh_bao.append(V.CUOI_DO)
        noi('máy chủ ĐÃ ở bản mới và khỏe. ' + V.CUOI_DO)
        return True
    if ht['ban'] == cu and ht['khoe']:
        tt.ghi(luot='')
        ly = {7: 'bản đang chạy đã khác lúc xem', 8: 'có gói khác đang lên quá 15 phút'}.get(ma, 'xem các dòng ở trên')
        V.dung(f'máy chủ CHƯA đổi bản hoặc đã tự quay lại, vẫn chạy {cu[:8]} và khỏe (mã {ma}: {ly})')
    V.dung(f"CẦN XEM NGAY: máy chủ ở bản {ht['ban'][:8]}, dịch vụ {ht['dv']}, healthz {ht['song']}. Vào máy chủ: systemctl status crm; journalctl -u crm -n 50; chữ in ra ở /var/lib/crm-len/{luot}/ra.txt")


class Len:
    def __init__(self, p):
        self.p, self.may, self.noi = p, p.may, p.noi
        self.g, self.t = p.ma[:8], 'g' + p.ma[:8]
        self.tep = V.cac_tep(p.d, self.g, p.a.cau_hinh)
        self.bat_dau = self.tep[2]  # len.sh

    def _luot(self):
        return (self.p.tt.doc() or {}).get('luot') or ''

    def lenh(self, luot):
        with open(self.bat_dau[0], 'rb') as f:
            bam = hashlib.file_digest(f, 'sha256').hexdigest()
        return f'BAN={self.p.ma} CU={self.p.cu} bash /tmp/len-mot-lan.sh bat {luot} {self.bat_dau[1]} {bam} {self.t}'

    def ke_hoach(self):
        b, p = self.p.b, self.p
        viec = {4: [f'git merge --ff-only {self.g} ở {V.CHINH}', 'git push origin main (không đẩy được thì báo, không dừng)'],
                5: [f'{x}  ->  {y}' for x, y in [(os.path.join(H, 'len-mot-lan.sh'), '/tmp/len-mot-lan.sh'), *self.tep]] + ['mỗi tệp so dấu băm sau khi chép; rớt mạng tự thử lại tối đa 5 lần'],
                6: [self.lenh(self.t + '-<giờ>'), 'máy chủ: so bản đang chạy, giải nén, tắt CRM, sao lưu dữ liệu, đổi mã, mở lại, so số liệu; hỏng thì tự quay lại bản cũ', 'chạy đúng một lần; rớt mạng thì hỏi máy chủ rồi mới quyết'],
                7: ['hỏi MA-BAN, /healthz, số tệp đang mở, bản sao lưu trước khi lên', f"ghi {p.a.so or '<số bản>'} vào LICH-SU-GOLIVE.md, đưa vào bản chính, gửi lên màn Lịch sử Golive", f"gắn nhãn v{p.a.so or '<số bản>'} ở mã {self.g}, xóa nhánh việc đã gộp trên GitHub (không được thì chỉ nhắc)"]}
        for i, ds in viec.items():
            b.chay(i, None, 'chạy thử, dưới đây là việc sẽ làm')
            for x in ds:
                self.noi('  ' + x)

    # ---------- 5 ----------
    def chep(self):
        luot = self._luot()
        if not luot and (vi := V.ngung_len()):  # kiểm lâu, có thể vừa chạm giờ
            V.dung(vi)
        self.may.chep(os.path.join(H, 'len-mot-lan.sh'), '/tmp/len-mot-lan.sh')
        if luot and self.may.hoi(luot)[0] != 'CHUA':
            return self.noi('lượt trước đã bắt đầu trên máy chủ, không chép lại')
        for x, y in self.tep:
            self.may.chep(x, y)

    # ---------- 6 ----------
    def chuyen(self):
        p, luot = self.p, self._luot()
        if luot and theo_luot(self.may, luot, p.ma, p.cu, self.noi, p.tt):
            return
        ht = self.may.hien_trang()
        if ht['ban'] == p.ma and ht['khoe']:
            return self.noi('máy chủ đã chạy đúng bản này, không chuyển lần nữa')
        if ht['ban'] != p.cu:
            V.dung(f"máy chủ vừa đổi sang bản {ht['ban'][:8]}, không còn là {p.cu[:8]} lúc xem. Chưa đổi gì, gọi lại từ đầu")
        if vi := V.ngung_len():
            V.dung(vi)
        luot = luot or f"{self.t}-{time.strftime('%d%H%M%S')}"
        p.tt.ghi(luot=luot)  # ghi trước khi gửi lệnh: đứt ngang lúc gửi thì lần sau vẫn biết phải hỏi lượt nào
        self.may.bat(luot, *self.bat_dau, dict(BAN=p.ma, CU=p.cu), self.t)
        if not theo_luot(self.may, luot, p.ma, p.cu, self.noi, p.tt):
            V.dung('máy chủ nói chưa hề nhận lượt này, gọi --tiep để làm lại')

    # ---------- 7 ----------
    def xac_nhan(self):
        p = self.p
        ht = cho_khoe(self.may, p.ma)
        if ht['ban'] != p.ma or not ht['khoe']:
            V.dung(f"máy chủ ở bản {ht['ban'][:8]}, dịch vụ {ht['dv']}, healthz {ht['song']}: chưa khỏe sau 2 phút. Xem ngay, cần thì: .\\len.cmd --quay-lai")
        self.noi(f"máy chủ chạy đúng bản {self.g}, healthz {ht['song']}")
        xem_tep_mo(ht, self.noi)
        cat = self.may.doc('xem bản sao lưu', f'stat -c %s /root/truoc-{self.t}.tgz 2>/dev/null || echo 0').strip()
        self.noi(f'bản sao lưu trước khi lên: /root/truoc-{self.t}.tgz, {int(cat) // 1024} KB' if cat.isdigit() and int(cat) else 'LƯU Ý: KHÔNG thấy bản sao lưu trước khi lên, xem ngay /root trên máy chủ')
        p.tk['may'] = f"healthz {ht['song']}, {len(ht['tep'])} tiến trình"
        if re.search(rf'(?m)^## {re.escape(p.a.so)}, ', V.git('show', 'main:LICH-SU-GOLIVE.md')):
            self.noi('lịch sử đã ghi từ trước')
        else:
            V.git('checkout', '-q', '--detach', 'main', o=p.d)  # phiên khác có thể đã gộp thêm trong lúc chạy tiếp
            with contextlib.redirect_stdout(ph_so.Ra(p.nk)):
                V.ghi_lich_su(p.d, p.a, p.ghi, self.g, p.ma)
        ph_so._ghi(os.path.join(p.thu_so, 'da-len.json'), dict(so=p.a.so, ma=p.ma, truoc=p.cu, luc=time.strftime('%Y-%m-%dT%H:%M:%S'), muc={k: v.get('phep') for k, v in p.so_kiem.d['muc'].items()}))
        self.may.don(*[y for _, y in self.tep])
        self.noi('Còn một việc riêng: nhắn quản lý trong CRM. Xem danh sách người nhận trước, đúng rồi mới gửi (crm-viec/_dung-cu/nhan-ql.py)')

    def nhan_va_nhanh(self):
        """Đã lên xong hẳn mới gọi. Hỏng thì chỉ nhắc: bản mới vẫn là đã lên."""
        p = self.p
        with contextlib.redirect_stdout(ph_so.Ra(p.nk)):
            x = ph_git.phu(V.GH.gan_nhan, p.a.so, p.ma, p.a.tom)
            for t in p.a.viec:
                ph_git.phu(V.GH.don_nhanh, 'viec/' + t)
        p.tk['nhan'] = 'CHƯA xong, xem dòng LƯU Ý ở trên' if x.startswith('LƯU Ý') else f'v{p.a.so}'


def so_ban(ma):
    """Số bản (3.73) của một mã đã lên, đọc từ các lần ghi 'Lên x' trong bản chính."""
    for x in V.git('log', 'main', '--grep=^Lên [0-9]', '--format=%B%x00').split('\0'):
        if m := re.search(r'^Lên (\d+\.\d+)[\s\S]*bản ' + ma[:8], x.strip()):
            return m[1]
    return '?'


def dong_tong_ket(p):
    """[(nhãn, giá trị)] cho bảng tổng kết; chưa tới bước nào thì phần đó để trống."""
    t, a = p.tk, p.a
    xong = [x for x in p.b.do if x[1] == 'OK']
    len_roi = len(xong) == len(p.b.ds)
    truoc = f'{so_ban(p.cu)} ({p.cu[:8]})' if p.cu else ''
    return [('Kết quả', 'ĐÃ LÊN' + (', bước cuối có cảnh báo' if p.may.canh_bao else '') if len_roi else 'chạy thử' if a.thu else 'CHƯA XONG'),
            ('Bản trước', truoc), ('Bản sau' if len_roi or a.thu else 'Bản định lên', f"{a.so or '<số bản>'} ({p.ma[:8]})" if p.ma else ''),
            ('Số phần đã ghép', f"{t['phan']} ({', '.join(a.viec)})" if t.get('phan') else 'bản chính hiện có' if p.ma else ''),
            ('Thay đổi', f"{t['lan']} lần sửa, {t['tep']} tệp" if 'tep' in t else ''),
            ('Phép kiểm', f"{t['phep']} phép đạt trong {t['bo']} bộ" + (f", {t['nho']} bộ nhớ từ lần trước trên đúng mã này" if t.get('nho') else '') + (f", {t['dung_lai']} bộ dùng lại vì phần mã nó đọc không đổi" if t.get('dung_lai') else '') if 'phep' in t else ''),
            ('Từng hỏng rồi mới đạt', ', '.join(f'{k} ({n} lần)' for k, n in t.get('chap', {}).items())),
            ('Ít phép hơn lần trước', '; '.join(t.get('it', []))),
            ('Gói', f"{ph_so.so_vn(t['goi'])} MB" if 'goi' in t else ''), ('Rớt mạng tự nối lại', p.may.rot or ''), ('CẢNH BÁO, xem ngay', '; '.join(p.may.canh_bao)), ('Máy chủ', t.get('may', '')),
            ('Nhãn trên GitHub', t.get('nhan', '')),
            ('Quay lại bản trước', '.\\len.cmd --quay-lai   (chỉ in; thêm --that mới đổi)' if len_roi or a.thu else '')]
