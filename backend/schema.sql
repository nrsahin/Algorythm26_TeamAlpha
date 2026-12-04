-- XYZ Mandi PostgreSQL schema (Aiven compatible)
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(160) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('farmer', 'trader', 'admin')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crops (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS mandis (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) UNIQUE NOT NULL,
    district VARCHAR(80) NOT NULL,
    distance_km INTEGER NOT NULL DEFAULT 25
);

CREATE TABLE IF NOT EXISTS prices (
    id SERIAL PRIMARY KEY,
    crop_id INTEGER NOT NULL REFERENCES crops(id) ON DELETE CASCADE,
    mandi_id INTEGER NOT NULL REFERENCES mandis(id) ON DELETE CASCADE,
    price_date DATE NOT NULL,
    min_price INTEGER NOT NULL,
    modal_price INTEGER NOT NULL,
    max_price INTEGER NOT NULL,
    UNIQUE (crop_id, mandi_id, price_date)
);
CREATE INDEX IF NOT EXISTS idx_prices_date ON prices (price_date);

CREATE TABLE IF NOT EXISTS price_alerts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    crop_id INTEGER NOT NULL REFERENCES crops(id) ON DELETE CASCADE,
    mandi_id INTEGER REFERENCES mandis(id) ON DELETE CASCADE,
    target_price INTEGER NOT NULL CHECK (target_price > 0),
    condition VARCHAR(10) NOT NULL DEFAULT 'above',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
