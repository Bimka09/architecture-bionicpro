CREATE MATERIALIZED VIEW bionicpro_olap.crm_customers_mv
TO bionicpro_olap.crm_customers_olap
AS
SELECT
    JSONExtractUInt(payload, 'payload', 'after', 'id') AS id,
    JSONExtractString(payload, 'payload', 'after', 'client_id') AS client_id,
    JSONExtractString(payload, 'payload', 'after', 'customer_name') AS customer_name,
    JSONExtractUInt(payload, 'payload', 'after', 'customer_age') AS customer_age,
    JSONExtractString(payload, 'payload', 'after', 'amputation_type') AS amputation_type,
    JSONExtractUInt(payload, 'payload', 'after', 'prosthesis_id') AS prosthesis_id,
    JSONExtractString(payload, 'payload', 'after', 'prosthesis_type') AS prosthesis_type,
    toDate(JSONExtractInt(payload, 'payload', 'after', 'purchase_date')) AS purchase_date,
    toDate(JSONExtractInt(payload, 'payload', 'after', 'last_training_date')) AS last_training_date
FROM bionicpro_olap.crm_kafka_customers;