from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

carrier_id_counter = 4
shipment_id_counter = 2

class CarrierCreateUpdate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: str

@app.get("/carriers")
def get_carriers(keyword: Optional[str] = None, status: Optional[str] = None, min_weight: Optional[int] = None):
    results = carriers.copy()
    if status:
        results = [c for c in results if c["status"] == status]
    if min_weight is not None:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    if keyword:
        keyword_lower = keyword.lower()
        results = [c for c in results if keyword_lower in c["code"].lower() or keyword_lower in c["name"].lower()]
    return results

@app.get("/carriers/{carrier_id}")
def get_carrier_by_id(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/carriers")
def create_carrier(carrier_data: CarrierCreateUpdate):
    global carrier_id_counter
    if carrier_data.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Trạng thái status không hợp lệ.")
    for c in carriers:
        if c["code"] == carrier_data.code:
            raise HTTPException(status_code=400, detail="Mã code đối tác đã tồn tại.")
    new_carrier = {
        "id": carrier_id_counter,
        "code": carrier_data.code,
        "name": carrier_data.name,
        "max_weight_capacity": carrier_data.max_weight_capacity,
        "status": carrier_data.status
    }
    carriers.append(new_carrier)
    carrier_id_counter += 1
    return new_carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_data: CarrierCreateUpdate):
    if carrier_data.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Trạng thái status không hợp lệ.")
    target_carrier = None
    for c in carriers:
        if c["id"] == carrier_id:
            target_carrier = c
            break
    if not target_carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    for c in carriers:
        if c["code"] == carrier_data.code and c["id"] != carrier_id:
            raise HTTPException(status_code=400, detail="Mã code đối tác đã tồn tại.")
    target_carrier["code"] = carrier_data.code
    target_carrier["name"] = carrier_data.name
    target_carrier["max_weight_capacity"] = carrier_data.max_weight_capacity
    target_carrier["status"] = carrier_data.status
    return target_carrier

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for i, c in enumerate(carriers):
        if c["id"] == carrier_id:
            carriers.pop(i)
            return {"message": "Xóa đối tác thành công"}
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.get("/shipments")
def get_shipments():
    return shipments

@app.post("/shipments")
def create_shipment(shipment_data: ShipmentCreate):
    global shipment_id_counter
    if shipment_data.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
        raise HTTPException(status_code=400, detail="Ca làm việc (shift) không hợp lệ.")
    target_carrier = None
    for c in carriers:
        if c["id"] == shipment_data.carrier_id:
            target_carrier = c
            break
    if not target_carrier:
        raise HTTPException(status_code=400, detail="Đối tác vận chuyển không tồn tại.")
    if target_carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Đối tác đang bị đình chỉ hoặc ngừng hoạt động.")
    if shipment_data.total_weight > target_carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Khối lượng chuyến hàng vượt quá tải trọng.")
    for s in shipments:
        if (s["carrier_id"] == shipment_data.carrier_id and 
            s["dispatch_date"] == shipment_data.dispatch_date and 
            s["shift"] == shipment_data.shift):
            raise HTTPException(status_code=400, detail="Đối tác này đã được xếp lịch vào ca này.")
    new_shipment = {
        "id": shipment_id_counter,
        "carrier_id": shipment_data.carrier_id,
        "order_reference": shipment_data.order_reference,
        "total_weight": shipment_data.total_weight,
        "dispatch_date": shipment_data.dispatch_date,
        "shift": shipment_data.shift
    }
    shipments.append(new_shipment)
    shipment_id_counter += 1
    return new_shipment