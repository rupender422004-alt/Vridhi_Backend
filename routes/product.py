from fastapi import APIRouter
from schemas import ProductCreate
from database import AppSession
from models import Product
from ai_service import generate_marketing_content
from urllib.parse import urlparse  # <-- Ye URL se naam nikalne ke liye hai

router = APIRouter()

# --- HELPER FUNCTION: URL se Domain extract karne ke liye ---
def get_name_from_url(url: str):
    if not url:
        return "Untitled Campaign"
    try:
        # Parsed result se sirf domain nikalta hai (e.g., www.amazon.in)
        domain = urlparse(url).netloc
        # Agar aage 'www.' laga hai, toh use hata dete hain UI clean rakhne ke liye
        if domain.startswith("www."):
            domain = domain[4:]
        
        # Pura khali ho jaye kisi wajah se toh fallback
        if not domain:
            return "Untitled Campaign"
            
        # First letter capital karke return karta hai (e.g., Amazon.in)
        return domain.capitalize()
    except:
        return "Untitled Campaign"

# RASTA 1: Database mein save karne ke liye
@router.post("/add-product")
def add_product(product: ProductCreate):
    # Agar user ne naam nahi dala, toh URL se naam nikalo
    if not product.name or product.name.strip() == "":
        product.name = get_name_from_url(product.url)

    db = AppSession()
    new_product = Product(
        name=product.name,
        category=product.category,
        price=product.price,
        description=product.description,
        url=product.url,
        user_id=product.user_id
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    db.close()
    return {"message": "Product added successfully"}

# RASTA 2: AI se generate karne ke liye
@router.post("/generate-marketing")
def generate_marketing(product: ProductCreate):
    from database import AppSession
    from models import Product
    from ai_service import generate_marketing_content
    
    db = AppSession()
    try:
        safe_name = product.name if product.name else "Campaign"
        
        # 1. Database mein sabse pehle entry banao taaki blank na dikhe
        new_campaign = Product(
            name=safe_name,
            category=product.category,
            price=product.price,
            url=product.url,
            competitor_url=product.competitor_url,
            description=product.description,
            user_id=product.user_id,
            generated_content="⏳ AI Agents are typing... Please wait for a few seconds." 
        )
        db.add(new_campaign)
        db.commit()
        db.refresh(new_campaign)

        # 2. AI ko data bhejo
        safe_data_for_ai = {
            "name": safe_name,
            "url": product.url,
            "competitor_url": product.competitor_url,
            "description": product.description
        }
        content = generate_marketing_content(safe_data_for_ai)

        # 3. AI ka response wapas database mein update karo
        new_campaign.generated_content = content
        db.commit()

        return {"content": content}

    except Exception as e:
        # Agar kuch crash hua toh error database mein save hoga, blank nahi!
        error_msg = f"❌ Backend Code Error: {str(e)}"
        if 'new_campaign' in locals():
            new_campaign.generated_content = error_msg
            db.commit()
        return {"content": error_msg}
    finally:
        db.close()

# RASTA 3: History dashboard ke liye data bhejna (Ab user_id ke sath!)
@router.get("/products/{user_id}")
def get_products(user_id: int):
    db = AppSession()
    # JADOO YAHAN HAI: Filter lagao taaki sirf is user ka data aaye
    products = db.query(Product).filter(Product.user_id == user_id).all()
    db.close()
    return products
# NAYA RASTA: Campaign Delete Karne Ke Liye
@router.delete("/delete-campaign/{campaign_id}")
def delete_campaign(campaign_id: int):
    from database import AppSession
    from models import Product
    
    db = AppSession()
    campaign = db.query(Product).filter(Product.id == campaign_id).first()
    
    if not campaign:
        db.close()
        return {"error": "Campaign not found"}
        
    db.delete(campaign)
    db.commit()
    db.close()
    return {"message": "Campaign deleted successfully!"}