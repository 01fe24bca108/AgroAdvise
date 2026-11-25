"""
AgroAdvise v4 Integration Tests & Test Cases
Engine 4: Testing & Validation (Software Engineering & SDLC)
"""

import unittest


class DatabaseConstraintError(Exception):
    pass


class UnauthorizedRoleError(Exception):
    pass


class ValidationError(Exception):
    pass


class MockAgroAdviseDB:
    def __init__(self):
        self.farmers = {
            1: {"farmer_id": 1, "name": "Ramesh Kulkarni", "role": "FARMER", "district": "Dharwad"},
            2: {"farmer_id": 2, "name": "Sunita Patil", "role": "FARMER", "district": "Dharwad"},
            99: {"farmer_id": 99, "name": "Dr. A. Rao", "role": "AGRONOMIST", "district": "Dharwad"},
        }
        self.crops = {
            "Cotton": {"ph_min": 6.0, "ph_max": 8.0, "weekly_water_mm": 45.0, "target_moisture": 35.0},
            "Groundnut": {"ph_min": 5.5, "ph_max": 7.0, "weekly_water_mm": 35.0, "target_moisture": 30.0},
            "Chickpea": {"ph_min": 6.0, "ph_max": 7.8, "weekly_water_mm": 25.0, "target_moisture": 26.0},
        }
        self.fields = {
            101: {
                "field_id": 101,
                "farmer_id": 1,
                "area_acres": 4.5,
                "soil_type": "Black Cotton",
                "soil_ph": 7.2,
                "soil_moisture_pct": 28.5,
                "nitrogen_kg_ha": 210.0,
            },
            102: {
                "field_id": 102,
                "farmer_id": 2,
                "area_acres": 3.0,
                "soil_type": "Red Loamy",
                "soil_ph": 6.2,
                "soil_moisture_pct": 19.0,
                "nitrogen_kg_ha": 140.0,
            },
        }
        self.advisories = []

    def insert_field_direct(self, record: dict) -> int:
        if record.get("farmer_id") not in self.farmers:
            raise DatabaseConstraintError("FK violation: farmer_id does not exist")
        if not (0 < record.get("area_acres", 0) <= 5000):
            raise DatabaseConstraintError("CHECK violation: area_acres out of range")
        if not (3.0 <= record.get("soil_ph", -1) <= 10.0):
            raise DatabaseConstraintError("CHECK violation: soil_ph out of range [3.0, 10.0]")
        if not (0 <= record.get("soil_moisture_pct", -1) <= 100):
            raise DatabaseConstraintError("CHECK violation: soil_moisture_pct out of range [0, 100]")

        new_id = max(self.fields.keys(), default=100) + 1
        self.fields[new_id] = dict(record, field_id=new_id)
        return new_id


def compute_advisory(field: dict, crop_name: str, rainfall_mm: float = 0.0) -> dict:
    crops_catalog = {
        "Cotton": {"ph_min": 6.0, "ph_max": 8.0, "weekly_water_mm": 45.0, "target_moisture": 35.0},
        "Groundnut": {"ph_min": 5.5, "ph_max": 7.0, "weekly_water_mm": 35.0, "target_moisture": 30.0},
        "Chickpea": {"ph_min": 6.0, "ph_max": 7.8, "weekly_water_mm": 25.0, "target_moisture": 26.0},
    }
    if crop_name not in crops_catalog:
        raise ValidationError(f"Unsupported crop: {crop_name}")
    crop = crops_catalog[crop_name]

    ph_compatible = crop["ph_min"] <= field["soil_ph"] <= crop["ph_max"]
    moisture_deficit = max(0.0, crop["target_moisture"] - field["soil_moisture_pct"])
    base_irrigation = max(0.0, (crop["weekly_water_mm"] / 7.0) * 2.0 - rainfall_mm)
    irrigation_mm = round(base_irrigation + (moisture_deficit * 0.4), 2)

    if field["nitrogen_kg_ha"] < 160.0:
        fertilizer = "Apply Urea top-dressing (45 kg/ha) + balanced NPK"
    else:
        fertilizer = "Maintain baseline micronutrient spray; no excess Nitrogen needed"

    if not ph_compatible or moisture_deficit > 12.0:
        risk = "HIGH"
    elif moisture_deficit > 5.0:
        risk = "MODERATE"
    else:
        risk = "LOW"

    return {
        "field_id": field["field_id"],
        "crop_name": crop_name,
        "ph_compatible": ph_compatible,
        "irrigation_mm": irrigation_mm,
        "fertilizer_recommendation": fertilizer,
        "risk_level": risk,
    }


