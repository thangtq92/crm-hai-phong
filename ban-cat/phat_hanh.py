"""Phát hành bằng một lệnh: ghép việc, kiểm hết, gộp, chép, chuyển bản, xác nhận, ghi lịch sử. Gọi qua len.cmd ở gốc kho.
  .\\len.cmd <ten-viec> [<ten-viec> ...] --so 3.74 --tom "..." --ghi ghi-chu.md --duyet "nguyên văn lời người dùng" [--cau-hinh f.py] [--ma <ma8>]
  .\\len.cmd ... --thu        ghép và kiểm ở thư mục tạm rồi in kế hoạch; không đụng bản chính, không nối máy chủ
  .\\len.cmd --tiep           chạy tiếp lần đang dở, bước đã xong không làm lại
  .\\len.cmd --quay-lai       chỉ in lệnh và điều sẽ xảy ra; thêm --that mới đổi về bản trước
Không có cờ nào bỏ qua bài kiểm. Mọi chốt an toàn cũ nằm ở viec.py và được dùng lại ở đây. Thoát mã 0 chỉ khi xong hẳn."""
import argparse
import contextlib
import os
import re
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import ph_len  # noqa: E402
import ph_may  # noqa: E402
import ph_quay  # noqa: E402
import ph_so  # noqa: E402
import viec as V  # noqa: E402

BUOC = ['Kiểm lời gọi, xem bản đang chạy', 'Ghép việc vào bản chính, ở thư mục tạm', 'Chạy mọi bộ kiểm', 'Gộp vào bản chính, đẩy GitHub', 'Chép lên máy chủ', 'Chuyển bản', 'Xác nhận, ghi lịch sử']
IT_NHAT = {'Bảo mật': 58, 'Tấn công': 21, 'Xem màn An Cung, Msmile': 16, 'Xem màn EIA, Vinalift': 4, 'Xem màn Trung tâm, Thezela': 6}  # số phép ít nhất của các bộ chạy thêm; bớt phép là dừng


