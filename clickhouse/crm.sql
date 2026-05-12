CREATE TABLE bionicpro_olap.crm_customers_olap
(
    id UInt64,
    client_id String,
    customer_name String,
    customer_age UInt8,
    amputation_type String,
    prosthesis_id UInt64,
    prosthesis_type String,
    purchase_date Date,
    last_training_date Date
)
ENGINE = MergeTree
ORDER BY (client_id, id);