def generate_advisory_endpoint(db: MockAgroAdviseDB, actor_id: int, field_id: int, crop_name: str, rainfall_mm: float = 0.0) -> dict:
    actor = db.farmers.get(actor_id)
    if not actor:
        raise UnauthorizedRoleError("Unknown user")
    if field_id not in db.fields:
        raise ValidationError("Field not found")

    field = db.fields[field_id]
    if actor["role"] == "FARMER" and field["farmer_id"] != actor_id:
        raise UnauthorizedRoleError("Farmer cannot generate advisory for another farmer's field")
    if actor["role"] not in ("FARMER", "AGRONOMIST", "ADMIN"):
        raise UnauthorizedRoleError("Insufficient role privileges")

    if not (3.0 <= field["soil_ph"] <= 10.0) or not (0 <= field["soil_moisture_pct"] <= 100):
        raise DatabaseConstraintError("Corrupted or out-of-bounds field state detected on server")

    result = compute_advisory(field, crop_name, rainfall_mm=rainfall_mm)
    db.advisories.append(result)
    return result


class TestAgroAdviseIntegration(unittest.TestCase):
    def setUp(self):
        self.db = MockAgroAdviseDB()

    def test_tc01_db_rejects_negative_area_bypassing_form(self):
        with self.assertRaises(DatabaseConstraintError):
            self.db.insert_field_direct({
                "farmer_id": 1,
                "field_label": "Invalid Plot",
                "area_acres": -2.5,
                "soil_type": "Black Cotton",
                "soil_ph": 7.0,
                "soil_moisture_pct": 30.0,
                "nitrogen_kg_ha": 180.0,
            })

    def test_tc02_db_rejects_invalid_ph_and_missing_farmer(self):
        with self.assertRaises(DatabaseConstraintError):
            self.db.insert_field_direct({
                "farmer_id": 1,
                "field_label": "Acidic Extreme",
                "area_acres": 2.0,
                "soil_type": "Red Loamy",
                "soil_ph": 14.5,
                "soil_moisture_pct": 25.0,
                "nitrogen_kg_ha": 150.0,
            })

        with self.assertRaises(DatabaseConstraintError):
            self.db.insert_field_direct({
                "farmer_id": 9999,
                "field_label": "Orphan Plot",
                "area_acres": 2.0,
                "soil_type": "Red Loamy",
                "soil_ph": 6.5,
                "soil_moisture_pct": 25.0,
                "nitrogen_kg_ha": 150.0,
            })

    def test_tc03_e2e_advisory_low_moisture_and_low_nitrogen(self):
        advisory = generate_advisory_endpoint(
            db=self.db,
            actor_id=2,
            field_id=102,
            crop_name="Groundnut",
            rainfall_mm=2.0,
        )
        self.assertEqual(advisory["risk_level"], "HIGH")
        self.assertTrue(advisory["ph_compatible"])
        self.assertGreater(advisory["irrigation_mm"], 10.0)
        self.assertIn("Urea", advisory["fertilizer_recommendation"])
        self.assertEqual(len(self.db.advisories), 1)

    def test_tc04_server_blocks_unauthorized_farmer_access(self):
        with self.assertRaises(UnauthorizedRoleError):
            generate_advisory_endpoint(
                db=self.db,
                actor_id=1,
                field_id=102,
                crop_name="Groundnut",
            )

    def test_tc05_agronomist_allowed_and_server_catches_corrupt_state(self):
        adv = generate_advisory_endpoint(
            db=self.db,
            actor_id=99,
            field_id=101,
            crop_name="Cotton",
        )
        self.assertEqual(adv["field_id"], 101)
        self.assertIn(adv["risk_level"], ("LOW", "MODERATE", "HIGH"))

        self.db.fields[101]["soil_moisture_pct"] = 145.0
        with self.assertRaises(DatabaseConstraintError):
            generate_advisory_endpoint(
                db=self.db,
                actor_id=99,
                field_id=101,
                crop_name="Cotton",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
