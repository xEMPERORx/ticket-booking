import logging
from typing import Any, Callable, Dict, Optional
from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("todo")


class TodoAppException(Exception):
    """Base class for all custom application errors."""
    def __init__(self, message: str, error_code: str = "internal_error"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class TaskNotFound(TodoAppException):
    """Raised when a specific task ID does not exist."""
    def __init__(self, task_id: Any = "unknown"):
        super().__init__(
            message=f"Task with ID {task_id} not found",
            error_code="task_not_found"
        )

class RateLimit(Exception):
    def __init__(self,message:str,headers:dict,error_code:str = "Rate limit Error"):
        self.message = message
        self.error_code = error_code
        self.headers = headers
        super().__init__(self.message)

class UserException(Exception):
    def __init__(self, message: str, error_code: str = "internal_error"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class UsernameExist(UserException):
    def __init__(self, user_name: Any = "unknown"):
        super().__init__(
            message=f"User with this username: {user_name} already exists",
            error_code="User Exists"
        )

class UserMailExist(UserException):
    def __init__(self, user_email: Any = "unknown"):
        super().__init__(
            message=f"User with this email:{user_email} already exists",
            error_code="User Exists"
        )

class UserUnauthenticated(UserException):
    def __init__(self, user_email: Any = "unknown"):
        super().__init__(
            message=f"Invalid username or password",
            error_code="User Unauthenticated"
        )

class UserNotVerified(UserException):
    def __init__(self, user_email: Any = "unknown"):
        super().__init__(
            message=f"User Not Verified",
            error_code="User not Verified"
        )

class InvalidToken(UserException):
    def __init__(self):
        super().__init__(
            message="Invalid or expired authentication token",
            error_code="invalid_token"
        )

class UserNotAuthenticated(UserException):
    def __init__(self):
        super().__init__(
            message="Authentication required. Please login to access this resource",
            error_code="not_authenticated"
        )

class UserNotFound(UserException):
    def __init__(self, username: Any = "unknown"):
        super().__init__(
            message=f"User {username} not found",
            error_code="user_not_found"
        )

class TaskNotAuthorized(TodoAppException):
    """Raised when a user tries to access a task they don't own."""
    def __init__(self, task_id: Any = "unknown"):
        super().__init__(
            message=f"You are not authorized to access task {task_id}",
            error_code="task_not_authorized"
        )


def create_exception_handler(
    status_code: int,
    initial_detail: Optional[Dict[str, Any]] = None
) -> Callable[[Request, Exception], JSONResponse]:
    """
    A factory that creates handlers for custom exceptions.
    """
    async def handler(req: Request, exc: Exception) -> JSONResponse:

        error_type = exc.error_code
        message = exc.message
        log_level = logging.WARNING
        logger.log(log_level, f"Error at {req.method} {req.url.path} | {error_type}: {str(exc)}")

        if isinstance(exc,RateLimit):
            headers = exc.headers
            return JSONResponse(
                status_code=status_code,
                content={
                    "status": "error",
                    "message": message,
                    "error_code": error_type,
                    "headers":headers
                }
            )


        return JSONResponse(
            status_code=status_code,
            content={
                "status": "error",
                "message": message,
                "error_code": error_type,
                "technical_details": str(exc) if status_code == 500 else None,
            }
        )



    return handler

def create_global_handler(status_code: int, initial_detail: dict) -> Callable:
    """Factory to create the global handler exception"""
    async def custom_handler(req: Request, exc: Exception):

        error_type = type(exc).__name__
        error_msg = str(exc) if str(exc) else f"Internal {error_type} occurred"

        return JSONResponse(
            status_code=status_code,
            content={
                "status": "error",
                "message": initial_detail.get("message", "Internal Server Error"),
                "error_code": error_type,
                "technical_details": error_msg
            }
        )
    return custom_handler
