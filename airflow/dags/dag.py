import os
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow_clickhouse_plugin.operators.clickhouse import ClickHouseOperator
from datetime import datetime
import csv
import pandas as pd

default_args = {
    'owner': 'airflow',
    'start_date': datetime(2026, 5, 1),
}

def generate_crm_insert_queries():
    """Генерация одного SQL-запроса с множественными VALUES для ClickHouse"""
    CSV_FILE_PATH = os.getenv(
    "CRM_CSV_PATH",
    "/opt/airflow/sample_files/crm_data.csv"
)
    
    with open(CSV_FILE_PATH, 'r', encoding='utf-8') as csvfile:
        csvreader = csv.reader(csvfile)
        is_header = True
        values = []
        for row in csvreader:
            if is_header:
                is_header = False
                continue
            last_training_date = f"'{row[7]}'" if row[7] else 'NULL'
            values.append(
                    f"('{row[0]}', '{row[1]}', {row[2]}, '{row[3]}', '{row[4]}', "
                    f"'{row[5]}', '{row[6]}', {last_training_date})"
                )
    
    sql = f"""
    INSERT INTO bionicpro.crm_customers (
        client_id, customer_name, customer_age, amputation_type, 
        prosthesis_id, prosthesis_type, purchase_date, last_training_date
    ) VALUES
    {', '.join(values)};
    """
    
    with open('./dags/sql/crm_insert_queries.sql', 'w') as f:
        f.write(sql)


def generate_telemetry_insert_queries():
    """Генерация одного SQL-запроса с множественными VALUES для данных телеметрии в ClickHouse"""
    CSV_FILE_PATH = os.getenv(
    "TELEMETRY_CSV_PATH",
    "/opt/airflow/sample_files/telemetry_data.csv"
)

    with open(CSV_FILE_PATH, 'r', encoding='utf-8') as csvfile:
        csvreader = csv.reader(csvfile)
        is_header = True
        values = []

        for row in csvreader:
            if is_header:
                is_header = False
                continue

            # Экранируем одинарные кавычки
            movement_type = row[2].replace("'", "''")
            actuator_status = row[6].replace("'", "''")
            sensor_status = row[7].replace("'", "''")
            battery_status = row[8].replace("'", "''")
            error_codes = row[9].replace("'", "''")

            # Добавляем строку в VALUES
            values.append(
                f"({row[0]}, '{row[1]}', '{movement_type}', {row[3]}, {row[4]}, {row[5]}, "
                f"'{actuator_status}', '{sensor_status}', '{battery_status}', '{error_codes}')"
            )

    # Формируем единый INSERT-запрос
    sql = f"""
    INSERT INTO bionicpro.telemetry_data (
        prosthesis_id, event_timestamp, movement_type, response_time_ms,
        battery_level, signal_quality, actuator_status, sensor_status,
        battery_status, error_codes
    ) VALUES
    {', '.join(values)};
    """

    # Сохраняем в файл
    with open('./dags/sql/telemetry_insert_queries.sql', 'w') as f:
        f.write(sql)


def generate_dashboard_queries():
    """Генерация одного SQL-запроса с множественными VALUES для витрины analytics_dashboard"""
    crm_df = pd.read_csv('sample_files/crm_data.csv')
    telemetry_df = pd.read_csv('sample_files/telemetry_data.csv')

    telemetry_df['event_timestamp'] = pd.to_datetime(telemetry_df['event_timestamp'])
    telemetry_df['event_date'] = telemetry_df['event_timestamp'].dt.date

    telemetry_agg = telemetry_df.groupby(['prosthesis_id', 'event_date']).agg({
        'response_time_ms': ['count', 'mean', 'max', 'min'],
        'battery_level': 'mean',
        'signal_quality': 'mean',
        'actuator_status': lambda x: (x == 'error').sum(),
        'sensor_status': lambda x: (x == 'error').sum(),
        'battery_status': lambda x: (x == 'error').sum()
    }).reset_index()

    telemetry_agg.columns = [
        'prosthesis_id', 'event_date', 'total_movements',
        'avg_response_time', 'max_response_time', 'min_response_time',
        'battery_avg_level', 'signal_quality_avg',
        'actuator_issues', 'sensor_issues', 'battery_issues'
    ]

    merged_df = pd.merge(telemetry_agg, crm_df, on='prosthesis_id', how='inner')

    values = []
    for _, row in merged_df.iterrows():
        # экранируем текстовые поля заранее
        customer_name = row['customer_name'].replace("'", "''")
        amputation_type = row['amputation_type'].replace("'", "''")
        prosthesis_type = row['prosthesis_type'].replace("'", "''")

        last_training_date = (
            f"'{row['last_training_date']}'" if pd.notna(row['last_training_date']) else 'NULL'
        )

        values.append(
            f"('{row['client_id']}', {row['prosthesis_id']}, '{row['event_date']}', now(), "
            f"'{customer_name}', {row['customer_age']}, "
            f"'{amputation_type}', '{prosthesis_type}', "
            f"'{row['purchase_date']}', {last_training_date}, "
            f"{row['total_movements']}, {float(row['avg_response_time'] or 0):.2f}, "
            f"{float(row['max_response_time'] or 0):.2f}, {float(row['min_response_time'] or 0):.2f}, "
            f"{float(row['battery_avg_level'] or 0):.2f}, {float(row['signal_quality_avg'] or 0):.2f}, "
            f"{row['actuator_issues']}, {row['sensor_issues']}, {row['battery_issues']}, now())"
        )

    sql = f"""
    INSERT INTO bionicpro.analytics_dashboard (
        client_id, prosthesis_id, event_date, event_time,
        customer_name, customer_age, amputation_type, prosthesis_type,
        purchase_date, last_training_date, total_movements,
        avg_response_time, max_response_time, min_response_time,
        battery_avg_level, signal_quality_avg, actuator_issues,
        sensor_issues, battery_issues, created_at
    ) VALUES
    {', '.join(values)};
    """

    with open('dags/sql/dashboard_insert_queries.sql', 'w') as f:
        f.write(sql)


