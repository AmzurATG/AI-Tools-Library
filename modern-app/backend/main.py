from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from jose import jwt
from datetime import datetime, timedelta
import os

app = FastAPI(title="Modern App API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Secret key for JWT (in production, use environment variable)
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"

class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    message: Optional[str] = None

# API routes should come before static file mounting

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "FastAPI Backend"}

@app.post("/api/login", response_model=LoginResponse)
def login(credentials: LoginRequest):
    # Demo authentication - accept any credentials
    # In production, verify against database
    if credentials.email and credentials.password:
        # Create JWT token
        payload = {
            "email": credentials.email,
            "exp": datetime.utcnow() + timedelta(hours=24)
        }
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
        
        return LoginResponse(
            success=True,
            token=token,
            message="Login successful"
        )
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/api/verify")
def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"valid": True, "email": payload.get("email")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Serve static files (React app) in production
# This must be LAST, after all API routes
static_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_path):
    # Mount static assets directory
    app.mount("/assets", StaticFiles(directory=os.path.join(static_path, "assets")), name="assets")
    
    # Serve individual static files
    @app.get("/{file_path:path}")
    async def serve_spa(file_path: str):
        # Skip API routes
        if file_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        
        from fastapi.responses import FileResponse
        # Try to serve the requested file
        full_file_path = os.path.join(static_path, file_path)
        if os.path.exists(full_file_path) and os.path.isfile(full_file_path):
            return FileResponse(full_file_path)
        
        # For SPA routing, serve index.html for all non-API routes
        index_path = os.path.join(static_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        
        raise HTTPException(status_code=404, detail="File not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

