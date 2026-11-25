"""
Engine 2: Logic & Rule (Data Structures & Programming)
AgroAdvise v4 - Deterministic Advisory Rules & Priority Queue Engine

Data Structures & Algorithms Built by Hand:
1. AdvisoryPriorityQueue (Binary Min-Heap): Ranks field advisories by urgency score
   (higher urgency -> smaller negative key) so critical/high-risk plots are
   processed first without sorting the entire list every time.
2. Rule Evaluation: Evaluates soil pH compatibility, moisture deficit,
   and nitrogen levels deterministically.

Why this design:
A binary min-heap gives O(log n) insertion and O(log n) pop-highest-urgency,
keeping urgency ranking fast as plots are added while keeping rules auditable.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class CropRule:
    crop_name: str
    ph_min: float
    ph_max: float
    target_moisture_pct: float
    weekly_water_mm: float
    optimal_nitrogen_kg_ha: float


CROP_RULES: Dict[str, CropRule] = {
    "Cotton": CropRule("Cotton", 6.0, 8.0, 35.0, 45.0, 180.0),
    "Soybean": CropRule("Soybean", 6.0, 7.5, 32.0, 38.5, 150.0),
    "Maize": CropRule("Maize", 5.8, 7.2, 34.0, 42.0, 190.0),
    "Chickpea (Bengal Gram)": CropRule("Chickpea (Bengal Gram)", 6.0, 7.8, 26.0, 25.0, 120.0),
    "Groundnut": CropRule("Groundnut", 5.5, 7.0, 30.0, 35.0, 140.0),
}


class AdvisoryPriorityQueue:
    """Hand-built binary min-heap keyed by (-urgency_score, field_id)."""

    def __init__(self) -> None:
        self._heap: List[Tuple[float, int, dict]] = []

    def __len__(self) -> int:
        return len(self._heap)

    def push(self, urgency_score: float, field_id: int, payload: dict) -> None:
        item = (-float(urgency_score), int(field_id), payload)
        self._heap.append(item)
        self._sift_up(len(self._heap) - 1)

    def pop_most_urgent(self) -> Optional[dict]:
        if not self._heap:
            return None
        top = self._heap[0][2]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return top

    def _sift_up(self, idx: int) -> None:
        while idx > 0:
            parent = (idx - 1) // 2
            if self._heap[idx][:2] < self._heap[parent][:2]:
                self._heap[idx], self._heap[parent] = self._heap[parent], self._heap[idx]
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        n = len(self._heap)
        while True:
            smallest = idx
            left = 2 * idx + 1
            right = 2 * idx + 2
            if left < n and self._heap[left][:2] < self._heap[smallest][:2]:
                smallest = left
            if right < n and self._heap[right][:2] < self._heap[smallest][:2]:
                smallest = right
            if smallest != idx:
                self._heap[idx], self._heap[smallest] = self._heap[smallest], self._heap[idx]
                idx = smallest
            else:
                break


def evaluate_field_advisory(field: dict, crop_name: str, rainfall_mm: float = 0.0) -> dict:
    if crop_name not in CROP_RULES:
        raise ValueError(f"Unsupported crop '{crop_name}'")

    rule = CROP_RULES[crop_name]
    ph = float(field["soil_ph"])
    moisture = float(field["soil_moisture_pct"])
    nitrogen = float(field["nitrogen_kg_ha"])

    ph_ok = rule.ph_min <= ph <= rule.ph_max
    moisture_deficit = max(0.0, rule.target_moisture_pct - moisture)
    nitrogen_deficit = max(0.0, rule.optimal_nitrogen_kg_ha - nitrogen)

    raw_irrigation = (rule.weekly_water_mm / 7.0) * 2.0 - max(0.0, float(rainfall_mm))
    irrigation_mm = round(max(0.0, raw_irrigation + moisture_deficit * 0.35), 2)

    if nitrogen_deficit > 35.0:
        fertilizer = f"Apply top-dress Nitrogen (~{round(nitrogen_deficit * 0.5, 1)} kg/ha N equivalent) + balanced NPK"
    elif nitrogen_deficit > 0.0:
        fertilizer = "Light foliar/top-dress nutrient booster recommended"
    else:
        fertilizer = "Soil nitrogen sufficient; maintain standard crop care"

    urgency_score = round(
        (moisture_deficit * 2.0)
        + (nitrogen_deficit * 0.15)
        + (35.0 if not ph_ok else 0.0),
        2,
    )

    if not ph_ok or moisture_deficit >= 12.0 or urgency_score >= 40.0:
        risk_level = "HIGH"
    elif moisture_deficit >= 5.0 or urgency_score >= 18.0:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW"

    return {
        "field_id": field["field_id"],
        "crop_name": crop_name,
        "soil_ph_compatible": ph_ok,
        "moisture_deficit_pct": round(moisture_deficit, 2),
        "irrigation_mm": irrigation_mm,
        "fertilizer_recommendation": fertilizer,
        "urgency_score": urgency_score,
        "risk_level": risk_level,
    }


if __name__ == "__main__":
    sample_fields = [
        {"field_id": 1, "crop": "Cotton", "soil_ph": 7.2, "soil_moisture_pct": 28.5, "nitrogen_kg_ha": 210.0, "rain": 0.0},
        {"field_id": 3, "crop": "Groundnut", "soil_ph": 6.2, "soil_moisture_pct": 19.0, "nitrogen_kg_ha": 140.0, "rain": 2.0},
        {"field_id": 5, "crop": "Chickpea (Bengal Gram)", "soil_ph": 6.8, "soil_moisture_pct": 31.5, "nitrogen_kg_ha": 195.0, "rain": 5.0},
    ]
    pq = AdvisoryPriorityQueue()
    for f in sample_fields:
        res = evaluate_field_advisory(f, f["crop"], rainfall_mm=f["rain"])
        pq.push(res["urgency_score"], f["field_id"], res)

    while len(pq) > 0:
        print(pq.pop_most_urgent())
