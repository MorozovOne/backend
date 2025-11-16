from pydantic import BaseModel, EmailStr, constr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str
    exp: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    username: constr(min_length=3, max_length=50)
    password: constr(min_length=6, max_length=256)
    password_confirm: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: constr(min_length=6, max_length=256)
    new_password_confirm: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: constr(min_length=6, max_length=256)
    new_password_confirm: str


class GoogleCodePayload(BaseModel):
    code: str
