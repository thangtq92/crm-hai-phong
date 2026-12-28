set -Eeuo pipefail  # E: lệnh hỏng nằm trong hàm (dem, co_nhat_ky) cũng gọi quay. Thiếu E thì script thoát ngang lúc dịch vụ đang tắt, CRM nằm im
# Thay ma dot 3. Sao luu truoc, khong dung toi du-lieu, du_an.json, kich_ban.json, hinh. Hong thi tu quay lai ban cu.
T=${1:?thieu ten dot}
G=/var/lib/crm-hai-phong; O=/opt/crm-hai-phong
# Mỗi lúc chỉ một gói được lên. Chờ có lượt mới so bản đang chạy: khác bản phiên này đã xem thì không đè
exec 9>/run/crm-len.khoa; flock -w 900 9 || { echo "Goi khac dang len qua 15 phut, chua doi gi"; exit 8; }
if [ -n "${BAN:-}" ]; then
  C=$(cat $O/MA-BAN 2>/dev/null || echo chua-co)
  if [ "$C" != "${CU:-}" ]; then echo "Ban dang chay da doi sang $C, chua doi gi"; exit 7; fi
fi
dem() { python3 -I - <<'PY'
import os, sqlite3
G='/var/lib/crm-hai-phong/du-lieu/'
for m in sorted(x for x in os.listdir(G) if x!='trung-tam' and os.path.isfile(f'{G}{x}/crm.db')):
    c=sqlite3.connect(f'file:{G}{m}/crm.db?mode=ro',uri=True); print(m,*c.execute('SELECT (SELECT COUNT(*) FROM customers),(SELECT COUNT(*) FROM orders),(SELECT COALESCE(SUM(total),0) FROM orders),(SELECT COUNT(*) FROM users),(SELECT COUNT(*) FROM san_pham)').fetchone(), c.execute('PRAGMA quick_check').fetchone()[0])
c=sqlite3.connect(f'file:{G}trung-tam/crm.db?mode=ro',uri=True); print('trung-tam',*c.execute('SELECT (SELECT COUNT(*) FROM tai_khoan),(SELECT COUNT(*) FROM thanh_vien),(SELECT COUNT(*) FROM du_an)').fetchone())
PY
}
# Lỗi ghi thêm vào nhật ký sau lúc tắt bản cũ. Lỗi từ trước thì đã có ở Sổ lỗi, in lại dễ tưởng do bản mới
co_nhat_ky() { find $G/du-lieu -name '*.log' -printf '%s %p\n'; }
loi_moi() { co_nhat_ky | while read -r s f; do c=$(awk -v f="$f" 'substr($0,index($0," ")+1)==f{print $1}' /root/nhat-ky-truoc.txt); c=${c:-0}; if [ "$s" -lt "$c" ]; then c=0; fi; tail -c +$((c+1)) "$f"; done | grep -A15 Traceback | tail -30 || true; }
song() { for i in $(seq 60); do curl -sf http://127.0.0.1:8686/tt/api/toi >/dev/null && [ "$(pgrep -u crm -c python3)" -ge 3 ] && return 0; sleep .5; done; return 1; }
# Goi nam o dau: may chu tu lay ban (tu-len/) de o thu muc rieng cua root vi /tmp ai cung ghi duoc; day tu may ca nhan thi van o /tmp
X=${GOI_O:-/tmp}
S=$X/sao-luu-crm; if [ -f "$S-$T" ]; then S="$S-$T"; fi
install -m 755 -o root -g root "$S" /usr/local/sbin/sao-luu-crm
N=$(mktemp -d); tar -xzf "$X/ma-$T.tgz" --no-same-owner -C "$N"
# Dịch sẵn mã khi bản cũ còn đang chạy, để lúc mở lại sáu tiến trình khỏi cùng dịch một lượt (đo 28/12: mỗi tiến trình 1,5 đến 2 giây CPU còn 0,4).
# checked-hash: tệp .py đổi thì Python tự bỏ bản dịch cũ. Dịch hỏng thì thôi, chỉ mở chậm hơn
nice -n 15 python3 -m compileall -q --invalidation-mode checked-hash -s "$N" -p "$O" "$N/loi" "$N/trung_tam" </dev/null >/dev/null 2>&1 || true
DOI=0
quay() {
  trap - ERR; set +e; { echo "KHONG LEN, quay lai ban cu"; journalctl -u crm -n 30 --no-pager -o cat; } >&2
  systemctl stop crm || true
  if [ $DOI = 1 ]; then rm -rf $O; mv $O.truoc $O; rm -rf $G/du_an; cp -a /root/du_an.truoc $G/du_an; fi
  systemctl start crm; exit 1
}
trap quay ERR
systemctl stop crm
/usr/local/sbin/sao-luu-crm >/dev/null; cp -p "/var/backups/crm-hai-phong/crm-$(date +%F).tgz" "/root/truoc-$T.tgz"
dem > /root/truoc.txt; co_nhat_ky > /root/nhat-ky-truoc.txt
rm -rf /root/du_an.truoc; cp -a $G/du_an /root/du_an.truoc
rm -rf $O.truoc; mv $O $O.truoc; DOI=1; mkdir $O; cp -r "$N"/chay.py "$N"/loi "$N"/trung_tam $O/; if [ -n "${BAN:-}" ]; then echo "$BAN" > $O/MA-BAN; fi; chown -R root:root $O; chmod -R u=rwX,go=rX $O
cp -r "$N"/du_an/. $G/du_an/
# Dot nao them khai bao trong du_an.json, kich_ban.json thi gui kem /tmp/cau-hinh-<dot>.py; quyen file chinh lai ngay sau
if [ -f "$X/cau-hinh-$T.py" ]; then python3 -I -X utf8 "$X/cau-hinh-$T.py" $G/du_an/msmile; fi
chown -R crm:crm $G/du_an; chmod -R u=rwX,go= $G/du_an
systemctl start crm 9>&-
song || quay
trap - ERR
# Tu day ban moi DA chay va khoe. Buoc nao hong cung chi bao to, khong duoc dung ngang: dung ngang thi khach thue nam im,
# may goi len tuong chua len (da xay ra 28/12 khi len 3.74). Dong bat dau bang CANH BAO duoc viec.py, len.cmd nhac lai o cuoi.
set +e
echo "DA LEN ban ${BAN:-khong ghi ma}, buoc cuoi: doi chieu, sao luu, khach thue"
# Mọi dự án mở xong mới đối chiếu, sao lưu, mở lại khách thuê: làm sớm thì tranh máy với chính dự án đang mở
D=$SECONDS; K=1; for i in $(seq 90); do if curl -sf http://127.0.0.1:8686/healthz >/dev/null; then K=0; break; fi; sleep 1; done
if [ $K = 0 ]; then echo "moi du an da mo sau $((SECONDS-D)) giay"; else echo "CANH BAO: SAU 90 GIAY VAN CO DU AN CHUA MO, xem ngay man Suc khoe he thong"; fi
# Du an vua them con dang tao bang thi cho, toi da 1 phut
for i in $(seq 15); do sleep 4; if dem > /root/sau.txt 2>/dev/null; then break; fi; done; dem > /root/sau.txt || echo "CANH BAO: KHONG DEM DUOC SO LIEU SAU KHI LEN, xem ngay"; cat /root/sau.txt; cmp /root/truoc.txt /root/sau.txt && echo "SO LIEU KHOP TRUOC VA SAU" || { echo "SO LIEU KHAC TRUOC (co the do don moi vua dong bo):"; diff /root/truoc.txt /root/sau.txt || true; }
echo "dich vu $(systemctl is-active crm), tien trinh $(pgrep -u crm -c python3)"
L=$(loi_moi); if [ -n "$L" ]; then echo "LOI MOI SAU KHI LEN:"; echo "$L"; else echo "khong co loi moi trong nhat ky"; fi
/usr/local/sbin/sao-luu-crm >/root/sao-luu-sau.txt 2>&1; K=$?; tail -2 /root/sao-luu-sau.txt
if [ $K != 0 ]; then echo "CANH BAO: SAO LUU SAU KHI LEN HONG (ma $K). Ban luu truoc khi len van con: /root/truoc-$T.tgz. Chay lai: /usr/local/sbin/sao-luu-crm"; fi
rm -rf "$N"
# /root/truoc-*.tgz la DU LIEU ngay truoc moi dot (khong phai goi ma), dung de quay lai. Giu 3 goi moi nhat la du quay lai.
# Mac dinh chi liet ke. Xoa that phai co chu du an dong y, chay voi DON_DIEM_CU=dong-y
mapfile -t DC < <(ls -1t /root/truoc-*.tgz 2>/dev/null | tail -n +4)
if [ ${#DC[@]} -gt 0 ]; then
  echo "DIEM QUAY LAI CU: ${#DC[@]} goi, $(du -cm -- "${DC[@]}" | tail -1 | cut -f1) MB, tu $(date -r "${DC[-1]}" +%d/%m) toi $(date -r "${DC[0]}" +%d/%m)"
  if [ "${DON_DIEM_CU:-}" = dong-y ]; then rm -- "${DC[@]}"; echo "Da xoa ${#DC[@]} goi, con 3 goi moi nhat"; else echo "Chi liet ke, chua xoa goi nao"; fi
fi
# Khach thue dung chung ma nay: mo lai lan luot tung khach. Hong thi bao, khong keo ban cua cong ty lui lai
if [ -x /usr/local/sbin/khach-crm ]; then /usr/local/sbin/khach-crm mo-lai || echo "CANH BAO: CO KHACH THUE CHUA MO LAI DUOC, xem ngay. Chay lai: /usr/local/sbin/khach-crm mo-lai"; fi
exit 0
