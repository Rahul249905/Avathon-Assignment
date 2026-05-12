"""
Test Suite: Fleet Allocation Engine
====================================
Tests cover:
 - Correctness: capacity constraints never violated, no duplicate truck assignments
 - Edge cases: empty input, over-heavy orders, single truck/order
 - Comparative: all algorithms produce valid metrics; Hungarian isn't worse than
   random on well-constrained equal-size problems
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.models import Truck, Order, Location, OrderPriority, TruckStatus
from app.algorithms.greedy import greedy_allocate
from app.algorithms.hungarian import hungarian_allocate
from app.algorithms.regret_based import regret_allocate
from app.algorithms.base import haversine
from app.generator import generate_scenario


# ── Fixture helpers ────────────────────────────────────────────────────────────

def make_truck(id: str, lat: float, lng: float, capacity: float) -> Truck:
    return Truck(
        id=id,
        name=f"Truck {id}",
        location=Location(lat=lat, lng=lng),
        capacity_kg=capacity,
    )


def make_order(
    id: str,
    lat: float,
    lng: float,
    weight: float,
    priority: str = "medium",
) -> Order:
    return Order(
        id=id,
        description=f"Order {id}",
        pickup_location=Location(lat=lat, lng=lng),
        delivery_location=Location(lat=lat + 0.02, lng=lng + 0.02),
        weight_kg=weight,
        priority=OrderPriority(priority),
        time_window_start="09:00",
        time_window_end="17:00",
    )


# Standard 3-truck / 4-order scenario
TRUCKS = [
    make_truck("t1", 41.85, -87.70, 1000.0),  # large — can serve any order
    make_truck("t2", 41.90, -87.75, 500.0),   # small
    make_truck("t3", 41.80, -87.65, 750.0),   # medium
]

ORDERS = [
    make_order("o1", 41.86, -87.71, 200.0, "high"),
    make_order("o2", 41.88, -87.73, 400.0, "medium"),
    make_order("o3", 41.82, -87.67, 600.0, "low"),
    make_order("o4", 41.95, -87.80, 900.0, "high"),  # Only t1 (1000 kg) can handle this
]


# ── Haversine unit tests ───────────────────────────────────────────────────────

class TestHaversine:
    def test_zero_distance(self):
        loc = Location(lat=41.85, lng=-87.70)
        assert haversine(loc, loc) == pytest.approx(0.0, abs=1e-6)

    def test_known_distance(self):
        # Chicago (~41.85, -87.65) to Evanston (~42.04, -87.69) ≈ 21 km
        chicago = Location(lat=41.85, lng=-87.65)
        evanston = Location(lat=42.04, lng=-87.69)
        dist = haversine(chicago, evanston)
        assert 18 < dist < 24

    def test_symmetry(self):
        a = Location(lat=41.85, lng=-87.70)
        b = Location(lat=41.90, lng=-87.75)
        assert haversine(a, b) == pytest.approx(haversine(b, a), rel=1e-9)


# ── Greedy tests ──────────────────────────────────────────────────────────────

class TestGreedy:
    def test_assigns_up_to_min_trucks_orders(self):
        result = greedy_allocate(TRUCKS, ORDERS)
        # 3 trucks, 4 orders → at most 3 assignments
        assert len(result.assignments) <= 3

    def test_capacity_constraint_never_violated(self):
        result = greedy_allocate(TRUCKS, ORDERS)
        truck_map = {t.id: t for t in TRUCKS}
        order_map = {o.id: o for o in ORDERS}
        for a in result.assignments:
            assert order_map[a.order_id].weight_kg <= truck_map[a.truck_id].capacity_kg

    def test_no_truck_assigned_twice(self):
        result = greedy_allocate(TRUCKS, ORDERS)
        truck_ids = [a.truck_id for a in result.assignments]
        assert len(truck_ids) == len(set(truck_ids))

    def test_unassigned_list_is_complement(self):
        result = greedy_allocate(TRUCKS, ORDERS)
        assigned_ids = {a.order_id for a in result.assignments}
        unassigned = set(result.unassigned_order_ids)
        all_order_ids = {o.id for o in ORDERS}
        assert assigned_ids | unassigned == all_order_ids
        assert assigned_ids & unassigned == set()

    def test_fulfillment_rate_in_range(self):
        result = greedy_allocate(TRUCKS, ORDERS)
        rate = result.metrics["fulfillment_rate_pct"]
        assert 0.0 <= rate <= 100.0

    def test_returns_execution_time(self):
        result = greedy_allocate(TRUCKS, ORDERS)
        assert result.execution_time_ms >= 0

    def test_empty_orders(self):
        result = greedy_allocate(TRUCKS, [])
        assert result.metrics["assigned_orders"] == 0
        assert result.unassigned_order_ids == []

    def test_infeasible_heavy_order(self):
        heavy = make_order("heavy", 41.85, -87.70, 5000.0, "high")
        result = greedy_allocate(TRUCKS, [heavy])
        assert result.metrics["assigned_orders"] == 0
        assert "heavy" in result.unassigned_order_ids

    def test_high_priority_assigned_before_low(self):
        """Greedy should prefer high-priority orders earlier in sequence."""
        # One truck, two orders — high priority should get the truck
        single_truck = [make_truck("tx", 41.85, -87.70, 1000.0)]
        two_orders = [
            make_order("low_o", 41.86, -87.71, 200.0, "low"),
            make_order("high_o", 41.95, -87.80, 200.0, "high"),
        ]
        result = greedy_allocate(single_truck, two_orders)
        assigned = {a.order_id for a in result.assignments}
        assert "high_o" in assigned


# ── Hungarian tests ───────────────────────────────────────────────────────────

class TestHungarian:
    def test_assigns_up_to_min_trucks_orders(self):
        result = hungarian_allocate(TRUCKS, ORDERS)
        assert len(result.assignments) <= min(len(TRUCKS), len(ORDERS))

    def test_capacity_constraint_never_violated(self):
        result = hungarian_allocate(TRUCKS, ORDERS)
        truck_map = {t.id: t for t in TRUCKS}
        order_map = {o.id: o for o in ORDERS}
        for a in result.assignments:
            assert order_map[a.order_id].weight_kg <= truck_map[a.truck_id].capacity_kg

    def test_no_truck_assigned_twice(self):
        result = hungarian_allocate(TRUCKS, ORDERS)
        truck_ids = [a.truck_id for a in result.assignments]
        assert len(truck_ids) == len(set(truck_ids))

    def test_no_order_assigned_twice(self):
        result = hungarian_allocate(TRUCKS, ORDERS)
        order_ids = [a.order_id for a in result.assignments]
        assert len(order_ids) == len(set(order_ids))

    def test_empty_trucks(self):
        result = hungarian_allocate([], ORDERS)
        assert result.metrics["assigned_orders"] == 0

    def test_equal_size_optimality(self):
        """On a 3×3 problem, Hungarian total distance should be ≤ any single greedy run."""
        trucks_3 = TRUCKS[:3]
        orders_3 = ORDERS[:3]
        h = hungarian_allocate(trucks_3, orders_3)
        g = greedy_allocate(trucks_3, orders_3)
        # Hungarian is globally optimal for equal-size problems
        assert h.metrics["total_distance_km"] <= g.metrics["total_distance_km"] + 0.5

    def test_infeasible_heavy_order(self):
        heavy = make_order("heavy", 41.85, -87.70, 5000.0, "high")
        result = hungarian_allocate(TRUCKS, [heavy])
        assert result.metrics["assigned_orders"] == 0


# ── Regret-Based tests ────────────────────────────────────────────────────────

class TestRegretBased:
    def test_assigns_feasible_orders(self):
        result = regret_allocate(TRUCKS, ORDERS)
        assert len(result.assignments) >= 1

    def test_capacity_constraint_never_violated(self):
        result = regret_allocate(TRUCKS, ORDERS)
        truck_map = {t.id: t for t in TRUCKS}
        order_map = {o.id: o for o in ORDERS}
        for a in result.assignments:
            assert order_map[a.order_id].weight_kg <= truck_map[a.truck_id].capacity_kg

    def test_no_truck_assigned_twice(self):
        result = regret_allocate(TRUCKS, ORDERS)
        truck_ids = [a.truck_id for a in result.assignments]
        assert len(truck_ids) == len(set(truck_ids))

    def test_single_option_assigned_first(self):
        """
        o4 (900 kg) can ONLY be served by t1 (1000 kg).
        Regret-based should recognise this maximum-regret order
        and assign it to t1 before t1 is taken by other orders.
        """
        result = regret_allocate(TRUCKS, ORDERS)
        assigned_ids = {a.order_id for a in result.assignments}
        assert "o4" in assigned_ids
        # And it must go to t1 — the only truck that can carry 900 kg
        o4_assignment = next(a for a in result.assignments if a.order_id == "o4")
        assert o4_assignment.truck_id == "t1"

    def test_empty_orders(self):
        result = regret_allocate(TRUCKS, [])
        assert result.metrics["assigned_orders"] == 0

    def test_infeasible_order_unassigned(self):
        heavy = make_order("heavy", 41.85, -87.70, 5000.0, "high")
        result = regret_allocate(TRUCKS, [heavy])
        assert result.metrics["assigned_orders"] == 0
        assert "heavy" in result.unassigned_order_ids


# ── Cross-algorithm comparison tests ─────────────────────────────────────────

class TestComparison:
    def test_all_algorithms_produce_valid_metrics(self):
        for fn in [greedy_allocate, hungarian_allocate, regret_allocate]:
            result = fn(TRUCKS, ORDERS)
            m = result.metrics
            assert 0.0 <= m["fulfillment_rate_pct"] <= 100.0
            assert m["total_distance_km"] >= 0
            assert m["avg_distance_km"] >= 0
            assert m["trucks_utilized"] <= len(TRUCKS)

    def test_metrics_consistent_with_assignments(self):
        for fn in [greedy_allocate, hungarian_allocate, regret_allocate]:
            result = fn(TRUCKS, ORDERS)
            m = result.metrics
            assert m["assigned_orders"] == len(result.assignments)
            assert m["unassigned_orders"] == len(result.unassigned_order_ids)
            assert m["assigned_orders"] + m["unassigned_orders"] == m["total_orders"]

    def test_generator_produces_valid_scenario(self):
        trucks, orders = generate_scenario(n_trucks=5, n_orders=8, seed=99)
        assert len(trucks) == 5
        assert len(orders) == 8
        for t in trucks:
            assert t.capacity_kg > 0
        for o in orders:
            assert o.weight_kg > 0

    def test_deterministic_with_seed(self):
        t1, o1 = generate_scenario(n_trucks=6, n_orders=8, seed=42)
        t2, o2 = generate_scenario(n_trucks=6, n_orders=8, seed=42)
        assert [t.location.lat for t in t1] == [t.location.lat for t in t2]
        assert [o.weight_kg for o in o1] == [o.weight_kg for o in o2]

    def test_all_algorithms_on_generated_scenario(self):
        trucks, orders = generate_scenario(n_trucks=8, n_orders=12, seed=7)
        for fn in [greedy_allocate, hungarian_allocate, regret_allocate]:
            result = fn(trucks, orders)
            # No crash, valid structure
            assert isinstance(result.assignments, list)
            assert isinstance(result.metrics, dict)
