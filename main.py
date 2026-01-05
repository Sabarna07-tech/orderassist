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
async def receive(req:Request):
    data=await req.json()
    # Basic check to ensure it's a message
    try:
        if "messages" in data["entry"][0]["changes"][0]["value"]:
            msg=data["entry"][0]["changes"][0]["value"]["messages"][0]
            phone=msg["from"]; text=msg["text"]["body"]
            
            ai = model.generate_content(f"You are ecommerce support AI.\nCustomer: {text}")
            reply = ai.text
            send(reply, phone)
    except Exception as e:
        print(f"Error processing webhook: {e}")
        
    return {"ok":True}
