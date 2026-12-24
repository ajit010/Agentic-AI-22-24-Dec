#!/usr/bin/env bash
# Trainer only. Run in this extracted folder on the Ubuntu VM with Docker Engine.
set -eu
cd "$(dirname "$0")"
name=ops-module11
sudo docker version
if sudo docker container inspect "$name" >/dev/null 2>&1; then
  echo "A container named $name already exists. Inspect it before repeating this demo."
  exit 1
fi
python3 15_setup.py
sudo docker build -t ops-assistant:1.0 .
sudo docker run -d --name "$name" --env-file lab.env -e LAB_ENV=vm-demo \
    -p 127.0.0.1:8000:8000 ops-assistant:1.0
for attempt in {1..60}; do
  if curl -fsS --max-time 3 http://127.0.0.1:8000/health 2>/dev/null; then
    echo
    sudo docker exec "$name" python 16_check_api.py
    sudo docker logs --tail 8 "$name"
    echo "Service left running. After review, run sudo docker rm -f $name"
    exit 0
  fi
  sleep 2
done
sudo docker logs --tail 30 "$name"
echo "Service did not start within the check window."
exit 1
