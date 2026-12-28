"""Nói chuyện với máy chủ cho công cụ phát hành: chép tệp có đối chiếu, chuyển bản đúng một lần, xem máy đang ra sao.
Chỉ lỗi MẠNG mới tự thử lại, tối đa 5 lần, giãn dần. Máy chủ trả lời là hỏng thì dừng ngay.
ssh, scp lấy qua V (viec.py) nên bộ kiểm thay được bằng máy chủ giả."""
import hashlib
import os
import re
import time

LAN = 5  # tổng số lần thử, tính cả lần đầu
GIAN = (2, 4, 8, 16)  # giây nghỉ giữa các lần
CUA_MANG = re.compile(r'(?i)timed? ?out|connection (reset|closed|refused|to .* closed|abort)|lost connection|broken pipe|could not resolve|network is unreachable|no route to host|kex_exchange|connection unexpectedly|software caused')
KHONG_PHAI_MANG = re.compile(r'(?i)permission denied|host key verification failed|identification has changed|no such identity|bad permissions|no space left|no such file')
XEM = r'''echo "ban $(cat /opt/crm-hai-phong/MA-BAN 2>/dev/null || echo chua-co)"; echo "truoc $(cat /opt/crm-hai-phong.truoc/MA-BAN 2>/dev/null || echo khong)"
echo "dv $(systemctl is-active crm)"; echo "song $(curl -s -m 10 -o /dev/null -w '%{http_code}' http://127.0.0.1:8686/healthz)"
echo "khoa $(flock -n /run/crm-len.khoa true && echo ranh || echo ban)"
for p in $(pgrep -u crm python3); do echo "tep $(ls /proc/$p/fd 2>/dev/null | wc -l) $(awk '/open files/{print $4}' /proc/$p/limits 2>/dev/null)"; done; echo het'''


class MatMang(Exception):
    pass


class HongMay(Exception):
    pass


def la_mang(ma, chu):
    """Lỗi do đường mạng hay do máy chủ từ chối. ssh thoát 255 khi chính nó không nối được; lệnh ở xa hỏng thì mã khác."""
    if KHONG_PHAI_MANG.search(chu):
        return False
    return ma == 255 or bool(CUA_MANG.search(chu))


