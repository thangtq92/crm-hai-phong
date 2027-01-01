#!/bin/bash
# Chạy cả hai bộ thử tấn công trên Linux với dữ liệu bịa sinh tại chỗ, khoảng 3 phút:
#   bash ban-cat/ra-soat/chay-linux.sh <thư mục tạm, đường dẫn phải có chữ scratchpad>
# Còn một phép lọt thì thoát mã 1. Trên GitHub thì đưa kết quả sang bước ghi sổ.
set -u
cd "$(dirname "$0")/../.."
T=$1/tan-cong-$$
mkdir -p "$T"
P="python3 -X utf8 -u -B ban-cat/ra-soat"
$P/sinh_mau.py "$T/mau" || exit 1
export MAU_THU=$T/mau
# Bốn cổng liền nhau đang trống: hai phiên cùng chạy mà chung cổng thì bên này đăng nhập nhầm vào máy bên kia, báo hỏng oan
C=$(python3 -c '
import os, socket
def trong(c):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", c)) != 0
print(next(c for c in (8842 + (os.getpid() * 4 + i * 4) % 1000 for i in range(250)) if all(trong(c + k) for k in range(4))))') || exit 1
CONG_BM=$C $P/bao_mat.py . --tam "$T" > "$T/1.txt" 2>&1 & A=$!
CONG_BM=$((C + 2)) $P/tan_cong.py . --tam "$T" > "$T/2.txt" 2>&1 & B=$!
wait $A; a=$?
wait $B; b=$?
grep -hv '^ĐẠT' "$T/1.txt" "$T/2.txt"
[ $a = 0 ] && [ $b = 0 ] || { echo "HỎNG: bao_mat $a, tan_cong $b"; exit 1; }
$P/ket_qua.py tep "$T/kq.json" && [ -s "$T/kq.json" ] || exit 1
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  python3 -X utf8 -c 'import json,sys; print("kq=" + json.dumps(json.load(open(sys.argv[1], encoding="utf-8")), ensure_ascii=False))' "$T/kq.json" >> "$GITHUB_OUTPUT"
fi
rm -rf "$T"
