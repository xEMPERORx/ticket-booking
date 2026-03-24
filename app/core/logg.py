import logging
import functools
import time

logger = logging.getLogger("todo")

def log_function(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        func_name = func.__name__

        safe_kwargs = {k: "********" if "pass" in k.lower() else v for k, v in kwargs.items()}

        logger.info(f"RUNNING: {func_name} | Args: {args[1:]} | Kwargs: {safe_kwargs}")

        start_time = time.perf_counter()
        try:
            result = func(*args, **kwargs)
            duration = round(time.perf_counter() - start_time, 3)

            logger.info(f"STATUS: SUCCESS | CODE: 200 | FUNC: {func_name} | TIME: {duration}s")
            return result

        except Exception as e:
            duration = round(time.perf_counter() - start_time, 3)

            logger.error(f"STATUS: ERROR   | CODE: 500 | FUNC: {func_name} | MSG: {str(e)} | TIME: {duration}s")
            raise e

    return wrapper
