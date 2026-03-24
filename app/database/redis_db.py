from app.settings import Config
import redis

def redis_connect():
    redis_client = redis.Redis(host=Config.REDIS_HOST,port=Config.REDIS_PORT,db=0)
    return redis_client
