import os
import httpx
import base64
import logging
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from pydantic import BaseModel


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("mpesa_events.log"),
        logging.StreamHandler()                 
    ]
)
logger = logging.getLogger("MPesaAPI")

CONSUMER_KEY = os.getenv("MPESA_CONSUMER_KEY")
CONSUMER_SECRET = os.getenv("MPESA_CONSUMER_SECRET")
SHORTCODE = os.getenv("MPESA_SHORTCODE")
PASSKEY = os.getenv("MPESA_PASSKEY")
CALLBACK_URL = os.getenv("CALLBACK_URL")
ACCOUNT_REFERENCE = os.getenv("ACCOUNT_REFERENCE")

BASE_URL = "https://sandbox.safaricom.co.ke"


app = FastAPI(Title="Woods Bar & Restaurant MPESA Daraja 3.0")

class STKRequest(BaseModel):
    phone: str
    amount: int
    ref: str = ACCOUNT_REFERENCE

async def generate_access_token():
    url = f"{BASE_URL}/oauth/v1/generate?grant_type=client_credentials"

    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(url, auth=(CONSUMER_KEY, CONSUMER_SECRET))
            logger.info("Successfully generated new Access Token")
            return r.json().get('access_token')
    except Exception as e:
        logger.error(f"Failed to generate Access Token: {e}")
        return None


@app.post("/stk-push")
async def initiate_stk(payload: STKRequest):
    token = await generate_access_token()
    if not token:
        return {"error": "Authentication failed"}

    url = f"{BASE_URL}/mpesa/stkpush/v1/processrequest"

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password_str = f"{SHORTCODE}{PASSKEY}{timestamp}"
    password = base64.b64encode(password_str.encode()).decode()

    phone = payload.phone.strip()
    if phone.startswith("0"): phone = "254" + phone[1:]
    elif phone.startswith("253"): phone = phone[1:]

    stk_payload = {
    "Password": password,
    "BusinessShortCode": SHORTCODE,
    "Timestamp": timestamp,
    "Amount": payload.amount,
    "PartyA": phone,
    "PartyB": SHORTCODE,
    "TransactionType": "CustomerPayBillOnline",
    "PhoneNumber": phone,
    "TransactionDesc": "Payment for Last Night Vibes Event",
    "AccountReference": payload.ref,
    "CallBackURL": CALLBACK_URL
    }

    header = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    logger.info(f"Initiating STK Push for {phone} - Amount: {payload.amount}")

    async with httpx.AsyncClient() as client:
        r = await client.post(url, json=stk_payload, headers=header)
        return r.json()


@app.post("/callback")
async def callback(request: Request):
    data = await request.json()
    logger.info(f"CALLBACK RECEIVED: {data}")
    
    return {"ResultCode": 0, "ResultDesc": "Success"}
