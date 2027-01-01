"""Kho riêng của cổng (cong-api.db): đối tác, khóa dạng băm, lượt gửi, nhật ký. Không có tên, số điện thoại khách. Không liên quan kho của CRM.
Mỗi việc mở một kết nối ngắn, không giữ khóa ghi trong lúc gọi mạng."""
import contextlib
import datetime as dt
import os
import secrets
import sqlite3

from .loi_api import LoiApi

GIU_NHAT_KY = 90  # ngày
SCHEMA = """
CREATE TABLE IF NOT EXISTS doi_tac(ma TEXT PRIMARY KEY, ten TEXT NOT NULL, du_an TEXT NOT NULL, bat INTEGER NOT NULL DEFAULT 1, tran_phut INTEGER NOT NULL, tran_ngay INTEGER NOT NULL,
  webhook INTEGER NOT NULL DEFAULT 0, webhook_lan INTEGER NOT NULL DEFAULT 0, tao TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS khoa(ma TEXT PRIMARY KEY, doi_tac TEXT NOT NULL REFERENCES doi_tac(ma), bam TEXT NOT NULL, tao TEXT NOT NULL, het TEXT NOT NULL DEFAULT '', bo TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS khoa_dt ON khoa(doi_tac);
-- tt: cho (chưa biết CRM nhận chưa), xong, tu_choi (dữ liệu sai). so: số lần tính vào trần ngày của luc. ly_do: chỉ cho nội bộ, không bao giờ trả cho đối tác
CREATE TABLE IF NOT EXISTS luot(doi_tac TEXT NOT NULL REFERENCES doi_tac(ma), ma_lan TEXT NOT NULL, than TEXT NOT NULL, ma TEXT NOT NULL UNIQUE, luc TEXT NOT NULL, tt TEXT NOT NULL, so INTEGER NOT NULL DEFAULT 1, ly_do TEXT NOT NULL DEFAULT '', PRIMARY KEY(doi_tac, ma_lan));
CREATE INDEX IF NOT EXISTS luot_luc ON luot(doi_tac, luc);
CREATE TABLE IF NOT EXISTS nhat_ky(id INTEGER PRIMARY KEY, luc TEXT NOT NULL, doi_tac TEXT, viec TEXT NOT NULL, http INTEGER NOT NULL, ma TEXT NOT NULL DEFAULT '', ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cai_dat(ten TEXT PRIMARY KEY, gia_tri TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS nk_luc ON nhat_ky(luc);
"""


def bay_gio(them_gio=0):
    return (dt.datetime.now() + dt.timedelta(hours=them_gio)).isoformat(timespec='seconds')


