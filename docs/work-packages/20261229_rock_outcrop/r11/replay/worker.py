from redis import Redis
from rq import Queue
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.forest_qualification import _runtime
from wepppy.rq import WepppyRqWorker

# Load once in this dedicated worker, before the work-horse fork.
print(_runtime().inventory.catalog)
conn = Redis(**redis_connection_kwargs(RedisDB.RQ))
WepppyRqWorker([Queue(connection=conn)], connection=conn).work()
