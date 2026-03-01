import os
import logging
import json
from fastapi import FastAPI, Request
from pydantic import BaseModel
from dotenv import load_dotenv
import httpx

load_dotenv()


app = FastAPI()
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Structured logging setup
log_path = os.getenv("LOG_PATH", "/app/logs/orchestrator_agent.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s',
    handlers=[logging.FileHandler(log_path), logging.StreamHandler()]
)
logger = logging.getLogger("orchestrator_agent")

NLP_AGENT_URL = os.getenv("NLP_AGENT_URL")
AUTHOR_AGENT_URL = os.getenv("AUTHOR_AGENT_URL")
EDITOR_AGENT_URL = os.getenv("EDITOR_AGENT_URL")
MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "5"))

class UserMessage(BaseModel):
    message: str

# Health endpoint
@app.get("/health")
async def health():
    return {"status": "ok"}

# Orchestrator responsibilities:
# - Receives user message
# - Controls NLP, Author, Editor agents
# - Manages iterative loop
# - Tracks iteration count
# - Stops after score >= 70 or max iterations

async def call_agent(url, payload):
    for attempt in range(3):
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json=payload, timeout=60)
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            logger.error(json.dumps({"error": str(e), "url": url, "attempt": attempt+1}))
    return None

@app.post("/process")
async def process(msg: UserMessage):
    logger.info(json.dumps({"input": msg.message}))
    # Step 1: NLP Agent
    intent = await call_agent(NLP_AGENT_URL, {"message": msg.message})
    if not intent:
        return {"error": "NLP agent unavailable"}
    iteration = 0
    feedback = ""
    screenplay = ""
    score = 0
    while iteration < MAX_ITERATIONS:
        iteration += 1
        # Step 2: Author Agent
        author_payload = {"intent": intent, "feedback": feedback}
        author_resp = await call_agent(AUTHOR_AGENT_URL, author_payload)
        if not author_resp or not author_resp.get("screenplay"):
            return {"error": "Author agent unavailable"}
        screenplay = author_resp["screenplay"]
        # Step 3: Editor Agent
        editor_payload = {"screenplay": screenplay, "intent": intent}
        editor_resp = await call_agent(EDITOR_AGENT_URL, editor_payload)
        if not editor_resp or "score" not in editor_resp:
            return {"error": "Editor agent unavailable"}
        score = editor_resp["score"]
        logger.info(json.dumps({"iteration": iteration, "score": score, "editor_feedback": editor_resp}))
        if score >= 70:
            return {
                "screenplay": screenplay,
                "score": score,
                "iteration": iteration,
                "editor_feedback": editor_resp
            }
        feedback = "\n".join(editor_resp.get("actionable_feedback", []))
    return {
        "screenplay": screenplay,
        "score": score,
        "iteration": iteration,
        "editor_feedback": editor_resp
    }
