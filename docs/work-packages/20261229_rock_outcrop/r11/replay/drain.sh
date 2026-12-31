set -eu
for r in engine worker web browse;do
 test "$(docker inspect r11-private-$r --format '{{.HostConfig.NetworkMode}}')" = "container:$(cat "$(dirname "$0")/../state/network")"
done
docker exec r11-private-worker python -c 'from redis import Redis; from rq import Queue; from wepppy.config.redis_settings import RedisDB,redis_connection_kwargs;q=Queue(connection=Redis(**redis_connection_kwargs(RedisDB.RQ)));assert q.count==q.started_job_registry.count==q.failed_job_registry.count==0'
docker stop -t 45 r11-private-{engine,worker,web,browse}
