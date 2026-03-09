import os
from datetime import timedelta

class Config:
    SECRET_KEY = "my-secret-key-123"
    JWT_SECRET_KEY = "my-jwt-secret-456"
    
    SQLALCHEMY_DATABASE_URI = "postgresql://postgres:password@localhost:5432/healthcare_db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    
    AWS_ACCESS_KEY_ID = ""
    AWS_SECRET_ACCESS_KEY = ""
    AWS_S3_BUCKET = "healthcare-audit-logs"
    AWS_REGION = "us-east-1"
    
    ANOMALY_CONTAMINATION = 0.05
    ANOMALY_ALERT_THRESHOLD = 0.7 
