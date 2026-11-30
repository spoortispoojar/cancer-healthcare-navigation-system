
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import router


app = FastAPI(
    title="Cancer Healthcare Navigation System",
    description=(
        "Backend API for healthcare navigation "
        "and support services for breast and lung "
        "cancer patients. This is not a cancer "
        "diagnosis system."
    ),
    version="1.0.0",
)

# Allow requests from the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5175",
        "http://127.0.0.1:5175",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register assessment routes
app.include_router(router)


@app.get("/")
def home():
    return {
        "message": "Cancer Healthcare Navigation API is running",
        "status": "success",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
