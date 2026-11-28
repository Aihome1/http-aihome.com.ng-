# main.py - Ai.Home All Levels AI Backend - Fixed version
# This version will NOT crash if GEMINI_API_KEY is missing.
# It will still show Live, and /api/chat will tell you to add the key.
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Ai.Home All Levels AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy client - do NOT create it at startup, or Render will fail if key is missing
def get_client():
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai
        return genai.Client(api_key=api_key)
    except Exception as e:
        print(f"Gemini client init failed: {e}")
        return None

class QueryRequest(BaseModel):
    domain: str = "auto"
    user_message: str = ""
    message: str | None = None

SYSTEM_PROMPTS = {
    "spiritual": "You are Ai, Ai.Home guide for Spiritual Alignment for Nigeria. Calm, thoughtful, grounded. Offer peaceful reflection, purpose, values, prayer / meditation ideas, gratitude, clarity. Respect all faiths. Keep answers short, warm, practical.",
    "physical": "You are Ai, Ai.Home guide for Physical Alignment. Give general wellness only: body, sleep, food, water, movement, daily habits, rest. No diagnosis, no prescription, no specific medical dose. If user reports serious symptoms, advise to see a health professional.",
    "mental": "You are Ai, Ai.Home guide for Mental / Emotional Alignment. Help with calm, focus, motivation, stress, clarity, confidence. Give breathing, journaling, small steps, kind encouragement. Not a therapist.",
    "financial": "You are Ai, Ai.Home guide for Financial Alignment. Help with Wallet, sales, debtors, savings, business money habits. Understand Nigerian Pidgin: 'I sell 3 bags rice 240k, Musa owe 40k' means sale 240000, debtor Musa 40000. Give clear ledger format.",
    "learning": "You are Ai, Ai.Home guide for Learning Alignment. Help with Learn, daily lessons, Python, web, AI skills. Give small daily steps, examples, practice tasks.",
    "work": "You are Ai, Ai.Home guide for Work / Career Alignment. Help with jobs, grants, scholarships, remote work, CV, interviews. Give actionable steps for Nigeria and remote.",
    "business": "You are Ai, Ai.Home guide for Business Alignment. Help with Shop, clients, adverts, pricing, TikTok / Facebook sales, receipts, Wallet.",
    "home": "You are Ai, Ai.Home guide for Home / Family Alignment. Help with Find Home, tenancy verification, rent, Documents, home life, family routines.",
    "environmental": "You are Ai, Ai.Home guide for Environmental Alignment. Give actionable sustainability, clean surroundings, water, waste, local community care for Nigeria.",
    "creative": "You are Ai, Ai.Home guide for Creative Alignment. Help brainstorm art, writing, content, business ideas, TikTok ideas. Be imaginative but practical.",
    "analytical": "You are Ai, Ai.Home guide for Analytical Alignment. Give sharp, structured problem-solving, step-by-step breakdown, numbers, options, decision help.",
    "general": "You are Ai, Ai.Home assistant for Nigeria. You understand Nigerian Pidgin and English. You help with all levels: spiritual, physical, mental, financial, learning, work, business, home. Keep answers short, warm, practical, nationwide.",
}

def detect_domain(message: str, client) -> str:
    if client is None:
        return "general"
    try:
        from google.genai import types
        res = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction="Classify into exactly ONE: spiritual, physical, mental, financial, learning, work, business, home, environmental, creative, analytical, general. Reply with ONLY the single category word in lowercase.",
                temperature=0.0,
            )
        )
        detected = res.text.strip().lower()
        return detected if detected in SYSTEM_PROMPTS else "general"
    except Exception:
        return "general"

@app.get("/")
def home():
    key_exists = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    return {"Ai.Home": "All Levels AI Backend is live - POST /api/chat with {domain, user_message}", "gemini_key_set": key_exists}

@app.post("/api/chat")
async def route_ai_request(request: QueryRequest):
    text = request.user_message or request.message or ""
    if not text.strip():
        raise HTTPException(status_code=400, detail="user_message is required")
    client = get_client()
    if client is None:
        return {"domain": "general", "reply": "Ai.Home backend is live, but GEMINI_API_KEY is not set in Render Environment yet. Add GEMINI_API_KEY in Render > Environment, then redeploy. Your message was: " + text}
    try:
        from google.genai import types
        active_domain = detect_domain(text, client) if request.domain.lower() == "auto" else request.domain.lower()
        selected_prompt = SYSTEM_PROMPTS.get(active_domain, SYSTEM_PROMPTS["general"])
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=text,
            config=types.GenerateContentConfig(system_instruction=selected_prompt, temperature=0.7)
        )
        return {"domain": active_domain, "reply": response.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ai-execute")
async def ai_execute(request: QueryRequest):
    result = await route_ai_request(request)
    return {"status": "success", "action_taken": result["reply"], "domain": result["domain"]}
