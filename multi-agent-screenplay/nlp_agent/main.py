import os
import logging
import json
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from autogen import ConversableAgent
import httpx

load_dotenv()


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Structured logging setup
log_path = os.getenv("LOG_PATH", "/app/logs/nlp_agent.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s',
    handlers=[logging.FileHandler(log_path), logging.StreamHandler()]
)
logger = logging.getLogger("nlp_agent")

class UserMessage(BaseModel):
    message: str

class Intent(BaseModel):
    characters: list
    relationships: list
    genre_elements: list
    duration: str
    tone: str
    emotional_arcs: list
    structural_constraints: list

# Health endpoint
@app.get("/health")
async def health():
    return {"status": "ok"}

# NLP Agent responsibilities:
# - Extracts screenplay intent from user message
# - Returns structured JSON only
# - Uses deterministic LLM config

async def extract_intent(message: str) -> dict:
        prompt = f"""
    You are an expert screenplay NLP intent extractor. Extract the following from the user message:
        - Characters
        - Relationships
        - Genre elements
        - Duration requirement
        - Tone (romance, humor, bromance, tension, etc.)
        - Emotional arcs
        - Structural constraints
    Return ONLY valid JSON in this format:
    {{
      "characters": [],
      "relationships": [],
      "genre_elements": [],
      "duration": "",
      "tone": "",
      "emotional_arcs": [],
      "structural_constraints": []
    }}
    User message: {message}
    """
        payload = {
            "model": os.getenv("MODEL_NAME"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": float(os.getenv("TEMPERATURE", "0.2")),
            "max_tokens": int(os.getenv("MAX_TOKENS", "1000")),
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
                    resp = await client.post(url, json=payload, headers=headers, timeout=30)
                    resp.raise_for_status()
                    content = resp.json()["choices"][0]["message"]["content"]
                    # Extract JSON block from content
                    import re
                    match = re.search(r'\{[\s\S]*\}', content)
                    if match:
                        json_block = match.group(0)
                        try:
                            intent = json.loads(json_block)
                            logger.info(json.dumps({"input": message, "output": intent}))
                            return intent
                        except Exception as e:
                            # Fallback: try to fix common mistakes and parse with ast.literal_eval
                            import ast
                            try:
                                intent = ast.literal_eval(json_block)
                                logger.info(json.dumps({"input": message, "output": intent, "fallback": True}))
                                return intent
                            except Exception as e2:
                                # Fallback: extract only valid fields
                                import re
                                fields = ["characters", "relationships", "genre_elements", "duration", "tone", "emotional_arcs", "structural_constraints"]
                                result = {}
                                for field in fields:
                                    field_match = re.search(rf'"{field}"\s*:\s*(\[[^\]]*\]|"[^"]*"|\d+)', json_block)
                                    if field_match:
                                        value = field_match.group(1)
                                        try:
                                            result[field] = ast.literal_eval(value)
                                        except:
                                            result[field] = value.strip('"')
                                # Sanitize relationships and emotional_arcs fields
                                def sanitize_list_field(field):
                                    # Replace ["Aarav" and "Dev"] with ["Aarav", "Dev"]
                                    return re.sub(r'"([^"]+)"\s+and\s+"([^"]+)",', r'"\1", "\2",', field)
                                if 'relationships' in result and isinstance(result['relationships'], str):
                                    result['relationships'] = ast.literal_eval(sanitize_list_field(result['relationships']))
                                if 'emotional_arcs' in result and isinstance(result['emotional_arcs'], str):
                                    result['emotional_arcs'] = ast.literal_eval(sanitize_list_field(result['emotional_arcs']))
                                logger.info(json.dumps({"input": message, "output": result, "fallback": "fields-only"}))
                                return result
                    else:
                        logger.error(json.dumps({"error": "No JSON found in response", "content": content}))
                        return {}
            except Exception as e:
                logger.error(json.dumps({"error": str(e), "attempt": attempt+1}))
        return {}

@app.post("/process")
async def process(msg: UserMessage):
    intent = await extract_intent(msg.message)
    return intent
