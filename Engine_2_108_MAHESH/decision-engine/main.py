from fastapi import FastAPI
from pydantic import BaseModel, Field
from crop_rules import CROP_RULES
from disease_rules import DISEASE_RULES

app = FastAPI(
    title="AgroAdvise Decision Engine (v4_pro)",
    description="60-day weather crop scoring, nutrient recommendation, and disease detection service",
    version="4.1-pro"
)


class FarmInput(BaseModel):
    location: str
    soilType: str
    water: str
    season: str
    ph: float | None = Field(default=None, ge=0, le=14)
    nitrogen: float | None = Field(default=None, ge=0)
    phosphorus: float | None = Field(default=None, ge=0)
    potassium: float | None = Field(default=None, ge=0)
    temperature: float | None = None
    rainfallNext7Days: float | None = Field(default=None, ge=0)
    rainfallNext60Days: float | None = Field(default=None, ge=0)
    avgTempNext60Days: float | None = None


class DiseaseInput(BaseModel):
    crop: str = "General"
    symptomNotes: str = ""
    imageName: str | None = None
    humidity: float | None = None
    temperature: float | None = None


class NutrientInput(BaseModel):
    crop: str = "Jowar"
    soilType: str = "Black"
    areaAcres: float = Field(default=1.0, gt=0)
    ph: float | None = Field(default=6.8, ge=0, le=14)
    nitrogen: float | None = Field(default=45.0, ge=0)
    phosphorus: float | None = Field(default=22.0, ge=0)
    potassium: float | None = Field(default=28.0, ge=0)


def normalize(value: str | None) -> str:
    return (value or "").strip().lower()


def normalize_season(value: str) -> str:
    season = normalize(value)
    aliases = {"monsoon": "kharif", "mansoon": "kharif", "rainy": "kharif", "winter": "rabi"}
    return aliases.get(season, season)


def calculate_crop_score(crop_name: str, rules: dict, farm: FarmInput) -> dict:
    weights = rules["weights"]
    score = 0
    used_weight = 0
    reasons = []
    factors = {}

    soil = normalize(farm.soilType)
    soil_aliases = {
        "black soil": "black",
        "red soil": "red",
        "sandy soil": "sandy",
        "loamy soil": "loamy",
        "clay soil": "clay",
        "alluvial soil": "alluvial",
    }
    soil = soil_aliases.get(soil, soil)

    if soil not in ["", "unknown", "i don't know"]:
        soil_match = soil in rules["soils"]
        soil_score = 100 if soil_match else 0
        score += soil_score * weights["soil"]
        used_weight += weights["soil"]
        factors["soil"] = soil_score
        reasons.append(
            f"Soil is {'suitable' if soil_match else 'not preferred'} for {rules['display_name']}."
        )
    else:
        factors["soil"] = None

    water = normalize(farm.water)
    water_aliases = {"moderate": "medium", "limited": "low", "abundant": "high", "rain-fed": "low"}
    water = water_aliases.get(water, water)
    water_match = water in rules["water"]
    water_score = 100 if water_match else 0
    score += water_score * weights["water"]
    used_weight += weights["water"]
    factors["water"] = water_score
    reasons.append(f"Water availability is {'suitable' if water_match else 'not preferred'}.")

    season = normalize_season(farm.season)
    season_match = season in rules["seasons"]
    season_score = 100 if season_match else 0
    score += season_score * weights["season"]
    used_weight += weights["season"]
    factors["season"] = season_score
    reasons.append(f"{season.title()} season is {'suitable' if season_match else 'not preferred'}.")

    if farm.ph is not None:
        min_ph, max_ph = rules["ph_range"]
        ph_match = min_ph <= farm.ph <= max_ph
        ph_score = 100 if ph_match else 0
        score += ph_score * weights["ph"]
        used_weight += weights["ph"]
        factors["ph"] = ph_score
        reasons.append(
            f"Soil pH ({farm.ph}) is {'within' if ph_match else 'outside'} the preferred range ({min_ph}-{max_ph})."
        )
    else:
        factors["ph"] = None

    # 2-Month (60-day) weather suitability check
    eval_temp = farm.avgTempNext60Days if farm.avgTempNext60Days is not None else farm.temperature
    if eval_temp is not None:
        min_temp, max_temp = rules["temperature_range"]
        temp_match = min_temp <= eval_temp <= max_temp
        weather_score = 100 if temp_match else 40

        if farm.rainfallNext60Days is not None:
            min_r, max_r = rules["rain_60d_range"]
            if min_r <= farm.rainfallNext60Days <= max_r:
                weather_score = min(100, weather_score)
                reasons.append(
                    f"60-day projected rainfall ({farm.rainfallNext60Days} mm) fits {rules['display_name']} ({min_r}-{max_r} mm)."
                )
            else:
                weather_score = max(25, weather_score - 35)
                reasons.append(
                    f"60-day projected rainfall ({farm.rainfallNext60Days} mm) is outside optimal range ({min_r}-{max_r} mm)."
                )

        score += weather_score * weights["weather"]
        used_weight += weights["weather"]
        factors["weather"] = weather_score
        reasons.append(
            f"2-month mean temperature ({eval_temp}°C) is {'within' if temp_match else 'outside'} preferred range ({min_temp}-{max_temp}°C)."
        )
    else:
        factors["weather"] = None

    final_score = round(score / used_weight) if used_weight else 0
    if final_score >= 80:
        suitability = "High"
    elif final_score >= 60:
        suitability = "Moderate"
    elif final_score >= 40:
        suitability = "Low"
    else:
        suitability = "Poor"

    return {
        "crop": crop_name,
        "displayName": rules["display_name"],
        "score": final_score,
        "suitability": suitability,
        "factors": factors,
        "reasons": reasons,
    }