class Kho:
    def __init__(self, thu_muc):
        os.makedirs(thu_muc, mode=0o700, exist_ok=True)
        self.tep = os.path.join(thu_muc, 'cong-api.db')
        os.close(os.open(self.tep, os.O_CREAT | os.O_RDWR, 0o600))
        with self._noi() as c:
            c.execute('PRAGMA journal_mode=WAL')
            c.executescript(SCHEMA)
            c.execute('DELETE FROM nhat_ky WHERE luc<?', (bay_gio(-24 * GIU_NHAT_KY),))
            # Khóa băm thân để nhận ra gửi lại: riêng của kho, không dính khóa nối, nên đổi khóa nối thì lượt gửi lại cũ vẫn khớp
            c.execute("INSERT OR IGNORE INTO cai_dat VALUES('khoa_than',?)", (secrets.token_hex(32),))
            self.khoa_than = bytes.fromhex(c.execute("SELECT gia_tri FROM cai_dat WHERE ten='khoa_than'").fetchone()[0])

    @contextlib.contextmanager
    def _noi(self):
        c = sqlite3.connect(self.tep, timeout=5, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON')
            yield c
        finally:
            c.close()

    @contextlib.contextmanager
    def ghi(self):
        with self._noi() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                yield c
            except BaseException:
                c.execute('ROLLBACK')
                raise
            c.execute('COMMIT')

    def mot(self, cau, *a):
        with self._noi() as c:
            r = c.execute(cau, a).fetchone()
            return dict(r) if r else None

    def nhieu(self, cau, *a):
        with self._noi() as c:
            return [dict(r) for r in c.execute(cau, a)]

    # ---------- Đối tác, khóa ----------
    def theo_khoa(self, ma):
        """Đối tác đang bật và dạng băm của một khóa còn hạn, chưa thu."""
        return self.mot("SELECT d.*,k.bam FROM khoa k JOIN doi_tac d ON d.ma=k.doi_tac WHERE k.ma=? AND k.bo='' AND (k.het='' OR k.het>?) AND d.bat=1", ma, bay_gio())

    def theo_ma(self, ma):
        return self.mot('SELECT * FROM doi_tac WHERE ma=? AND bat=1', ma)

    # ---------- Lượt gửi ----------
    def giu_luot(self, d, ma_lan, than):
        """Ghi lượt gửi trước khi gọi CRM. Trả (mã lượt, đã xong từ trước chưa). Cùng mã mà khác nội dung thì 409, trừ khi lần trước CRM từ chối."""
        with self.ghi() as c:
            r = c.execute('SELECT * FROM luot WHERE doi_tac=? AND ma_lan=?', (d['ma'], ma_lan)).fetchone()
            if r and r['tt'] != 'tu_choi':
                if r['than'] != than:
                    raise LoiApi(409, 'Idempotency-Key này đã dùng cho một khách khác. Mỗi khách dùng một mã mới')
                return r['ma'], r['tt'] == 'xong'
            if c.execute('SELECT COALESCE(SUM(so),0) FROM luot WHERE doi_tac=? AND luc>=?', (d['ma'], bay_gio()[:10])).fetchone()[0] >= d['tran_ngay']:
                raise LoiApi(429, 'Đã đủ số khách được gửi trong hôm nay. Mai gửi tiếp', 3600)
            if r:  # gửi lại sau khi bị từ chối cũng là một lượt trong ngày
                c.execute("UPDATE luot SET than=?,tt='cho',so=CASE WHEN luc>=? THEN so+1 ELSE 1 END,luc=? WHERE ma=?", (than, bay_gio()[:10], bay_gio(), r['ma']))
                return r['ma'], False
            ma = secrets.token_hex(12)
            c.execute("INSERT INTO luot(doi_tac,ma_lan,than,ma,luc,tt) VALUES(?,?,?,?,?,'cho')", (d['ma'], ma_lan, than, ma, bay_gio()))
            return ma, False

    def chot_luot(self, ma, tt, ly_do=''):
        """Đã xong thì không lùi về từ chối, kể cả khi hai lượt gửi lại chạy cùng lúc."""
        with self.ghi() as c:
            c.execute("UPDATE luot SET tt=?,ly_do=? WHERE ma=? AND tt<>'xong'", (tt, ly_do, ma))

    def luot_cua(self, doi_tac, ma):
        return self.mot('SELECT ma,tt,luc FROM luot WHERE ma=? AND doi_tac=?', ma, doi_tac)

    def sao_luu(self, dich):
        """Bản chép trọn vẹn cả khi cổng đang chạy. Tệp đích phải chưa có."""
        os.close(os.open(dich, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        with self._noi() as c, contextlib.closing(sqlite3.connect(dich)) as d:
            c.backup(d)
            if d.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise sqlite3.DatabaseError('bản sao hỏng')

    def nhat_ky(self, doi_tac, viec, http, ma, ms):
        with self.ghi() as c:
            i = c.execute('INSERT INTO nhat_ky(luc,doi_tac,viec,http,ma,ms) VALUES(?,?,?,?,?,?)', (bay_gio(), doi_tac, viec, http, ma, ms)).lastrowid
            if i % 1000 == 0:
                c.execute('DELETE FROM nhat_ky WHERE luc<?', (bay_gio(-24 * GIU_NHAT_KY),))
