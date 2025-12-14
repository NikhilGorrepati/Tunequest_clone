from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "TuneQuest Backend is running on Azure!"}