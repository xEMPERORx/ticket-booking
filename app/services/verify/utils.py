from itsdangerous import URLSafeTimedSerializer
from app.settings import Config
from fastapi import HTTPException


EMAIL_TOKEN_MAX_AGE_SECONDS = 600

serializer = URLSafeTimedSerializer(
    secret_key=Config.SECRET_KEY, salt="email-configuration"
)


def create_url_safe_token(data: dict):

    token = serializer.dumps(data)

    return token

def decode_url_safe_token(token: str, max_age: int = EMAIL_TOKEN_MAX_AGE_SECONDS):
    try:
        token_data = serializer.loads(token, max_age=max_age)

        return token_data

    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
