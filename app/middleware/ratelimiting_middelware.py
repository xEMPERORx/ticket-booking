from fastapi import Request, FastAPI,HTTPException
from app.core.fixed_window_ratelimit import FixedWindowLimiter
from app.error.custom_exception import RateLimit
import logging

logger = logging.getLogger("todo")

limiter = FixedWindowLimiter(requests=10,window_seconds=60)


def register_ratelimit_middelware(app:FastAPI):

    @app.middleware('http')
    async def rate_limit_middleware(request: Request, call_next):
        client_ip = request.client.host

        logger.info(f"Request: In RateLIMITING from {client_ip}")

        try:
            if not limiter.is_allowed(client_ip):
                raise RateLimit(
                    message="Too many request please have some paitaince",
                    headers={
                        "X-RateLimit-Limit": str(limiter.requests),
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": str(limiter.window)
                    }
                )

            response = await call_next(request)

            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(limiter.requests)
            response.headers["X-RateLimit-Remaining"] = str(limiter.get_remaining(client_ip))

            return response

        except Exception as exc:
            logger.error(f"Middleware caught {type(exc).__name__}: {str(exc)}")
            handler = app.exception_handlers.get(RateLimit)
            return await handler(request, exc)
