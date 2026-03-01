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
log_path = os.getenv("LOG_PATH", "/app/logs/editor_agent.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s',
    handlers=[logging.FileHandler(log_path), logging.StreamHandler()]
)
logger = logging.getLogger("editor_agent")

class ScreenplayEvalRequest(BaseModel):
    screenplay: str
    intent: dict

# Health endpoint
@app.get("/health")
async def health():
    return {"status": "ok"}

# Editor Agent responsibilities:
# - Scores screenplay draft
# - Provides structured critique if score < 70
# - Approves screenplay if score >= 70

async def evaluate_screenplay(screenplay: str, intent: dict) -> dict:
    prompt = f"""
You are a professional screenplay editor. Evaluate the following screenplay draft based on:
- Character consistency
- Emotional depth
- Dialogue realism
- Romance authenticity
- Structural flow
- Duration compliance
Return ONLY valid JSON in this format:
{{
  "score": int,
  "strengths": [],
  "weaknesses": [],
  "actionable_feedback": []
}}
Screenplay:
{screenplay}
Intent:
{json.dumps(intent, indent=2)}
"""
    payload = {
        "model": os.getenv("MODEL_NAME"),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": float(os.getenv("TEMPERATURE", "0.3")),
        "max_tokens": int(os.getenv("MAX_TOKENS", "1500")),
        "stream": False
    }
    headers = {
        "Authorization": f"Bearer {os.getenv('LM_STUDIO_API_KEY')}",
        "Content-Type": "application/json"
    }
    url = os.getenv("LM_STUDIO_BASE_URL") + "/chat/completions"
    import re
    for attempt in range(3):
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json=payload, headers=headers, timeout=60)
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                # Try to extract JSON block from content
                match = re.search(r'\{[\s\S]*\}', content)
                if match:
                    json_block = match.group(0)
                    try:
                        result = json.loads(json_block)
                        logger.info(json.dumps({"input": screenplay, "output": result}))
                        return result
                    except Exception as e:
                        logger.error(json.dumps({"error": "Malformed JSON from LLM", "content": json_block, "attempt": attempt+1}))
                else:
                    logger.error(json.dumps({"error": "No JSON found in LLM response", "content": content, "attempt": attempt+1}))
        except Exception as e:
            logger.error(json.dumps({"error": str(e), "attempt": attempt+1}))
    # Fallback default
    return {"score": 0, "strengths": [], "weaknesses": [], "actionable_feedback": ["LLM error"]}

@app.post("/process")
async def process(req: ScreenplayEvalRequest):
    result = await evaluate_screenplay(req.screenplay, req.intent)
    return result
