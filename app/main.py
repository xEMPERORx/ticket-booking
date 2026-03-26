from app.api.v1.routes import auth,roles,permission
from app.api.v1.routes.manage import movie,screen,seat_master,theater
from app.api.v1.routes.shows import booking,show,showseat
from fastapi import FastAPI
from app.middleware.logger_middelware import register_logger_middelware
from app.middleware.ratelimiting_middelware import register_ratelimit_middelware

from app.error.register_error import register_exception


app = FastAPI()

register_logger_middelware(app)
register_ratelimit_middelware(app)
register_exception(app)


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
