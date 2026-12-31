source "$(dirname "$0")/runtime.sh"
image=wepppy-disturbed-oss:r10-105c6e0
service=r11-private-$1
case "$1" in
 engine) run_r11 -m uvicorn wepppy.microservices.rq_engine:app --port 8001;;
 worker) run_r11 /ops/ordinary_worker.py;;
 browse) run_r11 -m uvicorn wepppy.microservices.browse:app --port 8002;;
 web) run_r11 -m gunicorn --bind 127.0.0.1:8000 --certfile /state/web.pem --keyfile /state/web.key --timeout 150 wepppy.weppcloud.app:app;;
esac
