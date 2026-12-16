from typing import Annotated
from fastapi import APIRouter,HTTPException
from mysql.connector import Error, IntegrityError,errorcode
from pydantic import BaseModel,Field,ConfigDict,EmailStr,StringConstraints
from pwdlib import PasswordHash
from database import Database
import hmac
import secrets
import logging
import os
import smtplib
import ssl
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage


router = APIRouter(prefix="/auth",tags=["Auth"])
password_hasher = PasswordHash.recommended()
logger = logging.getLogger("uvicorn.error")

#now otp validations
OTP_LIFETIME = timedelta(minutes=5)
OTP_RESEND = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5
SEND_OTP_RESPONSE = {
    "message": ""
}
class RegisterInput(BaseModel):
    model_config = ConfigDict(extra= "forbid")
    name : Annotated[str,
                    StringConstraints(
                         strip_whitespace=True,min_length=2,
                         max_length=50
                     ),]
    email : Annotated[EmailStr,Field(max_length=254)]
    password : str = Field(min_length=8,max_length=50)

class RegisteredUser(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_verified : bool

class SendOTPInput(BaseModel):
    email: EmailStr

class VerifyOTPInput(BaseModel):
    email:EmailStr
    otp : str = Field(pattern=r"^[0-9]{6}$")
class UserOutput(BaseModel):
    id:int
    name:str
    email:EmailStr
    is_verified:bool
class LoginInout(BaseModel):
    email:EmailStr
    password:str=Field(min_length=1,max_length=100)

#Database and OTP Helpers
@contextmanager
def transaction(db):
    db.start_transaction()
    try:
        with db.cursor(dictionary=True) as cursor:
            yield cursor
        db.commit()
    except Exception:
        db.rollback()
        raise
def utc_now():
    #The OTP colums store UTC in MySQL Datetime fields
    return datetime.now(timezone.utc).replace(tzinfo=None,microsecond=0)



#we will define otp function

def hash_otp(user_id:int, otp:str) -> str:
    secret = os.getenv("OTP_SECRET","").strip()
    if not secret:
        logger.error("OTP_SECRET is missing")
        raise HTTPException(status_code=503,
                            detail="Email verification is not available")
    return hmac.digest(
        secret.encode("utf-8"),
        f"{user_id}:{otp}".encode("utf-8"),
        "sha26",
    ).hex()

#Define send otp function
def send_otp_email(email:str,otp:str):
    host = os.getenv("SMTP_HOST","").strip()
    port = os.getenv("SMTP_PORT","").strip()
    username = os.getenv("SMTP_EMAIL","").strip()
    password = "".join(os.getenv("SMTP_APP_PASSWORD","").split())
    setting = {
        "SMTP_HOST":host,
        "SMTP_PORT": port,
        "SMTP_EMAIL": username,
        "SMTP_APP_PASSWORD": password
    }

    #below list comprehension will validate the setting
    missing = [name for name,value in setting.items()
               if not value]
    print(missing)
    if missing:
        raise ValueError(f"Missing SMTP Settings:{','.join(missing)}")
    message = EmailMessage()
    message["From"] = username
    message["To"] = email
    message["Subject"] = "Shopease email verfication"

    #set the body of the email
    message.set_content(
        f"Your ShopEase Verification code is {otp}.\n\n"
        "This OTP is secured and make sure to login early"
        "Expires in 5 mints."
    )

    with smtplib.SMTP(host,int(port),timeout=15) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(username,password)
        smtp.send_message(message)

@router.post("/register",response_model = RegisteredUser,
             status_code = 201)
def register(user:RegisterInput,db:Database):
    email = user.email.lower()
    hashed_password = hasher.hash(user.password)
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """Insert Into USERS(name,email,password_hash)
                values (%s,%s,%s)""",(user.name,email,hashed_password)
            )
            result = RegisteredUser(
                id = cursor.lastrowid,
                name = user.name,
                email = email,is_verified=False,
            )
        db.commit()
    except IntegrityError as exec:
        db.rollback()
        if exec.errno == errorcode.ER_DUP_ENTRY:
            raise HTTPException(
                status_code = 409,
                detail = "An account with this mail already exists"
            ) from exec
    except Error:
        db.rollback()
        raise
    return result

#Validateinput --> hashpassword --> insert into MYSQL --> commit 

#--> return the public user fields --> react can receive


