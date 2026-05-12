#!/bin/bash
set -e

echo "Loading CRM seed data..."

psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<EOF
COPY customers(
    client_id,
    customer_name,
    customer_age,
    amputation_type,
    prosthesis_id,
    prosthesis_type,
    purchase_date,
    last_training_date
)
FROM '/seed/crm_data.csv'
DELIMITER ','
CSV HEADER;
EOF

echo "CRM seed completed."