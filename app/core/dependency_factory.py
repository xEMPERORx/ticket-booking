from typing import Annotated
from app.repositories.email.email import EmailTemplateRepository
from app.repositories.showing.event_booking import EventBookingRepository
from app.repositories.showing.event_show_seat import EventShowSeatRepository
from app.services.email.email import EmailTemplateService
from app.services.showing.event_booking import EventBookingService
from app.services.showing.event_seat import EventSeatService
from fastapi import BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis
from app.database.db import get_db
from app.database.redis_db import redis_connect
from app.repositories.auth.token import RefreshTokenRepository
from app.repositories.auth.user import UserRepository
from app.repositories.manage.event import EventRepository
from app.repositories.manage.movie import MovieRepository
from app.repositories.manage.seat_master import SeatMasterRepository
from app.repositories.manage.screen import ScreenRepository
from app.repositories.manage.sync import SyncRepository
from app.repositories.manage.theater import TheaterRepository
from app.repositories.rbac.permission import PermissionRepository
from app.repositories.rbac.role import RoleRepository
from app.repositories.showing.booking import BookingRepository
from app.repositories.showing.show import ShowRepository
from app.repositories.showing.show_seat import ShowSeatRepository
from app.repositories.search.search import SearchRepository
from app.services.auth.login import LoginUser
from app.services.auth.logout import LogoutUser
from app.services.auth.refresh import Refresh
from app.services.auth.register import RegisterUser
from app.services.auth.reset_password import ResetPassword
from app.services.auth.google_oauth import GoogleOAuthService
from app.services.manage.event import EventService
from app.services.manage.movie import MovieService
from app.services.manage.seat_master import SeatService
from app.services.manage.screen import ScreenService
from app.services.manage.sync import SyncService
from app.services.manage.theater import TheaterService
from app.services.permission.service import PermissionService
from app.services.roles.service import RoleService
from app.services.showing.booking import BookingService
from app.services.search.service import SearchService
from app.services.showing.seat_lock import SeatLockService
from app.services.showing.show import ShowService
from app.services.showing.show_seat import ShowSeatService
from app.services.verify.mail_verify import VerifyMail
from app.services.verify.password_reset import PasswordReset
from app.core.esclient import get_es_client
from elasticsearch import AsyncElasticsearch


def get_movie_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MovieRepository:
    return MovieRepository(db)

def get_event_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EventRepository:
    return EventRepository(db)


def get_user_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserRepository:
    return UserRepository(db)

def get_refresh_token_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RefreshTokenRepository:
    return RefreshTokenRepository(db)


def get_theater_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TheaterRepository:
    return TheaterRepository(db)


def get_screen_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ScreenRepository:
    return ScreenRepository(db)


def get_seat_master_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SeatMasterRepository:
    return SeatMasterRepository(db)


def get_show_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ShowRepository:
    return ShowRepository(db)


def get_show_seat_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ShowSeatRepository:
    return ShowSeatRepository(db)

def get_event_show_seat_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EventShowSeatRepository:
    return EventShowSeatRepository(db)



def get_booking_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BookingRepository:
    return BookingRepository(db)



def get_role_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RoleRepository:
    return RoleRepository(db)


def get_permission_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PermissionRepository:
    return PermissionRepository(db)


def get_sync_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SyncRepository:
    return SyncRepository(db)


def get_search_repository(
    es_client: Annotated[AsyncElasticsearch, Depends(get_es_client)],
) -> SearchRepository:
    return SearchRepository(es_client)

def get_event_booking_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EventBookingRepository:
    return EventBookingRepository(db)

def get_movie_service(
    repo: Annotated[MovieRepository, Depends(get_movie_repository)],
) -> MovieService:
    return MovieService(repo)

def get_event_service(
    repo: Annotated[EventRepository, Depends(get_event_repository)],
) -> EventService:
    return EventService(repo)

def get_theater_service(
    repo: Annotated[TheaterRepository, Depends(get_theater_repository)],
) -> TheaterService:
    return TheaterService(repo)


def get_screen_service(
    repo: Annotated[ScreenRepository, Depends(get_screen_repository)],
) -> ScreenService:
    return ScreenService(repo)


def get_seat_service(
    repo: Annotated[SeatMasterRepository, Depends(get_seat_master_repository)],
) -> SeatService:
    return SeatService(repo)


def get_sync_service(
    repo: Annotated[SyncRepository, Depends(get_sync_repository)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
) -> SyncService:
    return SyncService(repo, redis_client)


def get_search_service(
    repo: Annotated[SearchRepository, Depends(get_search_repository)],
) -> SearchService:
    return SearchService(repo)


def get_show_service(
    repo: Annotated[ShowRepository, Depends(get_show_repository)],
    sync_service: Annotated[SyncService, Depends(get_sync_service)],
) -> ShowService:
    return ShowService(repo, sync_service)


def get_show_seat_service(
    repo: Annotated[ShowSeatRepository, Depends(get_show_seat_repository)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
) -> ShowSeatService:
    return ShowSeatService(repo, redis_client)

def get_event_seat_service(
    repo: Annotated[EventShowSeatRepository, Depends(get_event_show_seat_repository)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
) -> EventSeatService:
    return EventSeatService(repo, redis_client)


def get_booking_service(
    repo: Annotated[BookingRepository, Depends(get_booking_repository)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
) -> BookingService:
    return BookingService(repo, redis_client)


def get_event_booking_service(
    repo: Annotated[EventBookingRepository, Depends(get_event_booking_repository)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
) -> EventBookingService:
    return EventBookingService(repo, redis_client)

def get_seat_lock_service(
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
) -> SeatLockService:
    return SeatLockService(redis_client)


def get_role_service(
    repo: Annotated[RoleRepository, Depends(get_role_repository)],
) -> RoleService:
    return RoleService(repo)


def get_permission_service(
    repo: Annotated[PermissionRepository, Depends(get_permission_repository)],
) -> PermissionService:
    return PermissionService(repo)


def get_register_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    bg_task: BackgroundTasks,
) -> RegisterUser:
    return RegisterUser(user_repo, bg_task)


def get_login_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    token_repo: Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)],
) -> LoginUser:
    return LoginUser(user_repo, token_repo)


def get_logout_service(
    token_repo: Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)],
) -> LogoutUser:
    return LogoutUser(token_repo)


def get_refresh_service(
    token_repo: Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)],
) -> Refresh:
    return Refresh(token_repo)


def get_reset_password_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    bg_task: BackgroundTasks,
) -> ResetPassword:
    return ResetPassword(user_repo, bg_task)


def get_verify_mail_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> VerifyMail:
    return VerifyMail(user_repo)


def get_password_reset_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> PasswordReset:
    return PasswordReset(user_repo)


def get_google_oauth_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    token_repo: Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)],
) -> GoogleOAuthService:
    return GoogleOAuthService(user_repo, token_repo)


async def get_email_repo(db: AsyncSession = Depends(get_db)):
    return EmailTemplateRepository(db)

async def get_email_service(repo: Annotated[EmailTemplateRepository , Depends(get_email_repo)]):
    return EmailTemplateService(repo)
