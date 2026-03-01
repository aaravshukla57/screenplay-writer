import os
import httpx
import pytest

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://frontend:3000/api/message")
TEST_INPUT = "Aarav, dev are brothers. Dhruvi is dev's friend. Tanya is Aarav's friend. Write a screenplay for these 4 characters which should have wit, humor, bromance, romance, love, action, thrill, comedy and rustic vibes. let the screenplay be for 3 minutes. "

@pytest.mark.asyncio
async def test_frontend_response():
    async with httpx.AsyncClient() as client:
        response = await client.post(FRONTEND_URL, json={"message": TEST_INPUT}, timeout=60)
        assert response.status_code == 200, f"Frontend did not respond: {response.status_code}"
        data = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
        assert isinstance(data, str) or (isinstance(data, dict) and "screenplay" in data), "No screenplay text in response"
        if isinstance(data, dict):
            screenplay = data.get("screenplay", "")
        else:
            screenplay = data
        assert len(screenplay.strip()) > 0, "Screenplay response is empty"

@pytest.mark.asyncio
async def test_editor_reviews_author():
    # This test assumes orchestrator returns editor feedback in the response
    async with httpx.AsyncClient() as client:
        response = await client.post(FRONTEND_URL, json={"message": TEST_INPUT}, timeout=60)
        assert response.status_code == 200, f"Frontend did not respond: {response.status_code}"
        data = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
        # Check for editor feedback in the response
        if isinstance(data, dict):
            feedback = data.get("editor_feedback", "")
            assert feedback, "Editor agent did not review author agent's output"
        else:
            assert "feedback" in data or "review" in data, "Editor agent feedback missing in response"
