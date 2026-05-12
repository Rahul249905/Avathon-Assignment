from pydantic import BaseModel
from typing import List, Optional
from enum import Enum


class Location(BaseModel):
    lat: float
    lng: float


class TruckStatus(str, Enum):
    AVAILABLE = "available"
    ASSIGNED = "assigned"


class OrderPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Truck(BaseModel):
    id: str
    name: str
    location: Location
    capacity_kg: float
    current_load_kg: float = 0.0
    available_from: str = "08:00"
    available_until: str = "20:00"
    status: TruckStatus = TruckStatus.AVAILABLE


class Order(BaseModel):
    id: str
    description: str
    pickup_location: Location
    delivery_location: Location
    weight_kg: float
    priority: OrderPriority
    time_window_start: str
    time_window_end: str


class Assignment(BaseModel):
    truck_id: str
    order_id: str
    distance_km: float
    explanation: str
    score: float = 0.0


class AlgorithmResult(BaseModel):
    assignments: List[Assignment]
    unassigned_order_ids: List[str]
    metrics: dict
    execution_time_ms: float


class ScenarioRequest(BaseModel):
    n_trucks: int = 8
    n_orders: int = 12
    seed: Optional[int] = None


class ScenarioResponse(BaseModel):
    trucks: List[Truck]
    orders: List[Order]


class AllocationRequest(BaseModel):
    trucks: List[Truck]
    orders: List[Order]


class AllocationResponse(BaseModel):
    greedy: AlgorithmResult
    hungarian: AlgorithmResult
    regret: AlgorithmResult
