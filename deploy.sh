#!/bin/bash
# Step 6. out/ + serve.py + index.html → server HOST, site https://DOMAIN. Leaves marks (/opt/posts/state) untouched.
# Needs: Ubuntu/Debian, ssh key login as root or as a user with passwordless sudo, DNS A record DOMAIN → server IP.
set -euo pipefail
cd "$(dirname "$0")"
get() { grep -E "^$1=" kit.env | tail -1 | cut -d= -f2- | sed 's/[[:space:]]*$//'; }  # not sourced: SRC_DIR may contain spaces
HOST=$(get HOST); D=$(get DOMAIN); PORT=$(get PORT); PORT=${PORT:-8790}
[ -n "$HOST" ] && [ -n "$D" ] || { echo "set HOST and DOMAIN in kit.env"; exit 1; }
S=""; [ "$(ssh -o BatchMode=yes $HOST id -u)" = 0 ] || S="sudo "  # non-root user → sudo
[ -f out/auth.json ] || { echo "no out/auth.json: run python3 set_password.py"; exit 1; }
ssh -o BatchMode=yes $HOST "${S}bash -c 'id posts >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin -d /opt/posts posts; mkdir -p /opt/posts/state /opt/posts/files'"
ssh -o BatchMode=yes $HOST "${S}bash -c 'command -v nginx >/dev/null && command -v certbot >/dev/null && command -v rsync >/dev/null || (apt-get update -q && apt-get install -yq nginx certbot python3-certbot-nginx rsync)'"
rsync -a --no-owner --no-group --rsync-path="${S}rsync" out/media out/thumb out/mute $HOST:/opt/posts/files/
rsync -a --no-owner --no-group --rsync-path="${S}rsync" serve.py index.html out/items.json out/auth.json $HOST:/opt/posts/
ssh -o BatchMode=yes $HOST ${S}env D=$D PORT=$PORT bash -s <<'R'
set -euo pipefail
chown -R root:posts /opt/posts; chown -R posts:posts /opt/posts/state; chown -R root:www-data /opt/posts/files
chmod 755 /opt/posts; chmod 640 /opt/posts/auth.json /opt/posts/items.json /opt/posts/serve.py /opt/posts/index.html
chmod 700 /opt/posts/state; find /opt/posts/files -type d -exec chmod 750 {} +; find /opt/posts/files -type f -exec chmod 640 {} +
cat > /etc/systemd/system/posts.service <<U
[Unit]
Description=posts page
After=network.target
[Service]
User=posts
Environment=PORT=$PORT
ExecStart=/usr/bin/python3 /opt/posts/serve.py
Restart=always
MemoryMax=120M
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/opt/posts/state
[Install]
WantedBy=multi-user.target
U
[ -f /etc/nginx/sites-available/posts ] || cat > /etc/nginx/sites-available/posts <<N
server {
    listen 80;
    server_name $D;
    client_max_body_size 16k;
    add_header X-Robots-Tag "noindex, nofollow" always;
    location / {
        proxy_pass http://127.0.0.1:$PORT;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
    location /_files/ {
        internal;
        alias /opt/posts/files/;
    }
}
N
ln -sf /etc/nginx/sites-available/posts /etc/nginx/sites-enabled/posts
systemctl daemon-reload; systemctl enable -q posts; systemctl restart posts
sed -i 's/client_max_body_size 16k;/client_max_body_size 6m;/' /etc/nginx/sites-available/posts
nginx -t 2>&1 | tail -1; systemctl reload nginx
! command -v ufw >/dev/null || ! ufw status | grep -q 'Status: active' || ufw allow 80,443/tcp >/dev/null  # open the firewall if ufw is on
grep -q ssl_certificate /etc/nginx/sites-available/posts || certbot --nginx -d $D -n --redirect --agree-tos --register-unsafely-without-email 2>&1 | tail -4
sleep 1; systemctl is-active posts; df -h / | tail -1
R
