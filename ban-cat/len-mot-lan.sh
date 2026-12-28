# Chạy một kịch bản trên máy chủ đúng MỘT lần cho mỗi mã lượt, tách khỏi đường mạng: rớt mạng giữa chừng thì nó vẫn chạy trọn.
#   bash len-mot-lan.sh bat <lượt> <kịch bản> <sha256 của kịch bản> [tham số...]   biến môi trường BAN, CU, VE được giữ nguyên
#   bash len-mot-lan.sh xem <lượt> <đã đọc bao nhiêu byte> <chờ tối đa mấy giây>
# Dòng đầu của xem: "TT <CHUA|DANG|XONG|DUT> <mã thoát> <tổng số byte>", sau đó là chữ in ra kể từ chỗ đã đọc.
set -u
G=${LEN_GOC:-/var/lib/crm-len}; VIEC=${1:-}; LUOT=${2:-}
case $LUOT in ''|*[!0-9a-z-]*) echo "ma luot sai"; exit 64;; esac
D=$G/$LUOT
con_song() { [ -f "$D/pid" ] && kill -0 "$(cat "$D/pid")" 2>/dev/null; }
case $VIEC in
bat)
  KB=$3; SHA=$4; shift 4
  mkdir -p "$G"; chmod 700 "$G"
  if [ -d "$D" ]; then echo DA-BAT; exit 0; fi
  # /tmp ai cũng ghi được: chỉ chạy đúng tệp vừa gửi
  [ "$(sha256sum "$KB" | cut -d' ' -f1)" = "$SHA" ] || { echo "kich ban tren may chu khac ban vua gui, chua chay"; exit 65; }
  mkdir "$D" 2>/dev/null || { echo DA-BAT; exit 0; }   # hai lệnh tới cùng lúc: chỉ một lệnh tạo được thư mục
  cp "$KB" "$D/chay.sh"
  RIENG=$(command -v setsid || true)
  # shellcheck disable=SC2016
  $RIENG nohup bash -c 'D=$1; shift; echo $$ >"$D/pid"; bash "$D/chay.sh" "$@" >"$D/ra.txt" 2>&1; echo $? >"$D/ma.tam"; mv "$D/ma.tam" "$D/ma.txt"' crm-len "$D" "$@" </dev/null >/dev/null 2>&1 &
  # Giữ 10 lượt gần nhất
  ls -1dt "$G"/*/ 2>/dev/null | tail -n +11 | while read -r c; do rm -rf "$c"; done
  echo DA-BAT;;
xem)
  [ -d "$D" ] || { echo "TT CHUA 0 0"; exit 0; }
  for _ in $(seq "${4:-1}"); do
    if [ -f "$D/ma.txt" ]; then break; fi
    if [ -f "$D/pid" ] && ! con_song; then break; fi
    sleep 1
  done
  [ -f "$D/ra.txt" ] && RA=$D/ra.txt || RA=/dev/null
  if [ -f "$D/ma.txt" ]; then TT="XONG $(cat "$D/ma.txt")"; elif [ ! -f "$D/pid" ] || con_song; then TT="DANG 0"
  else sleep 1; if [ -f "$D/ma.txt" ]; then TT="XONG $(cat "$D/ma.txt")"; else TT="DUT 0"; fi; fi   # có thể vừa xong ngay giữa hai lần xem
  # Đang chạy thì chỉ đưa tới hết dòng cuối đã đủ, không cắt ngang chữ
  if [ "$TT" = "DANG 0" ]; then N=$(head -n "$(wc -l <"$RA")" "$RA" | wc -c); else N=$(wc -c <"$RA"); fi
  N=$((N)); TU=${3:-0}
  echo "TT $TT $N"
  if [ "$N" -gt "$TU" ]; then tail -c +"$((TU + 1))" "$RA" | head -c "$((N - TU))"; fi;;
*) echo "viec la: $VIEC"; exit 64;;
esac
