from app.api.v1.routes import auth,roles,permission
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
