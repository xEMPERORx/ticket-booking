import logging
from fastapi import Request, FastAPI

logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("todo")

def register_logger_middelware(app: FastAPI):

    @app.middleware('http')
    async def dispatch(request: Request, call_next):
        client_ip = request.client.host
        method = request.method
        url = request.url.path

        logger.info(f"Request: {method} {url} from {client_ip}")

        try:
            # 1. Attempt to process the request
            response = await call_next(request)
            # Log successful response
            logger.info(f"Response: {method} {url} returned {response.status_code}")
            return response

        except Exception as exc:
            logger.error(f"Middleware caught {type(exc).__name__}: {str(exc)}")
            # Look for the handler registered for 'Exception' (the catch-all)
            handler = app.exception_handlers.get(Exception)
            # If no Exception handler exists, fall back to GlobalError handler
            return await handler(request, exc)
