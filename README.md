# Задания

## Задание 1. Повышение безопасности системы

### Задача 1. Доработка диаграммы C4 для управления учётными данными пользователя

[Диаграмма C4](./Task1/BionicPRO_C4_model-to-be.drawio.xml)

### Задача 2. Улучшить безопасность существующего приложения, заменив Code Grant на PKCE

[Модифицированный App.tsx](./frontend/src/App.tsx.with_keycloak)
[Модифицированный realm-import](./keycloak/realm-export_1.2.json)

### Задача 3. Обеспечьте безопасное получение и хранение access-и refresh-токенов

Добавлен бекнд bionicpro-auth. Возвращает только sessionId.
[Модифицированный realm-import](./keycloak/realm-export_1.3.json)

### Задача 4. Добавить LDAP для возможности получения данных о пользователях представительства BionicPRO в другой стране

OpenLDAP подключен
[LDAP User Federation](./Task1/ldap_user_federation.png)
[LDAP Mapper](./Task1/ldap_mapper.png)
[LDAP Login success](./Task1/ldap_login_success.png)

### Задача 5. Настройка MFA

OTP сделан обязательным:

[OTP сделан обязательным](./Task1/otp_enable.png)
[OTP enable](./Task1/otp_enable2.png)
[OTP policy](./Task1/otp_policy.png)

### Задача 6. Добавить OAuth 2.0 от Яндекс ID

[Yandex в Keycloak](./Task1/yandex_oidc.png)

## Задание 2. Разработка сервиса отчётов

### Задача 1. Архитектура решения для подготовки и получения отчётов

Архитектура взаимодействия представлена на [диаграмме](./Task2/BionicPRO_C4_model-to-be.drawio.xml)

### Задача 2. Airflow DAG и запуск по расписанию

Файлы для реализации ETL на Apache Airflow размещены в `/airflow`.
[Архитектура](./Task2/BionicPRO_C4_model-to-be.drawio.xml)
[Расписание и запуска](./Task2/dag_shedule_and_run.png)

## Задание 3. Снижение нагрузки на базу данных

Добавлен файл конфигурации Nginx с настройками reverse proxy: [nginx-cdn.conf](nginx/nginx-cdn.conf)
Модифицирован код фронтенда и бекенда, чтобы вместо json отдавался url на [cdn](./Task3/CDN.png).

## Задание 4. Повышение оперативности и стабильности работы CRM

Файл конфигурации debezium-connector захвата данных из БД
CRM: [debezium-connector.json](/debezium/debezium-connector.json)

Скрипты приёма данных через механизм KafkaEngine и код создания MaterializedView для витрины в Clickhouse размещены в папке `clickhouse`.

[Топик](/Task4/kafka_topic.png)
[Обновления в ClickHouse](/Task4/kafkaengine_clickhouse.png)