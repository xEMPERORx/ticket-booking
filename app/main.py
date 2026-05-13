from contextlib import asynccontextmanager
from app.api.v1.routes import auth, email,google_oauth, payment,roles,permission
from app.api.v1.routes.manage import event, movie,screen,seat_master,theater
from app.api.v1.routes.shows import booking, event_booking, eventseat,show,showseat
from fastapi import FastAPI
from app.middleware.logger_middelware import register_logger_middelware
from app.middleware.ratelimiting_middelware import register_ratelimit_middelware
from app.error.register_error import register_exception
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from app.settings import Config


def _parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield



app = FastAPI(lifespan=lifespan)


register_logger_middelware(app)
register_ratelimit_middelware(app)

app.add_middleware(
    SessionMiddleware,
    secret_key=Config.SECRET_KEY
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_csv(Config.CORS_ORIGINS),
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
