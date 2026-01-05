from fastapi import FastAPI, Request, Query
import requests, os
import google.generativeai as genai

app = FastAPI()

# 1. SETUP KEYS
VERIFY_TOKEN = "orderassist"
TOKEN = os.getenv("WA_TOKEN")
PHONE_ID = os.getenv("PHONE_ID")
GEMINI_KEY = os.getenv("GEMINI_KEY")

# 2. SETUP GEMINI
genai.configure(api_key=GEMINI_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# 3. VERIFICATION (GET)
@app.get("/webhook")
async def verify(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token")
):
    if hub_verify_token == VERIFY_TOKEN:
        return int(hub_challenge)
    return "Verification failed"

# 4. SEND FUNCTION (With Debug Logs)
def send(msg, to):
    url = f"https://graph.facebook.com/v22.0/{PHONE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": msg}
    }
    
    print(f"--- ATTEMPTING TO SEND TO {to} ---")
    resp = requests.post(url, json=data, headers=headers)
    print(f"--- META RESPONSE: {resp.status_code} ---")
    print(resp.text) # This will tell us if Token is wrong

# 5. RECEIVE FUNCTION (Robust)
@app.post("/webhook")
async def receive(req: Request):
    try:
        data = await req.json()
        print(f"--- INCOMING DATA: {data} ---") # See what WhatsApp sends
        
        # Check if it's a message
        if "entry" in data:
            for entry in data["entry"]:
                for change in entry.get("changes", []):
                    value = change.get("value", {})
                    if "messages" in value:
                        msg = value["messages"][0]
                        phone = msg["from"]
                        text = msg["text"]["body"]
                        
                        # Generate AI Reply
                        ai_reply = model.generate_content(
                            f"You are a helpful assistant. User said: {text}"
                        ).text
                        
                        send(ai_reply, phone)
                        
    except Exception as e:
        print(f"--- ERROR: {e} ---")
        
    return {"ok": True}
