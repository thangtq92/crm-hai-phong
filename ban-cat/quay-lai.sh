set -Eeuo pipefail   # E: lenh hong trong ham cung goi bay ERR, khong thi thoat ngang luc dich vu dang tat
# Doi cho ban dang chay va ban truoc no. BAN = ban dang chay, VE = ban se quay ve (ma day du cua git).
# KHONG lui du lieu: don, khach, tin nhan co sau khi len ban moi van con nguyen. Giu du_an.json, kich_ban.json, hinh dang co.
# Ban cu khong chay duoc thi tu doi lai ban dang dung. Chay xong co the chay lan nua de tro lai ban moi.
G=/var/lib/crm-hai-phong; O=/opt/crm-hai-phong; R=/root
: "${BAN:?thieu BAN}" "${VE:?thieu VE}"
exec 9>/run/crm-len.khoa; flock -w 900 9 || { echo "Goi khac dang len qua 15 phut, chua doi gi"; exit 8; }
A=$(cat "$O/MA-BAN" 2>/dev/null || echo chua-co); B=$(cat "$O.truoc/MA-BAN" 2>/dev/null || echo chua-co)
if [ "$A" != "$BAN" ] || [ "$B" != "$VE" ]; then echo "Dang chay $A, ban cat $B: khac dieu da xem, chua doi gi"; exit 7; fi
[ -f "$O.truoc/chay.py" ] && [ -d "$R/du_an.truoc" ] || { echo "Ban cat khong du tep, chua doi gi"; exit 7; }
song() { for _ in $(seq "${CHO:-60}"); do curl -sf http://127.0.0.1:8686/tt/api/toi >/dev/null && [ "$(pgrep -u crm -c python3)" -ge 3 ] && return 0; sleep .5; done; return 1; }
# Ma rieng cua du an: chep chong tu $1, tru khai bao va anh do quan tri sua tren may chu
ma_du_an() { tar -C "$1" --exclude=du_an.json --exclude=kich_ban.json --exclude=hinh --exclude=lich-su -cf - . | tar -C "$G/du_an" -xf -; chown -R crm:crm "$G/du_an"; chmod -R u=rwX,go= "$G/du_an"; }
doi_cho() { mv "$O" "$O.tam"; mv "$O.truoc" "$O"; mv "$O.tam" "$O.truoc"; }
"/usr/local/sbin/sao-luu-crm" >/dev/null
rm -rf "$R/du_an.sau"; cp -a "$G/du_an" "$R/du_an.sau"
XONG=0
hong() {
  trap - ERR; set +e; { echo "KHONG QUAY LAI DUOC, tro ve ban dang dung truoc do"; journalctl -u crm -n 30 --no-pager -o cat; } >&2
  systemctl stop crm
  if [ -d "$O.tam" ]; then if [ -d "$O" ]; then mv "$O" "$O.truoc"; fi; mv "$O.tam" "$O"; elif [ "$XONG" = 1 ]; then doi_cho; fi   # dut giua hai lan doi ten cung tra ve dung cho
  ma_du_an "$R/du_an.sau"
  systemctl start crm; exit 1
}
trap hong ERR
systemctl stop crm
doi_cho; XONG=1
ma_du_an "$R/du_an.truoc"
systemctl start crm 9>&-
song || hong
trap - ERR
set +e   # da ve ban truoc va khoe: buoc cuoi hong chi canh bao, khong bo do phan mo lai khach thue
rm -rf "$R/du_an.truoc"; mv "$R/du_an.sau" "$R/du_an.truoc" || echo "CANH BAO: chua cat duoc ma du an cua ban vua bo, khong tro lai ban do bang lenh nay duoc"
echo "DA QUAY LAI ban $(cat "$O/MA-BAN")"
if [ -x "/usr/local/sbin/khach-crm" ]; then "/usr/local/sbin/khach-crm" mo-lai || echo "CANH BAO: CO KHACH THUE CHUA MO LAI DUOC, xem ngay. Chay lai: /usr/local/sbin/khach-crm mo-lai"; fi
exit 0
