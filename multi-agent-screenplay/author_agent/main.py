import os
import logging
import json
from fastapi import FastAPI, Request
from pydantic import BaseModel
from dotenv import load_dotenv
import httpx

load_dotenv()

app = FastAPI()

# Structured logging setup
log_path = os.getenv("LOG_PATH", "/app/logs/author_agent.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s',
    handlers=[logging.FileHandler(log_path), logging.StreamHandler()]
)
logger = logging.getLogger("author_agent")

class Intent(BaseModel):
    characters: list
    relationships: list
    genre_elements: list
    duration: str
    tone: str
    emotional_arcs: list
    structural_constraints: list
    feedback: str = ""

class ScreenplayRequest(BaseModel):
    intent: Intent
    feedback: str = ""

# Health endpoint
@app.get("/health")
async def health():
    return {"status": "ok"}

# Author Agent responsibilities:
# - Generates screenplay draft in strict format
# - Uses high creativity temperature
# - Accepts feedback for iterative refinement

async def generate_screenplay(intent: dict, feedback: str = "") -> str:
    prompt = f"""
You are a creative screenplay author. Write a 5-minute screenplay (600-900 words) in strict screenplay format:
- Scene headings
- CHARACTER NAME: Dialogue
- Emotional arcs
- Humor or bromance if requested
- Respect relationship mapping
- Duration compliance
- Incorporate feedback if provided
Intent:
{json.dumps(intent, indent=2)}
Feedback:
{feedback}
"""
    payload = {
        "model": os.getenv("MODEL_NAME"),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": float(os.getenv("TEMPERATURE", "0.85")),
        "max_tokens": int(os.getenv("MAX_TOKENS", "2048")),
        "stream": False
    }
    headers = {
        "Authorization": f"Bearer {os.getenv('LM_STUDIO_API_KEY')}",
        "Content-Type": "application/json"
    }
    url = os.getenv("LM_STUDIO_BASE_URL") + "/chat/completions"
    for attempt in range(3):
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json=payload, headers=headers, timeout=60)
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                # Extract screenplay block if present
                import re
                match = re.search(r'(?:Screenplay:|\n)([\s\S]*)', content)
                if match:
                    screenplay_block = match.group(1).strip()
                    logger.info(json.dumps({"input": intent, "feedback": feedback, "output": screenplay_block}))
                    return screenplay_block
                else:
                    logger.info(json.dumps({"input": intent, "feedback": feedback, "output": content}))
                    return content
        except Exception as e:
            logger.error(json.dumps({"error": str(e), "attempt": attempt+1}))
    return ""

@app.post("/process")
async def process(req: Request):
    data = await req.json()
    intent = data.get("intent", {})
    feedback = data.get("feedback", "")
    screenplay = await generate_screenplay(intent, feedback)
    return {"screenplay": screenplay}
