-- AgroAdvise v4 Database Schema, Constraints & Sample Seed Data
-- Engine 1: Data & Integrity (DBMS)

DROP TABLE IF EXISTS advisories;
DROP TABLE IF EXISTS crop_cycles;
DROP TABLE IF EXISTS fields;
DROP TABLE IF EXISTS crops;
DROP TABLE IF EXISTS farmers;

CREATE TABLE farmers (
    farmer_id SERIAL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL CHECK (LENGTH(TRIM(full_name)) >= 2),
    phone_number VARCHAR(20) NOT NULL UNIQUE CHECK (phone_number ~ '^[0-9+\- ]{8,20}$'),
    village VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL DEFAULT 'Dharwad',
    state VARCHAR(100) NOT NULL DEFAULT 'Karnataka',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE crops (
    crop_id SERIAL PRIMARY KEY,
    crop_name VARCHAR(80) NOT NULL UNIQUE,
    season VARCHAR(30) NOT NULL CHECK (season IN ('Kharif', 'Rabi', 'Zaid', 'Annual')),
    optimal_soil_ph_min NUMERIC(3,1) NOT NULL CHECK (optimal_soil_ph_min BETWEEN 3.5 AND 9.5),
    optimal_soil_ph_max NUMERIC(3,1) NOT NULL CHECK (optimal_soil_ph_max BETWEEN 3.5 AND 9.5),
    water_need_mm_per_week NUMERIC(6,2) NOT NULL CHECK (water_need_mm_per_week > 0),
    growth_duration_days INT NOT NULL CHECK (growth_duration_days BETWEEN 30 AND 365),
    CONSTRAINT chk_ph_range CHECK (optimal_soil_ph_min <= optimal_soil_ph_max)
);

CREATE TABLE fields (
    field_id SERIAL PRIMARY KEY,
    farmer_id INT NOT NULL REFERENCES farmers(farmer_id) ON DELETE CASCADE,
    field_label VARCHAR(80) NOT NULL,
    area_acres NUMERIC(8,2) NOT NULL CHECK (area_acres > 0 AND area_acres <= 5000),
    soil_type VARCHAR(50) NOT NULL CHECK (soil_type IN ('Black Cotton', 'Red Loamy', 'Laterite', 'Alluvial', 'Sandy Loam')),
    soil_ph NUMERIC(3,1) NOT NULL CHECK (soil_ph BETWEEN 3.0 AND 10.0),
    soil_moisture_pct NUMERIC(5,2) NOT NULL CHECK (soil_moisture_pct BETWEEN 0 AND 100),
    nitrogen_kg_ha NUMERIC(6,2) NOT NULL CHECK (nitrogen_kg_ha >= 0),
    phosphorus_kg_ha NUMERIC(6,2) NOT NULL CHECK (phosphorus_kg_ha >= 0),
    potassium_kg_ha NUMERIC(6,2) NOT NULL CHECK (potassium_kg_ha >= 0),
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (farmer_id, field_label)
);

CREATE TABLE crop_cycles (
    cycle_id SERIAL PRIMARY KEY,
    field_id INT NOT NULL REFERENCES fields(field_id) ON DELETE CASCADE,
    crop_id INT NOT NULL REFERENCES crops(crop_id) ON DELETE RESTRICT,
    sowing_date DATE NOT NULL,
    expected_harvest_date DATE NOT NULL,
    status VARCHAR(25) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('PLANNED', 'ACTIVE', 'HARVESTED', 'CANCELLED')),
    CONSTRAINT chk_harvest_after_sowing CHECK (expected_harvest_date > sowing_date)
);

CREATE TABLE advisories (
    advisory_id SERIAL PRIMARY KEY,
    cycle_id INT NOT NULL REFERENCES crop_cycles(cycle_id) ON DELETE CASCADE,
    generated_on DATE NOT NULL DEFAULT CURRENT_DATE,
    irrigation_mm NUMERIC(6,2) NOT NULL CHECK (irrigation_mm >= 0),
    fertilizer_recommendation TEXT NOT NULL CHECK (LENGTH(TRIM(fertilizer_recommendation)) > 0),
    risk_level VARCHAR(20) NOT NULL CHECK (risk_level IN ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')),
    advisory_notes TEXT NOT NULL
);

-- Seed Data: Farmers
INSERT INTO farmers (full_name, phone_number, village, district, state) VALUES
('Ramesh Kulkarni', '+91-9845011221', 'Amargol', 'Dharwad', 'Karnataka'),
('Sunita Patil', '+91-9845011222', 'Kalghatgi', 'Dharwad', 'Karnataka'),
('Vikram Desai', '+91-9845011223', 'Annigeri', 'Dharwad', 'Karnataka'),
('Kavita Hegde', '+91-9845011224', 'Navalgund', 'Dharwad', 'Karnataka');

-- Seed Data: Crops
INSERT INTO crops (crop_name, season, optimal_soil_ph_min, optimal_soil_ph_max, water_need_mm_per_week, growth_duration_days) VALUES
('Cotton', 'Kharif', 6.0, 8.0, 45.00, 165),
('Soybean', 'Kharif', 6.0, 7.5, 38.50, 105),
('Maize', 'Kharif', 5.8, 7.2, 42.00, 110),
('Chickpea (Bengal Gram)', 'Rabi', 6.0, 7.8, 25.00, 100),
('Groundnut', 'Kharif', 5.5, 7.0, 35.00, 115);

-- Seed Data: Fields
INSERT INTO fields (farmer_id, field_label, area_acres, soil_type, soil_ph, soil_moisture_pct, nitrogen_kg_ha, phosphorus_kg_ha, potassium_kg_ha) VALUES
(1, 'North Black Plot', 4.50, 'Black Cotton', 7.2, 28.50, 210.00, 24.00, 185.00),
(1, 'Canal Side Plot', 2.25, 'Red Loamy', 6.5, 42.00, 175.00, 19.50, 150.00),
(2, 'Hilltop Red Block', 3.00, 'Red Loamy', 6.2, 19.00, 140.00, 15.00, 130.00),
(3, 'Deep Regur Parcel', 6.00, 'Black Cotton', 7.6, 34.00, 230.00, 28.00, 210.00),
(4, 'East bund Field', 3.75, 'Alluvial', 6.8, 31.50, 195.00, 22.00, 170.00);

-- Seed Data: Crop Cycles
INSERT INTO crop_cycles (field_id, crop_id, sowing_date, expected_harvest_date, status) VALUES
(1, 1, '2026-06-18', '2026-11-30', 'ACTIVE'),
(2, 3, '2026-06-25', '2026-10-13', 'HARVESTED'),
(3, 5, '2026-07-02', '2026-10-25', 'ACTIVE'),
(4, 2, '2026-06-20', '2026-10-03', 'HARVESTED'),
(5, 4, '2026-10-28', '2027-02-05', 'ACTIVE');

-- Seed Data: Advisories
INSERT INTO advisories (cycle_id, generated_on, irrigation_mm, fertilizer_recommendation, risk_level, advisory_notes) VALUES
(1, '2026-11-10', 16.50, 'Apply foliar Potassium Nitrate (13:0:45) at 1.5% concentration', 'MODERATE', 'Boll development stage; soil moisture slightly below target.'),
(3, '2026-10-15', 22.00, 'Apply Gypsum 150 kg/ha and top-dress NPK 19:19:19', 'HIGH', 'Pod filling phase; low moisture detected in Red Loamy soil.'),
(5, '2026-11-18', 10.00, 'Ensure rhizobium inoculation check; avoid excess nitrogen', 'LOW', 'Early vegetative stage under Rabi conditions; healthy pH.');
