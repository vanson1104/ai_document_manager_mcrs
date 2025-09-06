import bcrypt
from fastapi import Depends
from fastapi.security import HTTPBasicCredentials, HTTPBasic
import decouple

from fastapi import HTTPException
from starlette import status

security = HTTPBasic()
hash_user = decouple.config("BASIC_USERNAME")
hash_password = decouple.config("BASIC_PASSWORD")


def verify_password(_plain_password, _hashed_password):
    password_byte_enc = _plain_password.encode('utf-8')
    hashed_password = _hashed_password.encode('utf-8')
    return bcrypt.checkpw(password = password_byte_enc , hashed_password = hashed_password)


def _hash_password(password):
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password=pwd_bytes, salt=salt)
    return hashed_password


def check_user_pass(username, password, hashed_username, hashed_password):
    try:
        correct_username = verify_password(username, hashed_username)
        correct_password = verify_password(password, hashed_password)
        if correct_username and correct_password:
            return True
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"Authenticate": "Basic username:password"},
        )
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"Authenticate": "Basic username:password"},
        )


def check_auth(credentials: HTTPBasicCredentials = Depends(security)):
    return check_user_pass(credentials.username, credentials.password, hash_user, hash_password)

if __name__ == "__main__":
   print( verify_password("evoaichatbot@123456", hash_password("evoaichatbot@123456")))