class PhatHanh:
    def __init__(self, a, nk, may, thu_so):
        self.a, self.nk, self.may, self.thu_so = a, nk, may, thu_so
        self.tt, self.b = ph_so.TrangThai(thu_so), ph_so.Buoc(nk, BUOC)
        self.d = os.path.join(V.CHINH, '.git', f'tam-thu-{os.getpid()}' if a.thu else 'tam-phat-hanh')
        self.tk = {}  # số cho bảng tổng kết
        self.truoc = (self.tt.doc() or {}) if a.tiep else {}  # lần đang dở
        self.so_kiem, self.cu, self.ma, self.ghi, self.goc = None, '', '', '', V.git('rev-parse', 'main')

    def noi(self, s):
        self.nk.noi('      ' + s)

    # ---------- 1 ----------
    def kiem_goi(self):
        a = self.a
        if a.thu:
            thieu = [x for x in ('so', 'tom', 'ghi', 'duyet') if not getattr(a, x)]
            if thieu:
                self.noi('chạy thật còn thiếu: ' + ', '.join('--' + x for x in thieu))
            else:
                try:
                    self.ghi = V.kiem_loi_goi(a)
                except SystemExit as e:
                    self.noi(f'chạy thật sẽ dừng: {e}')
        else:
            self.ghi = V.kiem_loi_goi(a, cam=not self.truoc.get('luot'))  # máy chủ có thể đã đổi rồi, chỉ còn xác nhận: giờ cấm không chặn việc đó
        if a.so and re.search(rf'(?m)^## {re.escape(a.so)}, ', V.git('show', 'main:LICH-SU-GOLIVE.md')) and not a.tiep:
            V.dung(f'số bản {a.so} đã dùng, xem LICH-SU-GOLIVE.md')
        if a.cau_hinh and not os.path.isfile(a.cau_hinh):
            V.dung(f'không thấy tệp {a.cau_hinh}')
        if V.git('branch', '--show-current') != 'main':
            V.dung(f'{V.CHINH} không đứng ở nhánh main')
        noi_lam = dict(re.findall(r'(?m)^worktree (.+)\n(?:HEAD .+\n)?branch refs/heads/(.+)$', V.git('worktree', 'list', '--porcelain')))
        noi_lam = {v: k for k, v in noi_lam.items()}
        for t in a.viec:
            if V.git('rev-parse', '-q', '--verify', f'refs/heads/viec/{t}', ok=False).returncode:
                V.dung(f'không có việc tên {t} (nhánh viec/{t})')
            p = noi_lam.get(f'viec/{t}')
            if p and V.git('status', '--porcelain', o=p):
                V.dung(f'việc {t} còn tệp chưa commit ở {p}')
            if ly := V.chan_tu_giao.ly_do(V.CHINH, f'viec/{t}', dau=f'viec/{t}', khong=getattr(a, 'khong', ())):
                V.dung(ly)
        self.ban_dang_chay()

    def ban_dang_chay(self):
        """Bản đang chạy phải nằm trong bản chính, và mọi thứ chưa lên mà không thuộc các việc đã nêu thì phải được gọi tên."""
        if self.a.thu:
            m = re.search(r'bản ([0-9a-f]{8})', V.git('log', 'main', '-1', '--grep=^Lên [0-9]', '--format=%B'))
            self.cu = V.git('rev-parse', m[1]) if m else self.goc
            self.noi(f'bản đang chạy theo sổ trên máy này: {self.cu[:8]} (chạy thử không hỏi máy chủ)')
        else:
            ht = self.may.hien_trang()
            self.cu = ht['ban']
            if self.truoc.get('luot'):
                self.cu = self.truoc['cu']  # lượt chuyển bản lần trước chưa rõ: bước 6 hỏi lại, ở đây giữ mốc cũ
            elif ht['khoa'] == 'ban':
                V.dung('máy chủ đang có gói khác chuyển bản, đợi xong rồi gọi lại')
            if not ht['khoe']:
                self.noi(f"LƯU Ý: ngay lúc này máy chủ chưa khỏe (dịch vụ {ht['dv']}, healthz {ht['song']})")
            if self.cu == 'chua-co':
                V.dung('máy chủ chưa ghi mã bản: lần đầu phải dùng viec.py len ... --lan-dau')
        with contextlib.redirect_stdout(ph_so.Ra(self.nk)):
            V.xem(self.cu)
        nha = set().union(*(ph_len.lam_o_viec(t) for t in self.a.viec))
        ngoai = '\n'.join(x[41:] for x in V.git('log', '--no-merges', '--format=%H %h %s', f'{self.cu}..main', '--', *V.MA).splitlines() if x[:40] not in nha)
        if ngoai and self.goc[:8] not in {str(x)[:8] for x in (self.a.ma, self.truoc.get('goc'), self.truoc.get('ma'))}:
            loi = f'bản chính có {len(ngoai.splitlines())} phần chưa lên, không thuộc việc nào đã nêu:\n' + '\n'.join('  ' + x for x in ngoai.splitlines()[:20]) + f'\nXem kỹ, được duyệt cả các phần này thì thêm --ma {self.goc[:8]}'
            if not self.a.thu:
                V.dung(loi)
            self.noi('chạy thật sẽ dừng: ' + loi.replace('\n', '\n      '))

    # ---------- 2 ----------
    def ghep(self):
        V.git('worktree', 'remove', '--force', self.d, ok=False)
        dau = {t: V.git('rev-parse', f'viec/{t}') for t in self.a.viec}
        cu = self.truoc
        # Chạy tiếp: bản ghép lần trước còn đúng (việc và bản chính không đổi) thì dùng lại nguyên mã đó. Đã gửi lệnh chuyển bản thì chỉ được nói về đúng bản ấy
        dung_lai = bool(cu.get('luot') or cu.get('ma') and cu.get('dau') == dau and self.goc in (cu.get('goc'), cu['ma']))
        V.git('worktree', 'add', '--detach', self.d, cu['ma'] if dung_lai else self.goc)
        for t, m in {} if dung_lai else dau.items():
            r = V.git('merge', '--no-edit', '-m', f'Gộp việc {t}', m, o=self.d, ok=False)
            if r.returncode:
                x = V.git('diff', '--name-only', '--diff-filter=U', o=self.d)
                V.git('merge', '--abort', o=self.d, ok=False)
                V.dung(f'việc {t} trùng chỗ sửa, chưa đổi gì:\n{x or r.stderr}\nVào thư mục việc {t}: git merge main, sửa các tệp trên, commit, rồi gọi lại')
        self.ma = V.git('rev-parse', 'HEAD', o=self.d)
        doi = V.git('diff', '--name-only', self.cu, self.ma, '--', *V.MA).splitlines()
        self.tk |= dict(phan=len(self.a.viec), lan=V.git('rev-list', '--count', '--no-merges', f'{self.cu}..{self.ma}'), tep=len(doi))
        for t, m in dau.items():
            self.noi(f'{t} ({m[:8]})')
        self.noi(f"bản ghép {self.ma[:8]}: {self.tk['lan']} lần sửa, {len(doi)} tệp đổi so với bản đang chạy")
        if not doi:
            (self.noi if self.a.thu else V.dung)('không có gì mới để lên')
        V.kiem_cau_hinh(self.cu, self.ma, self.a.cau_hinh)
        # Biết sớm chỗ sẽ chặn ở bước gộp, khỏi kiểm mười phút rồi mới dừng
        do_dang = {x[3:].strip('"') for x in V.git('status', '--porcelain', '--untracked-files=no').splitlines()}
        if trung := do_dang & set(V.git('diff', '--name-only', self.goc, self.ma).splitlines()):
            V.dung('thư mục bản chính có tệp sửa dở trùng với phần này: ' + ', '.join(sorted(trung)[:8]))
        with contextlib.redirect_stdout(ph_so.Ra(self.nk)):
            V.nhac_tai_lieu(self.d)
        if not self.a.thu:
            self.tt.ghi(ma=self.ma, goc=self.goc, dau=dau, cu=self.cu)

    # ---------- 3 ----------
    def bo_them(self, tam):
        """Các bộ chạy kèm trọn bộ của chot.py, trên đúng bản B sẽ đóng gói. {B}, {PY}, {CONG} được điền lúc mở."""
        bc, o = os.path.join(self.d, 'ban-cat'), os.path.join(V.CHINH, 'ban-cat')

        def bo(ten, f, *ts, uoc, **k):
            sau = ' '.join(f"'{x}'" for x in ts)
            return dict(ten=ten, lenh=['{PY}', '-X', 'utf8', '-B', os.path.join(bc, *f), *ts], cwd='{B}', uoc=uoc, het_gio=480, env={'CONG_BM': '{CONG}', 'PYTHONUTF8': '1'},
                        chay_lai=f"$env:CONG_BM='8850'; $env:PYTHONUTF8='1'; & '{{PY}}' -X utf8 -B '{os.path.join(o, *f)}' " + sau.replace('{CONG}', '8850'), **k)
        # Hai bộ này gọi mạng dồn dập: chạy trùng nhau thì Windows cạn cổng (WinError 10048, đo ngày 30/12/2026), nên chạy lần lượt ở cuối
        ds = [bo(t, ('ra-soat', f), '{B}', '--tam', os.path.join(tam, f[:-3]), uoc=u, mot_minh=True) for t, f, u in (('Bảo mật', 'bao_mat.py', 170), ('Tấn công', 'tan_cong.py', 60))]
        return ds + [bo(t, ('xem-man.py',), '{B}', os.path.join(tam, n), '{CONG}', n, uoc=u, nang=3) for t, n, u in (('Xem màn An Cung, Msmile', 'ban-le', 200), ('Xem màn EIA, Vinalift', 'dich-vu', 150), ('Xem màn Trung tâm, Thezela', 'trung-tam', 150))]

    def kiem(self):
        import json
        import shutil
        cay = V.git('rev-parse', self.ma + '^{tree}')
        slide = os.path.join(os.path.dirname(V.CHINH), 'slide-crm-hai-phong')
        bk = ph_so.ma_bo_kiem('3.14.4', os.path.join(slide, 'du-lieu'), os.path.join(slide, 'cong-cu', 'chup.mjs'))
        tep = os.path.join(self.thu_so, 'kiem', f'{cay}-{bk}.json')
        os.makedirs(os.path.dirname(tep), exist_ok=True)
        so, goi = ph_so.So(tep), os.path.join(V.BC, f'chot-g{self.ma[:8]}.tgz')
        self.nk.ghi(f'mã cây {cay}, mã bộ kiểm {bk}')
        if so.du(goi):
            self.noi(f"cả {len(so.d['xong']['ds'])} bộ đã đạt trên đúng mã này, gói còn nguyên: không chạy lại")
            self.tk['nho'] = len(so.d['xong']['ds'])
        else:
            if os.path.isfile(goi):
                os.remove(goi)  # gói của lần kiểm chưa trọn hoặc đã khác dấu băm: đóng lại
            self.tk['nho'] = len(so.d['muc'])
            tam = os.path.join(tempfile.gettempdir(), 'phat-hanh', 'scratchpad', str(os.getpid()))  # hai bộ bảo mật chỉ chịu ghi vào thư mục tên scratchpad
            os.makedirs(tam)
            try:
                them = os.path.join(tam, 'them.json')
                with open(them, 'w', encoding='utf-8') as f:
                    json.dump(self.bo_them(tam), f, ensure_ascii=False)
                V.kiem(self.ma, self.d, dict(CHOT_DOI=V.git('diff', '--name-only', self.cu, self.ma), CHOT_THEM=them, CHOT_SO=tep, CHOT_DUNG='1', PYTHONUNBUFFERED='1'), self.noi)
            finally:
                shutil.rmtree(tam, ignore_errors=True)
            so = ph_so.So(tep)
        if not so.du(goi) or (thieu := [t for t in IT_NHAT if not so.dat(t)]):
            V.dung('chưa đủ các bộ kiểm bắt buộc: ' + ', '.join(thieu if so.du(goi) else ['sổ kết quả không khớp gói']))
        if bot := [f"{t}: {so.d['muc'][t]['phep'] or 0} phép, phải từ {n}" for t, n in IT_NHAT.items() if (so.d['muc'][t]['phep'] or 0) < n]:
            V.dung('bộ kiểm bị bớt phép: ' + '; '.join(bot))
        if lech := ph_len.soi_goi(goi, self.ma):
            V.dung('gói khác mã đã kiểm: ' + ', '.join(lech[:8]))
        self.so_kiem = so
        self.tk |= dict(bo=len(so.d['muc']), dung_lai=len(so.dung_lai()), phep=so.phep(), goi=os.path.getsize(goi) / 1048576, chap=so.chap_chon(), it=so.it_di(ph_len.lan_truoc(self.thu_so)))

    # ---------- 4 ----------
    def gop(self):
        nay = V.git('rev-parse', 'main')
        if nay == self.ma:
            return self.noi('bản chính đã là mã này')
        if self.truoc.get('luot') and not V.git('merge-base', '--is-ancestor', self.ma, nay, ok=False).returncode:
            return self.noi('bản chính đã có mã này')
        if nay != self.goc:
            V.dung('bản chính vừa đổi trong lúc kiểm, gọi lại để ghép và kiểm trên bản mới')
        with contextlib.redirect_stdout(ph_so.Ra(self.nk)):
            V.dua_vao_main(self.ma)
        self.noi(f'bản chính: {self.goc[:8]} sang {self.ma[:8]}')

    def chay(self):
        a, b = self.a, self.b
        co = {f for f in os.listdir(V.BC) if f.endswith('.tgz')}
        khoa = contextlib.nullcontext() if a.thu else V.Khoa('gop')
        try:
            with khoa:
                self.goc = V.git('rev-parse', 'main')  # có thể vừa đổi trong lúc chờ lượt
                b.chay(1, self.kiem_goi)
                if not a.thu and not a.tiep:
                    self.tt.xoa()
                    self.tt.ghi(kieu='len', a={k: getattr(a, k) for k in ('viec', 'so', 'tom', 'duyet', 'cau_hinh', 'ma')} | {'ghi': os.path.abspath(a.ghi)})
                b.chay(2, self.ghep)
                b.chay(3, self.kiem)
                sau = ph_len.Len(self)
                if a.thu:
                    return sau.ke_hoach()
                b.chay(4, self.gop)
                b.chay(5, sau.chep)
                b.chay(6, sau.chuyen)
                b.chay(7, sau.xac_nhan)
                self.tt.xoa()
                sau.nhan_va_nhanh()
        finally:
            V.git('worktree', 'remove', '--force', self.d, ok=False)
            if a.thu and self.ma and (g := f'chot-g{self.ma[:8]}.tgz') not in co and os.path.isfile(os.path.join(V.BC, g)):
                os.remove(os.path.join(V.BC, g))  # chạy thử không để lại gói; sổ kết quả kiểm thì giữ
            b.bang(ph_len.dong_tong_ket(self))


