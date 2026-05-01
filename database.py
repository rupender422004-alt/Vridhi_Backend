from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ---------------------------------------------------------
# 1. USERS DATABASE (Sirf Login/Signup ke liye)
# ---------------------------------------------------------
USER_DB_URL = "sqlite:///./users.db"
engine_users = create_engine(USER_DB_URL, connect_args={"check_same_thread": False})
UserSession = sessionmaker(autocommit=False, autoflush=False, bind=engine_users)
UserBase = declarative_base()

# ---------------------------------------------------------
# 2. APP DATA DATABASE (Campaigns ke liye)
# ---------------------------------------------------------
APP_DB_URL = "sqlite:///./app_data.db"
engine_app = create_engine(APP_DB_URL, connect_args={"check_same_thread": False})
AppSession = sessionmaker(autocommit=False, autoflush=False, bind=engine_app)
AppBase = declarative_base()