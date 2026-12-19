import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql+psycopg://studyflow:studyflow@localhost:5432/studyflow')
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
Session = sessionmaker(engine)
class Base(DeclarativeBase): pass
