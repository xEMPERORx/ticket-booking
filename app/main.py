import asyncio
from contextlib import asynccontextmanager
from app.api.v1.routes import auth, email,google_oauth, payment,roles,permission, search
from app.api.v1.routes.manage import event, movie,screen,seat_master,theater
from app.api.v1.routes.shows import booking, event_booking, eventseat,show,showseat
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.cors import CORSMiddleware
from app.core.esclient import INDEX_CONFIG, close_es_client,es_client
from app.middleware.logger_middelware import register_logger_middelware
from app.middleware.ratelimiting_middelware import register_ratelimit_middelware
from app.error.register_error import register_exception
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware
from app.settings import Config
from app.worker import monitor_seat_locks
import redis.asyncio as redis

@asynccontextmanager
async def lifespan(app: FastAPI):
    index_name = "search_index"
    try:
        redis_client = redis.from_url(Config.REDIS_URL, decode_responses=True)
        worker_task = asyncio.create_task(monitor_seat_locks(redis_client))
        if await es_client.ping():
            print("Connected to Elasticsearch successfully!")

            exists = await es_client.indices.exists(index=index_name)
            if not exists:
                await es_client.indices.create(index=index_name, body=INDEX_CONFIG)
                print(f"Index '{index_name}' created with custom mapping.")
        else:
            print("Elasticsearch ping failed!")
    except Exception as e:
        print(f"Error during ES initialization: {e}")

    yield
    worker_task.cancel()
    await close_es_client()
    print("Elasticsearch connection closed.")
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    await redis.close()



app = FastAPI(lifespan=lifespan)


register_logger_middelware(app)
register_ratelimit_middelware(app)

app.add_middleware(
    SessionMiddleware,
    secret_key="07236367cef3194c6237067352340905904c1e4a547f09f72d1383d5868c15da"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception(app)

app.include_router(google_oauth.router)
app.include_router(email.router,prefix='/api/v1/email')
app.include_router(auth.router, prefix='/api/v1/auth')
app.include_router(roles.router,prefix='/api/v1/role')
app.include_router(permission.router,prefix='/api/v1/permission')

app.include_router(search.router,prefix='/api/v1')
app.include_router(movie.router, prefix='/api/v1/movies')
app.include_router(theater.router, prefix='/api/v1/theaters')
app.include_router(screen.router, prefix='/api/v1/screens')
app.include_router(seat_master.router, prefix='/api/v1/seats')
app.include_router(show.router, prefix='/api/v1/shows')
app.include_router(showseat.router, prefix='/api/v1/show-seats')
app.include_router(booking.router, prefix='/api/v1/bookings')
app.include_router(payment.router)


app.include_router(event.router, prefix='/api/v1/events')
app.include_router(eventseat.router, prefix='/api/v1/event-show-seats')
app.include_router(event_booking.router, prefix='/api/v1/event-bookings')
