from fastapi import FastAPI, HTTPException, Depends, Request, status
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import pytz

SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:123@localhost:3306/fastapi_db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ParkingSlot(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slot_code = Column(String(50), unique=True, nullable=False)
    zone_name = Column(String(255), nullable=False)
    max_weight = Column(Integer, nullable=False)
    is_available = Column(Boolean, default=True)

Base.metadata.create_all(bind=engine)

class ParkingSlotCreate(BaseModel):
    slot_code: str
    zone_name: str = Field(min_length=3)
    max_weight: int = Field(gt=0)
    is_available: Optional[bool] = True

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def format_response(status_code: int, message: str, error, data, path: str):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(pytz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }

@app.post("/parking-slots", status_code=status.HTTP_201_CREATED)
def create_parking_slot(slot: ParkingSlotCreate, request: Request, db: Session = Depends(get_db)):
    existing_slot = db.query(ParkingSlot).filter(ParkingSlot.slot_code == slot.slot_code).first()
    if existing_slot:
        raise HTTPException(
            status_code=400,
            detail=format_response(400, "Tạo thất bại", "Mã vị trí đã tồn tại", None, request.url.path)
        )

    new_slot = ParkingSlot(
        slot_code=slot.slot_code,
        zone_name=slot.zone_name,
        max_weight=slot.max_weight,
        is_available=slot.is_available
    )

    try:
        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)
        
        data = {
            "id": new_slot.id,
            "slot_code": new_slot.slot_code,
            "zone_name": new_slot.zone_name,
            "max_weight": new_slot.max_weight,
            "is_available": new_slot.is_available
        }
        return format_response(201, "Thêm vị trí đỗ xe thành công", None, data, request.url.path)
    
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=format_response(500, "Lỗi máy chủ", str(e), None, request.url.path)
        )

@app.get("/parking-slots")
def get_parking_slots(request: Request, db: Session = Depends(get_db)):
    slots = db.query(ParkingSlot).all()
    data = [
        {
            "id": s.id,
            "slot_code": s.slot_code,
            "zone_name": s.zone_name,
            "max_weight": s.max_weight,
            "is_available": s.is_available
        } for s in slots
    ]
    return format_response(200, "Lấy danh sách thành công", None, data, request.url.path)

@app.get("/parking-slots/{slot_id}")
def get_parking_slot_detail(slot_id: int, request: Request, db: Session = Depends(get_db)):
    slot = db.query(ParkingSlot).filter(ParkingSlot.id == slot_id).first()
    
    if not slot:
        raise HTTPException(
            status_code=404,
            detail=format_response(404, "Parking slot not found", "Not Found", None, request.url.path)
        )

    data = {
        "id": slot.id,
        "slot_code": slot.slot_code,
        "zone_name": slot.zone_name,
        "max_weight": slot.max_weight,
        "is_available": slot.is_available
    }
    return format_response(200, "Lấy chi tiết thành công", None, data, request.url.path)