from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pymongo import MongoClient
import datetime
from bson.objectid import ObjectId
from typing import Optional
import urllib.parse
import os
import requests 
import base64   
import random   
import re       # 🔥 Regex import (Smart Image Prompt Extract karne ke liye)
from dotenv import load_dotenv

# Environment Variables Load karo
load_dotenv()

# Apni ai_services wali file se function import karo
from ai_service import generate_marketing_content 

app = FastAPI()

# CORS Middleware Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MONGODB CONNECTION SETUP
MONGO_URI = "mongodb+srv://rupender422004:Vridhi123@vridhi.5axcwzf.mongodb.net/vridhi_database?retryWrites=true&w=majority&appName=Vridhi"
try:
    mongo_client = MongoClient(MONGO_URI)
    db = mongo_client["vridhi_database"]      
    campaigns_collection = db["campaigns"]    
    users_collection = db["users"]            
    print("✅ MongoDB Connected Successfully!")
except Exception as e:
    print(f"❌ MongoDB Connection Error: {e}")


# PYDANTIC MODELS (Payload Structures)
class CampaignRequest(BaseModel):
    url: str
    competitor_url: Optional[str] = ""
    user_id: Optional[str] = ""
    name: Optional[str] = "Campaign"
    category: Optional[str] = ""
    description: Optional[str] = ""
    tone: Optional[str] = "Professional"
    audience: Optional[str] = "General Audience"
    generate_image: Optional[bool] = False
    image_model: Optional[str] = "pollinations" 
    image_style: Optional[str] = "highly detailed, 4k, realistic photography" 

class UserSignup(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str


# 1. SIGNUP API
@app.post("/signup")
async def signup(user: UserSignup):
    if users_collection.find_one({"email": user.email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = {
        "username": user.username,
        "email": user.email,
        "password": user.password
    }
    result = users_collection.insert_one(new_user)
    
    return {
        "message": "User created successfully", 
        "user": {
            "user_id": str(result.inserted_id), 
            "name": user.username, 
            "email": user.email
        }
    }


# 2. LOGIN API
@app.post("/login")
async def login(user: UserLogin):
    db_user = users_collection.find_one({"email": user.email, "password": user.password})
    
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
        
    return {
        "message": "Login successful", 
        "user": {
            "user_id": str(db_user["_id"]), 
            "name": db_user["username"], 
            "email": db_user["email"]
        }
    }


# 3. GENERATE MARKETING API (With Advanced Base64 & Smart Prompt Extractor)

@app.post("/generate-marketing")
async def create_campaign(payload: CampaignRequest):
    print(f"⏳ Received request for: {payload.url}")
    
    # --- A. AI Text Generation ---
    result = generate_marketing_content(payload) 
    
    # --- B. 🔥 AGGRESSIVE SMART IMAGE PROMPT EXTRACTOR ---
    # Default prompt agar LLM fail ho jaye
    final_image_prompt = f"Product photography of {payload.name} {payload.category}, {payload.image_style}" 
    
    # Regex findall use karke saare prompts dhoondho (kyunki competitor ke case me do ho sakte hain)
    prompts_found = re.findall(r'\[IMAGE_PROMPT\](.*?)\[/IMAGE_PROMPT\]', result, re.DOTALL | re.IGNORECASE)
    
    if prompts_found:
        # Hamesha pehla (main brand ka) prompt use karo
        extracted_prompt = prompts_found[0].strip()
        final_image_prompt = f"{extracted_prompt}, {payload.image_style}"
        print(f"🎯 Smart AI Prompt Extracted: {final_image_prompt}")
    
    # 🔥 CRITICAL FIX: UI se Kachra Hatao
    # Ab result me se saare [IMAGE_PROMPT] blocks delete kar do, chahe ek ho ya do
    clean_result = re.sub(r'\[IMAGE_PROMPT\].*?\[/IMAGE_PROMPT\]', '', result, flags=re.DOTALL | re.IGNORECASE).strip()

    # --- C. STABLE DIFFUSION / POLLINATIONS IMAGE GENERATION ---
    image_url = ""
    if payload.generate_image:
        print(f"🎨 Triggering Image Engine -> Model: {payload.image_model}")
        
        try:
            # OPTION 1: Hugging Face API (Stable Diffusion XL)
            hf_key = os.getenv("HF_API_KEY")
            if payload.image_model == "huggingface" and hf_key:
                API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-xl-base-1.0"
                headers = {"Authorization": f"Bearer {hf_key}"}
                
                response = requests.post(API_URL, headers=headers, json={"inputs": final_image_prompt}, timeout=30)
                if response.status_code == 200:
                    base64_img = base64.b64encode(response.content).decode('utf-8')
                    image_url = f"data:image/jpeg;base64,{base64_img}"
                    print("✅ Stable Diffusion Image Generated Successfully!")
                else:
                    raise Exception(f"HF Error: {response.text}")
            else:
                raise Exception("Use Pollinations Fallback")
                
        except Exception as e:
            # OPTION 2: Pollinations.ai Fallback
            try:
                safe_prompt = urllib.parse.quote(final_image_prompt)
                seed = random.randint(1, 999999)
                p_url = f"https://image.pollinations.ai/prompt/{safe_prompt}?width=800&height=400&nologo=true&seed={seed}"
                
                response = requests.get(p_url, timeout=20)
                if response.status_code == 200:
                    base64_img = base64.b64encode(response.content).decode('utf-8')
                    image_url = f"data:image/jpeg;base64,{base64_img}"
                    print("✅ Pollinations Image Downloaded & Encoded Successfully!")
            except Exception as e2:
                print(f"❌ Both Image Engines Failed: {e2}")

    # --- D. Database Save Logic ---
    if "❌" not in clean_result and clean_result.strip() != "":
        try:
            campaign_data = {
                "user_id": payload.user_id,
                "name": payload.name,
                "category": payload.category,
                "tone": payload.tone,
                "audience": payload.audience,
                "target_url": payload.url,
                "competitor_url": payload.competitor_url,
                "generated_content": clean_result, # Use the clean text without image prompts
                "image_url": image_url, 
                "timestamp": datetime.datetime.utcnow() 
            }
            campaigns_collection.insert_one(campaign_data)
            print("💾 Campaign saved successfully to MongoDB!")
        except Exception as db_error:
            print(f"⚠️ Could not save to DB: {db_error}")
    
    # Return the clean text to the frontend
    return {"status": "success", "data": clean_result, "image_url": image_url}


# 4. GET ALL CAMPAIGNS API
@app.get("/get-campaigns/{user_id}")
async def fetch_campaigns(user_id: str):
    try:
        campaigns = list(campaigns_collection.find({"user_id": user_id}).sort("timestamp", -1))
        for camp in campaigns:
            camp["_id"] = str(camp["_id"])
        return {"status": "success", "data": campaigns}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# 5. DELETE CAMPAIGN API
@app.delete("/delete-campaign/{campaign_id}")
async def delete_campaign(campaign_id: str):
    try:
        result = campaigns_collection.delete_one({"_id": ObjectId(campaign_id)})
        if result.deleted_count == 1:
            return {"message": "Campaign deleted successfully"}
        raise HTTPException(status_code=404, detail="Campaign not found")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))