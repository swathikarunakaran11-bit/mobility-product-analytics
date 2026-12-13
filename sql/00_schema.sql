-- Schema for CartPulse E-Commerce Product Analytics Database

CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    signup_date TEXT NOT NULL,
    country TEXT NOT NULL,
    platform TEXT NOT NULL,
    channel TEXT NOT NULL,
    age_group TEXT NOT NULL,
    experiment_group TEXT NOT NULL CHECK (experiment_group IN ('control', 'treatment'))
);

CREATE TABLE experiments (
    user_id INTEGER PRIMARY KEY,
    experiment_name TEXT NOT NULL,
    variant TEXT NOT NULL CHECK (variant IN ('control', 'treatment')),
    enrolled_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

CREATE TABLE events (
    event_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    event_name TEXT NOT NULL,
    event_timestamp TEXT NOT NULL,
    days_since_signup INTEGER NOT NULL CHECK (days_since_signup >= 0),
    session_id TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    order_timestamp TEXT NOT NULL,
    items_count INTEGER NOT NULL CHECK (items_count > 0),
    order_value_usd REAL NOT NULL CHECK (order_value_usd > 0),
    payment_method TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

CREATE INDEX idx_events_user_id ON events (user_id);
CREATE INDEX idx_events_name ON events (event_name);
CREATE INDEX idx_events_day ON events (days_since_signup);
CREATE INDEX idx_orders_user_id ON orders (user_id);
CREATE INDEX idx_users_channel_platform ON users (channel, platform);
