#!/bin/bash
# Cai chuong trinh trong CRM len may chu. Chay lai duoc nhieu lan, khong dung CRM dang chay.
# Go bo: systemctl disable --now canh-crm.timer
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "$D/canh_crm.py"
install -d -m 750 -o root -g crm /var/lib/crm-canh
install -m 755 -o root -g root "$D/canh_crm.py" /usr/local/sbin/canh-crm
cat > /etc/systemd/system/canh-crm.service <<'HET'
[Unit]
Description=Trong CRM, hong thi mo lai
[Service]
Type=oneshot
Environment=TZ=Asia/Ho_Chi_Minh LANG=C.UTF-8
ExecStart=/usr/local/sbin/canh-crm
TimeoutStartSec=4min
HET
cat > /etc/systemd/system/canh-crm.timer <<'HET'
[Unit]
Description=Trong CRM, moi phut mot lan
[Timer]
OnBootSec=3min
OnUnitInactiveSec=1min
AccuracySec=5s
[Install]
WantedBy=timers.target
HET
systemctl daemon-reload
systemctl enable --now canh-crm.timer
systemctl start canh-crm.service
systemctl is-active canh-crm.timer; cat /var/lib/crm-canh/tinh-trang.json; echo