class MayChu:
    def __init__(self, V, nk, ngu=time.sleep):
        self.V, self.nk, self.ngu, self.rot = V, nk, ngu, 0  # rot: số lần rớt mạng đã tự nối lại
        self.canh_bao = []  # việc ở bước cuối trên máy chủ cần xem tay, dù bản mới đã lên

    def _thu(self, viec, f):
        """Gọi f() trả (mã, chữ). Lỗi mạng thì nghỉ rồi gọi lại. Chỉ dùng cho việc làm lại bao nhiêu lần cũng như nhau."""
        for lan in range(1, LAN + 1):
            ma, chu = f()
            if not ma or not la_mang(ma, chu):
                return ma, chu
            self.nk.ghi(f'{viec}: rớt mạng lần {lan}: {chu[-200:]}')
            if lan < LAN:
                self.rot += 1
                self.nk.noi(f'      rớt mạng khi {viec}, tự thử lại sau {GIAN[lan - 1]} giây ({lan}/{LAN - 1})')
                self.ngu(GIAN[lan - 1])
        raise MatMang(f'không nối được máy chủ khi {viec}, đã thử {LAN} lần: {chu[-200:]}')

    def doc(self, viec, lenh):
        ma, chu = self._thu(viec, lambda: self.V.ssh(lenh))
        if ma:
            raise HongMay(f'{viec}: máy chủ báo lỗi {ma}: {chu[-400:]}')
        return chu

    def dang_chay(self):
        return self.doc('hỏi bản đang chạy', 'cat /opt/crm-hai-phong/MA-BAN 2>/dev/null || echo chua-co').split()[-1]

    def hien_trang(self):
        """{ban, truoc: bản cất, dv, song: mã của /healthz, khoa: ban là đang có việc chuyển bản, tep: [(đang mở, giới hạn)], khoe}"""
        chu = self.doc('xem máy chủ', XEM)
        d = dict(ban='', truoc='', dv='', song='', khoa='', tep=[])
        for x in (y.split() for y in chu.splitlines() if y.strip()):
            if x[0] in ('ban', 'truoc', 'dv', 'song', 'khoa') and len(x) > 1:
                d[x[0]] = x[1]
            elif x[0] == 'tep' and len(x) > 1 and x[1].isdigit():
                d['tep'].append((int(x[1]), int(x[2]) if len(x) > 2 and x[2].isdigit() else 0))
        if not chu.strip().endswith('het') or not d['ban']:
            raise HongMay('máy chủ trả lời thiếu: ' + chu[-300:])
        d['khoe'] = d['dv'] == 'active' and d['song'] == '200'
        return d

    def cho_ro(self, giay=120):
        """Chờ tới khi biết chắc máy chủ ở bản nào: không còn việc chuyển bản nào đang chạy, và bản đang có chạy khỏe.
        Hết giờ thì trả tình trạng cuối cùng, nơi gọi tự xét. Không tin mã thoát của kịch bản: bước cuối hỏng thì mã khác 0 dù bản mới đã lên."""
        bd, khoa = 0, 0
        while True:
            ht = self.hien_trang()
            if ht['khoa'] == 'ban' and khoa < 900:
                khoa += 3  # kịch bản còn đang làm, chờ nó nhả khóa rồi mới tính giờ
            elif ht['khoe'] or bd >= giay:
                return ht
            else:
                bd += 3
            self.ngu(3)

    # ---------- Chép ----------
    def chep(self, tep, noi):
        """Chép ra tên tạm, so dấu băm rồi mới đổi tên: tệp mang tên thật luôn là tệp đủ. Đã có đúng tệp ấy thì thôi. Trả True nếu có chép."""
        with open(tep, 'rb') as f:
            bam = hashlib.file_digest(f, 'sha256').hexdigest()
        ten = os.path.basename(noi)
        if self.doc(f'xem {ten}', f'sha256sum {noi} 2>/dev/null | cut -c1-64; true').strip() == bam:
            self.nk.noi(f'      {ten}: máy chủ đã có đúng tệp này')
            return False

        def mot_lan():
            ma, chu = self.V.scp(tep, noi + '.moi')
            if ma:
                return ma, chu
            ma, chu = self.V.ssh(f'[ "$(sha256sum {noi}.moi | cut -c1-64)" = {bam} ] && mv -f {noi}.moi {noi} || {{ rm -f {noi}.moi; echo khac-dau-bam; exit 9; }}')
            return (255, 'connection closed: tệp tới nơi không đủ') if ma == 9 and 'khac-dau-bam' in chu else (ma, chu)
        ma, chu = self._thu(f'chép {ten}', mot_lan)
        if ma:
            raise HongMay(f'chép {ten} hỏng (không phải do mạng): {chu[-300:]}')
        self.nk.noi(f'      {ten}: {os.path.getsize(tep) // 1024} KB, đã so dấu băm')
        return True

    # ---------- Chạy đúng một lần ----------
    def bat(self, luot, kich_ban, noi, bien, *tham_so):
        """Bảo máy chủ chạy kịch bản, tách khỏi đường mạng. Gọi lại với cùng lượt thì máy chủ trả lời đã bắt đầu rồi, không chạy lần hai."""
        assert re.fullmatch(r'[0-9a-z-]{4,60}', luot) and all(re.fullmatch(r'[\w./-]+', str(x)) for x in (noi, *bien.values(), *tham_so))
        with open(kich_ban, 'rb') as f:
            bam = hashlib.file_digest(f, 'sha256').hexdigest()
        lenh = ' '.join([*(f'{k}={v}' for k, v in bien.items()), 'bash /tmp/len-mot-lan.sh bat', luot, noi, bam, *tham_so])
        chu = self.doc('bắt đầu chuyển bản', lenh)
        if 'DA-BAT' not in chu:
            raise HongMay('máy chủ không nhận lệnh chuyển bản: ' + chu[-300:])

    def hoi(self, luot, tu=0, cho=1):
        """(CHUA | DANG | XONG | DUT, mã thoát, đã đọc tới byte nào, chữ mới)"""
        chu = self.doc('hỏi việc chuyển bản', f'bash /tmp/len-mot-lan.sh xem {luot} {tu} {cho}')
        dau, _, sau = chu.partition('\n')
        m = re.fullmatch(r'TT (CHUA|DANG|XONG|DUT) (\d+) (\d+)', dau.strip())
        if not m:
            raise HongMay('máy chủ trả lời lạ: ' + chu[:300])
        return m[1], int(m[2]), int(m[3]), sau

    def theo_doi(self, luot, toi_da=1500):
        """Đọc dần chữ máy chủ in ra tới khi xong. Trả (XONG | DUT | CHUA, mã thoát). Mất mạng hẳn thì MatMang: máy chủ vẫn tự làm trọn."""
        tu, bd = 0, time.time()
        while True:
            tt, ma, tong, chu = self.hoi(luot, tu, 8)
            if tong > tu:
                for d in chu.splitlines():
                    if d.strip():
                        self.nk.noi('      | ' + d.rstrip())
                        if d.startswith('CANH BAO') and d.strip() not in self.canh_bao:
                            self.canh_bao.append(d.strip())
                tu = tong
            if tt != 'DANG':
                return tt, ma
            if time.time() - bd > toi_da:
                raise MatMang(f'máy chủ làm quá {toi_da // 60} phút chưa xong')

    def don(self, *tep):
        try:
            self.V.ssh('rm -f ' + ' '.join(tep))
        except Exception as e:  # dọn không được thì thôi, tệp nằm ở /tmp
            self.nk.ghi(f'dọn tệp tạm: {e}')
