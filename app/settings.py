from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DB_URL: str
    SECRET_KEY: str
    REFRESH_KEY:str
    ACCESS_TOKEN_EXPIRE_MINUTES :int
    REFRESH_TOKEN_EXPIRE :int
    ALGORITHM: str
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_PORT: int
    MAIL_SERVER: str
    MAIL_FROM_NAME: str
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = True
    DOMAIN: str
    REDIS_HOST :str
    REDIS_PORT:int
    REDIS_URL :str
    ELASTICSEARCH_URL:str
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"
    GOOGLE_SCOPE: str = "openid email profile"
    GOOGLE_ACCESS_TYPE: str = "offline"
    GOOGLE_PROMPT: str = "consent"
    GOOGLE_AUTH_URI: str = "https://accounts.google.com/o/oauth2/v2/auth"
    GOOGLE_TOKEN_URI: str = "https://oauth2.googleapis.com/token"
    GOOGLE_USERINFO_URI: str = "https://openidconnect.googleapis.com/v1/userinfo"
    beat_dburi :str = "postgresql://postgres:Thokasur%402004@localhost:5432/fastapi_todo"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


Config = Settings()

#Celery
broker_url = Config.REDIS_URL
result_backend = f"db+{Config.DB_URL}"

broker_connection_retry_on_startup = True
