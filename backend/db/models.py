from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from datetime import datetime, timezone
from backend.db.database import Base


def utcnow():
    # datetime.utcnow() is deprecated; columns are naive timestamps, so drop tzinfo
    return datetime.now(timezone.utc).replace(tzinfo=None)

class Video(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True)
    video_id = Column(String, unique=True, nullable=False)
    title = Column(String)
    channel = Column(String)
    url = Column(String)
    ingested_at = Column(DateTime, default=utcnow)

    chunks = relationship("Chunk", back_populates="video", cascade="all, delete")
    summary = relationship("Summary", back_populates="video", uselist=False)
    # uselist=False means one video has exactly one summary — not a list


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False)
    text = Column(Text, nullable=False)
    start_time = Column(Float)
    embedding = Column(Vector(384))

    video = relationship("Video", back_populates="chunks")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False, unique=True)
    url = Column(String, nullable=False)
    summary_text = Column(Text, nullable=False)
    key_moments = Column(Text, nullable=False)  # stored as JSON string
    created_at = Column(DateTime, default=utcnow)

    video = relationship("Video", back_populates="summary")