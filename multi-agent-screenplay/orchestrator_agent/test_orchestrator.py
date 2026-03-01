import pytest
import httpx

@pytest.mark.asyncio
async def test_screenplay_generation():
    url = "http://localhost:8000/process"
    payload = {
        "message": "Aarav, dev are brothers. Dhruvi is dev's friend. Tanya is Aarav's friend. Write a screenplay for these 4 characters which should have wit, humor, bromance, romance, love, action, thrill, comedy and rustic vibes. let the screenplay be for 3 minutes."
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "screenplay" in data
        assert isinstance(data["screenplay"], str)
        assert len(data["screenplay"]) > 100
        print(data["screenplay"])
