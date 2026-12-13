import os

class Config:
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///fibertech.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
