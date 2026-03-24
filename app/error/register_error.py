from fastapi import status, FastAPI
from app.error.custom_exception import (
    TaskNotFound,
    TaskNotAuthorized,
    RateLimit,
    UserNotVerified,
    UsernameExist,
    UserMailExist,
    UserUnauthenticated,
    InvalidToken,
    UserNotAuthenticated,
    UserNotFound,
    create_exception_handler,
    create_global_handler
)

def register_exception(app: FastAPI):
    """Register all custom exception handlers for the application."""

    # Task-related exceptions
    app.add_exception_handler(
        TaskNotFound,
        create_exception_handler(
            status_code=status.HTTP_404_NOT_FOUND,
            initial_detail={
                "message": "Task not found",
                "error_code": "task_not_found"
            }
        )
    )

    app.add_exception_handler(
        TaskNotAuthorized,
        create_exception_handler(
            status_code=status.HTTP_403_FORBIDDEN,
            initial_detail={
                "message": "Not authorized to access this task",
                "error_code": "task_not_authorized"
            }
        )
    )

    # User-related exceptions
    app.add_exception_handler(
        UsernameExist,
        create_exception_handler(
            status_code=status.HTTP_400_BAD_REQUEST,
            initial_detail={
                "message": "Username already exists",
                "error_code": "username_exists"
            }
        )
    )

    app.add_exception_handler(
        UserMailExist,
        create_exception_handler(
            status_code=status.HTTP_400_BAD_REQUEST,
            initial_detail={
                "message": "Email already exists",
                "error_code": "email_exists"
            }
        )
    )

    app.add_exception_handler(
        UserUnauthenticated,
        create_exception_handler(
            status_code=status.HTTP_401_UNAUTHORIZED,
            initial_detail={
                "message": "Invalid authentication credentials",
                "error_code": "user_unauthenticated"
            }
        )
    )

    app.add_exception_handler(
        UserNotVerified,
        create_exception_handler(
            status_code=status.HTTP_403_FORBIDDEN
        )
    )

    app.add_exception_handler(
        InvalidToken,
        create_exception_handler(
            status_code=status.HTTP_401_UNAUTHORIZED,
            initial_detail={
                "message": "Invalid or expired token",
                "error_code": "invalid_token"
            }
        )
    )

    app.add_exception_handler(
        UserNotAuthenticated,
        create_exception_handler(
            status_code=status.HTTP_401_UNAUTHORIZED,
            initial_detail={
                "message": "Authentication required",
                "error_code": "not_authenticated"
            }
        )
    )

    app.add_exception_handler(
        UserNotFound,
        create_exception_handler(
            status_code=status.HTTP_404_NOT_FOUND,
            initial_detail={
                "message": "User not found",
                "error_code": "user_not_found"
            }
        )
    )

    # Rate limiting exception
    app.add_exception_handler(
        RateLimit,
        create_exception_handler(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    )

    # Global exception handler for unexpected errors
    app.add_exception_handler(
        Exception,
        create_global_handler(
            status_code=500,
            initial_detail={
                "message": "Internal Server Error",
            }
        )
    )