with DAG('bionic_pro_etl_dag',
         default_args=default_args,
         schedule_interval='0 2 * * *',
         catchup=False,
         max_active_runs=2) as dag:
    
    create_database = ClickHouseOperator(
        task_id='create_database',
        clickhouse_conn_id='clickhouse_olap',
        sql="CREATE DATABASE IF NOT EXISTS bionicpro;"
    )

    create_crm_table = ClickHouseOperator(
        task_id='create_crm_table',
        clickhouse_conn_id='clickhouse_olap',
        sql="""
        CREATE TABLE IF NOT EXISTS bionicpro.crm_customers
        (
            client_id String,
            customer_name String,
            customer_age UInt8,
            amputation_type String,
            prosthesis_id UInt64,
            prosthesis_type String,
            purchase_date Date,
            last_training_date Nullable(Date)
        ) ENGINE = MergeTree()
        ORDER BY (client_id, prosthesis_id);
        """
    )

    create_telemetry_table = ClickHouseOperator(
        task_id='create_telemetry_table',
        clickhouse_conn_id='clickhouse_olap',
        sql="""
        CREATE TABLE IF NOT EXISTS bionicpro.telemetry_data
        (
            prosthesis_id UInt64,
            event_timestamp DateTime,
            movement_type String,
            response_time_ms UInt32,
            battery_level UInt8,
            signal_quality Float32,
            actuator_status String,
            sensor_status String,
            battery_status String,
            error_codes String
        ) ENGINE = MergeTree()
        ORDER BY (prosthesis_id, event_timestamp);
        """
    )

    create_dashboard_table = ClickHouseOperator(
        task_id='create_dashboard_table',
        clickhouse_conn_id='clickhouse_olap',
        sql="""
        CREATE TABLE IF NOT EXISTS bionicpro.analytics_dashboard
        (
            client_id String,
            prosthesis_id UInt64,
            event_date Date,
            event_time DateTime,
            customer_name String,
            customer_age UInt8,
            amputation_type String,
            prosthesis_type String,
            purchase_date Date,
            last_training_date Nullable(Date),
            total_movements UInt32,
            avg_response_time Float32,
            max_response_time Float32,
            min_response_time Float32,
            battery_avg_level Float32,
            signal_quality_avg Float32,
            actuator_issues UInt16,
            sensor_issues UInt16,
            battery_issues UInt16,
            created_at DateTime DEFAULT now()
        ) ENGINE = MergeTree()
        PARTITION BY toYYYYMM(event_date)
        ORDER BY (client_id, prosthesis_id, event_date, event_time);
        """
    )

    generate_crm_queries = PythonOperator(
        task_id='generate_crm_queries',
        python_callable=generate_crm_insert_queries
    )

    generate_telemetry_queries = PythonOperator(
        task_id='generate_telemetry_queries',
        python_callable=generate_telemetry_insert_queries
    )

    generate_dashboard_queries_task = PythonOperator(
        task_id='generate_dashboard_queries',
        python_callable=generate_dashboard_queries
    )

    load_crm_data = ClickHouseOperator(
        task_id='load_crm_data',
        clickhouse_conn_id='clickhouse_olap',
        sql='sql/crm_insert_queries.sql'    
    )

    load_telemetry_data = ClickHouseOperator(
        task_id='load_telemetry_data',
        clickhouse_conn_id='clickhouse_olap',
        sql='sql/telemetry_insert_queries.sql'
    )

    load_dashboard_data = ClickHouseOperator(
        task_id='load_dashboard_data',
        clickhouse_conn_id='clickhouse_olap',
        sql='sql/dashboard_insert_queries.sql'
    )

    # Порядок выполнения
    create_database >> [create_crm_table, create_telemetry_table, create_dashboard_table]
    create_crm_table >> generate_crm_queries >> load_crm_data
    create_telemetry_table >> generate_telemetry_queries >> load_telemetry_data  
    create_dashboard_table >> generate_dashboard_queries_task
    [load_crm_data, load_telemetry_data] >> generate_dashboard_queries_task >> load_dashboard_data