from fastapi import FastAPI

app = FastAPI()


@app.post("/conference")
async def create_conference() -> dict:
    return {"link": "https://conference.example.test/room/seeded-mock"}
