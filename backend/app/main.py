from fastapi import FastAPI

app = FastAPI(title="ITB Chatbot API Gateway")

@app.get("/")
def read_root():
    return {"service": "Backend API", "status": "running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}