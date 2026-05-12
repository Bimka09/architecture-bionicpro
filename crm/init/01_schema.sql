CREATE TABLE IF NOT EXISTS customers (
    id BIGSERIAL PRIMARY KEY,
    client_id TEXT,
    customer_name TEXT,
    customer_age INT,
    amputation_type TEXT,
    prosthesis_id INT,
    prosthesis_type TEXT,
    purchase_date DATE,
    last_training_date DATE
);