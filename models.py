from sqlalchemy import Column, Integer, String, Text
from database import UserBase, AppBase

# Ye 'users.db' mein save hoga
class User(UserBase):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    password = Column(String)

# Ye 'app_data.db' mein save hoga
class Product(AppBase):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=True)
    category = Column(String, nullable=True)
    price = Column(String, nullable=True)
    url = Column(String)
    competitor_url = Column(String, nullable=True) 
    description = Column(Text, nullable=True)
    generated_content = Column(Text, nullable=True)
    user_id = Column(Integer)