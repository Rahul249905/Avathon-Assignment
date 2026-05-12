from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    AllocationRequest,
    AllocationResponse,
    ScenarioRequest,
    ScenarioResponse,
)
from .generator import generate_scenario
from .algorithms import greedy_allocate, hungarian_allocate, regret_allocate

app = FastAPI(
    title="Fleet Allocation Engine",
    description="Compares Greedy, Hungarian, and Regret-Based allocation strategies for delivery fleet routing.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "service": "Fleet Allocation Engine API v1.0"}


@app.post("/api/scenario/generate", response_model=ScenarioResponse)
def generate(request: ScenarioRequest):
    """Generate a random fleet scenario with trucks and delivery orders."""
    if not (1 <= request.n_trucks <= 15):
        raise HTTPException(400, "n_trucks must be between 1 and 15")
    if not (1 <= request.n_orders <= 25):
        raise HTTPException(400, "n_orders must be between 1 and 25")

    trucks, orders = generate_scenario(
        n_trucks=request.n_trucks,
        n_orders=request.n_orders,
        seed=request.seed,
    )
    return ScenarioResponse(trucks=trucks, orders=orders)


@app.post("/api/allocate", response_model=AllocationResponse)
def allocate(request: AllocationRequest):
    """
    Run all three allocation algorithms on the provided scenario.
    Each algorithm receives an identical copy of trucks and orders.
    Returns per-algorithm assignments and performance metrics.
    """
    if not request.trucks:
        raise HTTPException(400, "At least one truck is required")
    if not request.orders:
        raise HTTPException(400, "At least one order is required")

    trucks = request.trucks
    orders = request.orders

    greedy_result = greedy_allocate(trucks, orders)
    hungarian_result = hungarian_allocate(trucks, orders)
    regret_result = regret_allocate(trucks, orders)

    return AllocationResponse(
        greedy=greedy_result,
        hungarian=hungarian_result,
        regret=regret_result,
    )
