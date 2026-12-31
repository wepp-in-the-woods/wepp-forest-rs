source "$(dirname "$0")/runtime.sh"
service=r11-private-$1
case "$1" in
 engine) run_r11 -m uvicorn --factory wepppy.forest_qualification:application --port 8001;;
 browse) run_r11 -m uvicorn wepppy.microservices.browse:app --port 8002;;
 web) run_r11 -m gunicorn --bind 127.0.0.1:8000 --certfile /state/web.pem --keyfile /state/web.key --timeout 150 wepppy.weppcloud.app:app;;
 worker) run_r11 /ops/worker.py;;
esac
