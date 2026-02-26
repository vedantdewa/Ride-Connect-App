from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import math
import uuid
import datetime

app = FastAPI(
    title="Ride Connect Backend API",
    description="Python Backend for the Ride Connect Mobile Application",
    version="1.0.0"
)

# --- In-Memory Database Models & Stores ---
class User(BaseModel):
    id: str
    email: str
    password_hash: str
    role: str = "rider"
    suspended: bool = False
    lat: Optional[float] = None
    lng: Optional[float] = None

class Alert(BaseModel):
    id: str
    type: str  # Pothole, Accident, Police, Roadblock
    lat: float
    lng: float
    timestamp: datetime.datetime
    user_id: str

class Post(BaseModel):
    id: str
    content: str
    timestamp: datetime.datetime
    user_id: str
    reported: bool = False

# Mock Databases for rapid prototyping
db_users = {}
db_alerts = {}
db_posts = {}
db_tokens = {}

# --- Request Schemas ---
class UserRegister(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class LocationUpdate(BaseModel):
    lat: float
    lng: float

class AlertCreate(BaseModel):
    type: str
    lat: float
    lng: float

class PostCreate(BaseModel):
    content: str

# --- Helper Functions ---
def get_current_user(token: str):
    # Simulated JWT token extraction and verification
    if not token or token not in db_tokens:
        raise HTTPException(status_code=401, detail="Invalid or missing authentication token")
    user_id = db_tokens[token]
    user = db_users.get(user_id)
    if not user or user.suspended:
        raise HTTPException(status_code=403, detail="User account is suspended or not found")
    return user

def require_admin(token: str):
    user = get_current_user(token)
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user

def haversine(lat1, lon1, lat2, lon2):
    # Calculate distance between two coordinates in km
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2)**2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# --- 4.1 User Authentication ---
@app.post("/api/auth/register", tags=["Authentication"])
def register(user: UserRegister):
    if len(user.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long")
    for u in db_users.values():
        if u.email == user.email:
            raise HTTPException(status_code=400, detail="Email is already registered")
    
    user_id = str(uuid.uuid4())
    new_user = User(
        id=user_id,
        email=user.email,
        password_hash=user.password + "_hashed", # Simplified hash simulation
        role="rider"
    )
    db_users[user_id] = new_user
    return {"message": "Registration successful", "user_id": user_id}

@app.post("/api/auth/login", tags=["Authentication"])
def login(user: UserLogin):
    for u in db_users.values():
        if u.email == user.email and u.password_hash == user.password + "_hashed":
            token = str(uuid.uuid4())
            db_tokens[token] = u.id
            return {"token": token, "role": u.role}
    raise HTTPException(status_code=401, detail="Invalid email or password")

# --- 4.2 Real-Time Navigation ---
@app.post("/api/location", tags=["Navigation"])
def update_location(loc: LocationUpdate, token: str):
    user = get_current_user(token)
    db_users[user.id].lat = loc.lat
    db_users[user.id].lng = loc.lng
    return {"message": "GPS coordinates updated"}

# --- 4.3 Alert Reporting System ---
@app.post("/api/alerts", tags=["Alerts"])
def create_alert(alert: AlertCreate, token: str):
    user = get_current_user(token)
    alert_id = str(uuid.uuid4())
    new_alert = Alert(
        id=alert_id,
        type=alert.type,
        lat=alert.lat,
        lng=alert.lng,
        timestamp=datetime.datetime.utcnow(),
        user_id=user.id
    )
    db_alerts[alert_id] = new_alert
    return {"message": "Hazard alert broadcasted", "alert_id": alert_id}

@app.get("/api/alerts", tags=["Alerts"])
def get_nearby_alerts(lat: float, lng: float, token: str):
    user = get_current_user(token)
    nearby_alerts = []
    now = datetime.datetime.utcnow()
    for alert in db_alerts.values():
        # Hide alerts older than 24 hours
        if now - alert.timestamp > datetime.timedelta(hours=24):
            continue
        dist = haversine(lat, lng, alert.lat, alert.lng)
        if dist <= 10.0:  # 10km broadcast radius
            nearby_alerts.append(alert)
    return {"alerts": nearby_alerts}

# --- 4.4 Weather Monitoring ---
@app.get("/api/weather", tags=["Weather"])
def get_weather_alerts(lat: float, lng: float):
    # Simulated internal microservice calling OpenWeather API
    return {
        "location": {"lat": lat, "lng": lng},
        "weather": "Heavy rain",
        "visibility": "Poor",
        "wind_speed": "45 km/h",
        "warnings": ["Storm alert", "Reduced visibility - Drive Safe"]
    }

# --- 4.5 Community Feed ---
@app.post("/api/posts", tags=["Community"])
def create_post(post: PostCreate, token: str):
    user = get_current_user(token)
    post_id = str(uuid.uuid4())
    new_post = Post(
        id=post_id,
        content=post.content,
        timestamp=datetime.datetime.utcnow(),
        user_id=user.id
    )
    db_posts[post_id] = new_post
    return {"message": "Community post published", "post_id": post_id}

@app.get("/api/posts", tags=["Community"])
def get_posts(token: str):
    user = get_current_user(token)
    sorted_posts = sorted(db_posts.values(), key=lambda p: p.timestamp, reverse=True)
    return {"feed": sorted_posts}

@app.post("/api/posts/{post_id}/report", tags=["Community"])
def report_post(post_id: str, token: str):
    user = get_current_user(token)
    if post_id in db_posts:
        db_posts[post_id].reported = True
        return {"message": "Post reported to moderators"}
    raise HTTPException(status_code=404, detail="Post not found")

# --- 4.6 Admin Controls ---
@app.get("/api/admin/flagged_posts", tags=["Admin Dashboard"])
def get_flagged_posts(token: str):
    admin = require_admin(token)
    flagged = [p for p in db_posts.values() if p.reported]
    return {"flagged_posts": flagged}

@app.delete("/api/admin/posts/{post_id}", tags=["Admin Dashboard"])
def delete_post(post_id: str, token: str):
    admin = require_admin(token)
    if post_id in db_posts:
        del db_posts[post_id]
        return {"message": "Post successfully deleted"}
    raise HTTPException(status_code=404, detail="Post not found")

@app.post("/api/admin/users/{user_id}/suspend", tags=["Admin Dashboard"])
def suspend_user(user_id: str, token: str):
    admin = require_admin(token)
    if user_id in db_users:
        db_users[user_id].suspended = True
        return {"message": "User account suspended safely"}
    raise HTTPException(status_code=404, detail="User not found")

# Insert a default Admin on Startup for testing purposes
@app.on_event("startup")
def startup_event():
    admin_id = str(uuid.uuid4())
    db_users[admin_id] = User(
        id=admin_id,
        email="admin@rideconnect.com",
        password_hash="admin123_hashed",
        role="admin"
    )
