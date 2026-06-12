from fastapi import FastAPI, Query, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from queries import (
    top_influencers, 
    communities_for_hashtag, 
    sentiment_trend, 
    hashtag_pairs, 
    network_stats, 
    graph_users,
    # Import the new user functions
    create_user,
    get_user_by_username
)
from pydantic import BaseModel, EmailStr

app = FastAPI(title="SNM Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models for Login/Register ---
class UserLogin(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    is_approved: bool

# --- Authentication Endpoints (Using 'dashboard_users' table) ---

@app.post("/login")
def login_user(form_data: UserLogin):
    """
    Handles user login by checking the 'dashboard_users' table.
    """
    user = get_user_by_username(form_data.username) # This now queries 'dashboard_users'

    if not user or user['password'] != form_data.password:
        raise HTTPException(
            status_code=401, # Unauthorized
            detail="Invalid username or password"
        )
    
    if not user['is_approved']:
        raise HTTPException(
            status_code=403, # Forbidden
            detail="Account is pending admin approval"
        )

    return {"status": "success", "message": f"Welcome {user['username']}", "username": user['username']}


@app.post("/register", response_model=UserResponse)
def register_user(form_data: UserCreate):
    """
    Handles new user registration into the 'dashboard_users' table.
    """
    existing_user = get_user_by_username(form_data.username)
    if existing_user:
        raise HTTPException(
            status_code=400, # Bad Request
            detail="Username is already taken"
        )
    
    # This now writes to 'dashboard_users'
    new_user = create_user(form_data.username, form_data.email, form_data.password)
    
    if not new_user:
        raise HTTPException(
            status_code=400,
            detail="Email may already be in use or another error occurred"
        )
    
    return new_user


# --- Analytics Endpoints (Using 'users', 'posts', etc.) ---

@app.get("/top_influencers")
def get_top_influencers(hours: int = 24, limit: int = 10):
    try:
        results = list(top_influencers(hours, limit))
        return results
    except Exception as e:
        print(f"Error fetching top influencers: {e}")
        raise HTTPException(status_code=500, detail="Could not fetch top influencers")

@app.get("/sentiment_trend")
def get_sentiment_trend(tag: str = Query(...), hours: int = 48, bucket_minutes: int = 60):
    try:
        results = list(sentiment_trend(tag, hours, bucket_minutes))
        return results if results else [{"tag": tag, "points": []}]
    except Exception as e:
        print(f"Error fetching sentiment trend for '{tag}': {e}")
        raise HTTPException(status_code=500, detail=f"Could not fetch sentiment trend for {tag}")


@app.get("/hashtag_pairs")
def get_hashtag_cooccurrence(hours: int = 24, limit: int = 25):
    try:
        results = list(hashtag_pairs(hours, limit))
        return results
    except Exception as e:
        print(f"Error fetching hashtag pairs: {e}")
        raise HTTPException(status_code=500, detail="Could not fetch hashtag pairs")

@app.get("/stats")
def get_network_stats(hours: int = 24):
    try:
        results = network_stats(hours)
        return results if results else {"nodes": 0, "edges": 0, "density": 0.0}
    except Exception as e:
        print(f"Error fetching network stats: {e}")
        raise HTTPException(status_code=500, detail="Could not fetch network stats")

@app.get("/graph")
def get_graph_data(hours: int = 24, limit: int = 300):
    try:
        results = graph_users(hours, limit)
        return results if results else {"nodes": [], "links": []}
    except Exception as e:
        print(f"Error fetching graph data: {e}")
        raise HTTPException(status_code=500, detail="Could not fetch graph data")

@app.get("/communities/by_hashtag")
def get_comms_by_hashtag(tag: str = Query(...), hours: int = 24):
    try:
        results = list(communities_for_hashtag(tag, hours))
        return results
    except Exception as e:
        print(f"Error fetching communities by hashtag '{tag}': {e}")
        raise HTTPException(status_code=500, detail=f"Could not fetch communities for {tag}")

@app.get("/health")
def health_check():
    return {"status": "ok"}