@app.get("/")
def home():
    return {"message": "AgroAdvise Decision Engine v4_pro is running", "status": "success"}


@app.get("/health")
def health():
    return {"status": "healthy", "weatherHorizonDays": 60, "cropsSupported": len(CROP_RULES)}


@app.post("/recommend")
def recommend_crops(farm: FarmInput):
    results = [calculate_crop_score(crop_name, rules, farm) for crop_name, rules in CROP_RULES.items()]
    results.sort(key=lambda crop: crop["score"], reverse=True)

    return {
        "success": True,
        "location": farm.location,
        "method": "Rule-based suitability scoring with 60-day weather horizon (v4_pro)",
        "weatherIncluded": (farm.avgTempNext60Days is not None or farm.temperature is not None),
        "weather": {
            "temperature": farm.temperature,
            "avgTempNext60Days": farm.avgTempNext60Days,
            "rainfallNext7Days": farm.rainfallNext7Days,
            "rainfallNext60Days": farm.rainfallNext60Days,
        },
        "recommendations": results,
        "bestMatch": results[0] if results else None,
    }


@app.post("/detect-disease")
def detect_disease(payload: DiseaseInput):
    crop_norm = normalize(payload.crop)
    text_norm = f"{normalize(payload.symptomNotes)} {normalize(payload.imageName)}"

    best_rule = None
    best_points = -1

    for rule in DISEASE_RULES:
        points = 0
        if crop_norm and crop_norm in normalize(rule["crop"]):
            points += 6
        for kw in rule["keywords"]:
            if kw in text_norm:
                points += 3
        if points > best_points:
            best_points = points
            best_rule = rule

    if not best_rule:
        best_rule = DISEASE_RULES[0]

    confidence = min(96, max(64, 65 + best_points * 4))
    return {
        "success": True,
        "crop": payload.crop if payload.crop and payload.crop != "General" else best_rule["crop"],
        "diseaseId": best_rule["id"],
        "diseaseName": best_rule["disease_name"],
        "severity": best_rule["severity"],
        "confidence": confidence,
        "symptoms": best_rule["symptoms"],
        "treatment": best_rule["treatment"],
        "prevention": best_rule["prevention"],
    }


@app.post("/nutrients")
def calculate_nutrients(payload: NutrientInput):
    rules = CROP_RULES.get(payload.crop, CROP_RULES["Jowar"])
    ideal = rules["ideal_npk"]
    area_ha = payload.areaAcres * 0.4047

    n_cur = payload.nitrogen if payload.nitrogen is not None else 45.0
    p_cur = payload.phosphorus if payload.phosphorus is not None else 22.0
    k_cur = payload.potassium if payload.potassium is not None else 28.0

    n_def_ha = max(0.0, ideal["n"] - n_cur)
    p_def_ha = max(0.0, ideal["p"] - p_cur)
    k_def_ha = max(0.0, ideal["k"] - k_cur)

    # Convert nutrient deficit to commercial fertilizer kg for farmer's acreage
    dap_kg = round((p_def_ha / 0.46) * area_ha, 1)
    n_from_dap_ha = (p_def_ha / 0.46) * 0.18
    urea_kg = round((max(0.0, n_def_ha - n_from_dap_ha) / 0.46) * area_ha, 1)
    mop_kg = round((k_def_ha / 0.60) * area_ha, 1)
    compost_tons = round(2.0 * payload.areaAcres, 1)

    ph_advice = "Soil pH is balanced for nutrient uptake."
    if payload.ph is not None:
        if payload.ph < 5.8:
            ph_advice = f"Soil is acidic (pH {payload.ph}). Apply Agricultural Lime @ 200-300 kg/acre before sowing."
        elif payload.ph > 7.8:
            ph_advice = f"Soil is alkaline (pH {payload.ph}). Apply Gypsum @ 250 kg/acre and incorporate green manure."

    return {
        "success": True,
        "crop": rules["display_name"],
        "areaAcres": payload.areaAcres,
        "idealNPK_kgPerHa": ideal,
        "deficit_kgPerHa": {"n": round(n_def_ha, 1), "p": round(p_def_ha, 1), "k": round(k_def_ha, 1)},
        "fertilizerPlan_totalKg": {
            "urea_46N": urea_kg,
            "dap_18N_46P": dap_kg,
            "mop_60K": mop_kg,
            "farmyardManure_tons": compost_tons,
        },
        "phAdvisory": ph_advice,
        "splitSchedule": [
            "Basal Dose (At Sowing): 100% DAP + 100% MOP + 50% Urea + Farmyard Manure",
            "Top Dressing 1 (25-30 Days After Sowing): 25% Urea after weeding/inter-cultivation",
            "Top Dressing 2 (45-50 Days After Sowing): Remaining 25% Urea during active vegetative stage"
        ]
    }
