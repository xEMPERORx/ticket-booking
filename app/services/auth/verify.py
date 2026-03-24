from app.error.custom_exception import InvalidToken, UserNotFound

from app.services.auth.auth import  verify_token,verify_refresh_token



class Verify:


    def verify_access(self,token:str):
        user_id = verify_token(token)

        if user_id is None:
            raise InvalidToken()

        return {"message": "Token is valid", "id": user_id}


    def verify_refresh(self,token:str):
        user_id = verify_refresh_token(token)

        if user_id is None:
            raise InvalidToken()

        return {"message": "Token is valid", "id": user_id}
