from fastapi import FastAPI, Request, Query
import requests, os, gspread
import google.generativeai as genai
from oauth2client.service_account import ServiceAccountCredentials

app = FastAPI()

VERIFY_TOKEN = "orderassist"
TOKEN = os.getenv("WA_TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
genai.configure(api_key=os.getenv("GEMINI_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

scope = ["https://spreadsheets.google.com/feeds","https://www.googleapis.com/auth/drive"]
# Assuming creds.json exists as per instructions, though it is not yet created.
# The user will need to provide this file.
try:
    creds = ServiceAccountCredentials.from_json_keyfile_name("creds.json", scope)
    sheet = gspread.authorize(creds).open("OrderAssist_DB").sheet1
except Exception:
    print("Warning: creds.json not found or invalid. GSheet integration will fail.")

@app.get("/webhook")
async def verify(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token")
):
    if hub_verify_token == VERIFY_TOKEN:
        return int(hub_challenge)
    return "Verification failed"

def send(msg,to):
    url = f"https://graph.facebook.com/v22.0/{PHONE_ID}/messages"
    h={"Authorization":f"Bearer {TOKEN}","Content-Type":"application/json"}
    requests.post(url,headers=h,json={"messaging_product":"whatsapp","to":to,"type":"text","text":{"body":msg}})

@app.post("/webhook")
async def receive(req: Request):
    data = await req.json()

    if "entry" not in data:
        return {"ok": True}

    for entry in data["entry"]:
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                if msg.get("type") != "text":
                    continue

                phone = msg["from"]
                text = msg["text"]["body"]

                reply = model.generate_content(
                    f"You are a polite ecommerce WhatsApp assistant.\n"
                    f"If user greets, ask for order id.\n"
                    f"If they ask status/refund/cancel, respond politely.\n"
                    f"User: {text}"
                ).text

                send(reply, phone)

    return {"ok": True}
