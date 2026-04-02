from pydantic import BaseModel, EmailStr, field_validator, ConfigDict
import uuid


class UserRegister(BaseModel):
    """
    Schema for user registration request.
    Contains the required fields for a new user signup.
    """
    username: str
    email: EmailStr  # Validates that the email has a valid format
    password: str

    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        """Ensure username is at least 3 characters long."""
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters long')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """Ensure password is at least 8 characters long."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v


class UserLogin(BaseModel):
    """
    Schema for user login request.
    Contains credentials needed to authenticate a user.
    """
    username: str
    password: str


class UserResponse(BaseModel):
    """
    Schema for user response.
    """
    id: uuid.UUID
    username: str
    email: str

    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)

class UserRegisterResponse(BaseModel):
    message:str
    user:UserResponse

    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)

class UserPasswordReset(BaseModel):
    email:EmailStr

class UserNewPassword(BaseModel):
    new_password:str
    confirm_password:str




class TokenResponse(BaseModel):
    """
    Schema for token response.
    Returned after successful login with the JWT access token.
    """
    access_token: str
    refresh_token:str
    token_type: str = "bearer"


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class GoogleAuthUrlResponse(BaseModel):
    authorization_url: str
    state: str


class GoogleOAuthCallbackResponse(TokenResponse):
    user: UserResponse
    is_new_user: bool
