from fastapi import APIRouter
from pydantic import BaseModel
from database import UserSession
from models import User
import bcrypt  # 🔥 Humne passlib hata diya aur direct bcrypt use kiya hai

router = APIRouter()

# --- Naye aur Secure Password Functions ---
def get_password_hash(password: str) -> str:
    # Password ko pehle bytes mein convert karna padta hai
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password=pwd_bytes, salt=salt)
    return hashed_password.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Check karte waqt dono ko bytes mein hona chahiye
    password_byte_enc = plain_password.encode('utf-8')
    hashed_password_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password=password_byte_enc, hashed_password=hashed_password_bytes)
# ------------------------------------------

# Pydantic Models (Data structure)
class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

@router.post("/signup")
def signup(user: UserCreate):
    db = UserSession()
    try:
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == user.email).first()
        if existing_user:
            return {"error": "Email already registered"}
        
        # 🔥 Seedha direct hash function use kar rahe hain
        hashed_pw = get_password_hash(user.password)
        
        # Save new user
        new_user = User(name=user.name, email=user.email, password=hashed_pw)
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # 🔥 FIX: Login ki tarah Signup mein bhi poora user object bhejein
        return {
            "message": "User created securely!", 
            "user": {"user_id": new_user.id, "name": new_user.name, "email": new_user.email}
        }
    except Exception as e:
        return {"error": f"Backend Error: {str(e)}"}
    finally:
        db.close()

@router.post("/login")
def login(user: UserLogin):
    db = UserSession()
    try:
        # Find user by email
        db_user = db.query(User).filter(User.email == user.email).first()
        
        # 🔥 Seedha direct verify function use kar rahe hain
        if not db_user or not verify_password(user.password, db_user.password):
            return {"error": "Invalid email or password"}
            
        return {
            "message": "Login successful", 
            "user": {"user_id": db_user.id, "name": db_user.name, "email": db_user.email}
        }
    except Exception as e:
        return {"error": f"Backend Error: {str(e)}"}
    finally:
        db.close()