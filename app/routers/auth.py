from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.errors import Unauthorized
from app.models import User
from app.schemas.auth import TokenRequest, TokenResponse
from app.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False, scheme_name="bearerAuth")


@router.post("/token", operation_id="issueToken")
async def issue_token(data: TokenRequest) -> TokenResponse:
    token = await auth.login(data.username, data.password.get_secret_value())
    return TokenResponse(access_token=token)


async def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise Unauthorized()
    return await auth.authenticate(credentials.credentials)


CurrentUser = Annotated[User, Depends(current_user)]