def doc_loi_goi(argv=None):
    p = argparse.ArgumentParser(prog='len.cmd', allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--khong-tu-giao', dest='khong', nargs='*', default=[], help='mã YC đã tự xem trên CRM là không phải việc tự giao, khi máy này không có khóa đọc')
    p.add_argument('viec', nargs='*', help='tên việc (nhánh viec/<ten>); để trống thì phát hành bản chính hiện có')
    for x, h in (('so', 'số bản, ví dụ 3.74'), ('tom', 'một câu tóm tắt'), ('ghi', 'tệp ghi chú đủ bốn phần'), ('duyet', 'nguyên văn lời người dùng đồng ý'), ('cau-hinh', 'tệp sửa du_an.json trên máy chủ'), ('ma', '8 ký tự mã bản chính đã duyệt, khi có phần không thuộc việc nào đã nêu')):
        p.add_argument('--' + x, default='', help=h)
    for x, h in (('thu', 'chạy thử'), ('tiep', 'chạy tiếp lần đang dở'), ('quay-lai', 'xem cách quay lại bản trước'), ('that', 'dùng với --quay-lai: đổi thật')):
        p.add_argument('--' + x, action='store_true', help=h)
    a = p.parse_args(argv)
    if a.tiep and (a.viec or a.so or a.thu or a.quay_lai):
        p.error('--tiep đứng một mình: lời gọi lần trước đã được nhớ')
    if a.that and not a.quay_lai:
        p.error('--that chỉ đi với --quay-lai')
    return a


def nhac_canh_bao(nk, may):
    if may.canh_bao:
        nk.noi('BƯỚC CUỐI TRÊN MÁY CHỦ CÓ CẢNH BÁO, xem ngay:\n' + '\n'.join('  - ' + x for x in may.canh_bao))


def main(argv=None, may=None, ra=None):
    a, nk = doc_loi_goi(argv), None
    thu_so = os.path.join(V.CHINH, '.git', 'phat-hanh')
    nk = ph_so.NhatKy(os.path.join(V.BC, 'nhat-ky'), ra)
    may = may or ph_may.MayChu(V, nk)
    may.nk = nk
    nk.ghi('lời gọi: ' + subprocess.list2cmdline(argv if argv is not None else sys.argv[1:]))
    cho_tiep = False
    try:
        cu = ph_so.TrangThai(thu_so).doc()
        if a.quay_lai:
            ph_quay.quay_lai(a, nk, may, thu_so)
        else:
            if a.tiep:
                if not cu:
                    V.dung('không có lần phát hành nào đang dở')
                if cu['kieu'] == 'quay':
                    ph_quay.quay_lai(a, nk, may, thu_so, cu)
                    nk.noi('KẾT QUẢ: XONG')
                    nhac_canh_bao(nk, may)
                    return 0
                for k, v in cu['a'].items():
                    setattr(a, k, v)
                nk.noi(f'Chạy tiếp bản {a.so}: ' + (', '.join(a.viec) or 'bản chính hiện có'))
            elif cu and cu.get('luot') and not a.thu:
                V.dung(f"lần trước dở ở bước chuyển bản (lượt {cu['luot']}), chưa rõ máy chủ đã đổi hay chưa. Gọi: .\\len.cmd --tiep")
            cho_tiep = not a.thu
            PhatHanh(a, nk, may, thu_so).chay()
        nk.noi('KẾT QUẢ: ' + ('XONG phần chạy thử, chưa đụng bản chính và máy chủ' if a.thu else 'chỉ xem, chưa đổi gì' if a.quay_lai and not a.that else 'ĐÃ QUAY LẠI bản trước' if a.quay_lai else f'ĐÃ LÊN CRM bản {a.so}'))
        nhac_canh_bao(nk, may)
        return 0
    except (SystemExit, ph_may.MatMang, ph_may.HongMay, KeyboardInterrupt, Exception) as e:
        loi = str(e) or type(e).__name__
        if not isinstance(e, (SystemExit, ph_may.MatMang, ph_may.HongMay, KeyboardInterrupt)):
            import traceback
            nk.ghi(traceback.format_exc())
            loi = f'{type(e).__name__}: {loi}'
        nk.noi('KẾT QUẢ: ' + (loi if loi.startswith('DỪNG') else 'DỪNG: ' + ('bạn bấm dừng' if isinstance(e, KeyboardInterrupt) else loi)))
        if cho_tiep and os.path.isfile(os.path.join(thu_so, 'dang-do.json')):
            nk.noi('Sửa xong thì gọi: .\\len.cmd --tiep   (bộ nào đã đạt trên đúng mã này sẽ không chạy lại)')
        nk.noi(f'Nhật ký: {nk.tep}')
        return 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
