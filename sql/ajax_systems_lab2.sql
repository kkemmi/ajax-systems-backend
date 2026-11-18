-- =====================================================
-- Лабораторна робота №2: БД "Ajax Systems"
-- Скрипт можна запускати багато разів поспіль без помилок
-- MySQL 8.0+
-- =====================================================

CREATE DATABASE IF NOT EXISTS ajax_systems_lab2
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ajax_systems_lab2;

-- =====================================================
-- 1. DROP: спочатку дочірні таблиці, потім батьківські
-- =====================================================
DROP TABLE IF EXISTS system_notifications;
DROP TABLE IF EXISTS notification_settings;
DROP TABLE IF EXISTS device_events;
DROP TABLE IF EXISTS device_settings;
DROP TABLE IF EXISTS devices;
DROP TABLE IF EXISTS zone_access;
DROP TABLE IF EXISTS user_object_access;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS zones;
DROP TABLE IF EXISTS objects;
DROP TABLE IF EXISTS users;

-- =====================================================
-- 2. CREATE TABLE: спочатку батьківські, потім дочірні
-- =====================================================

-- Користувачі
CREATE TABLE users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    email         VARCHAR(100) NOT NULL,
    phone         VARCHAR(20)  NOT NULL,
    first_name    VARCHAR(50)  NOT NULL,
    last_name     VARCHAR(50)  NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT uq_users_phone UNIQUE (phone)
) ENGINE = INNODB;

-- Об'єкти під охороною
CREATE TABLE objects (
    object_id  INT AUTO_INCREMENT PRIMARY KEY,
    owner_id   INT NOT NULL,
    name       VARCHAR(100) NOT NULL,
    address    VARCHAR(200) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_objects_owner_name UNIQUE (owner_id, name)
) ENGINE = INNODB;

-- Зони (групи приміщень)
CREATE TABLE zones (
    zone_id     INT AUTO_INCREMENT PRIMARY KEY,
    object_id   INT NOT NULL,
    name        VARCHAR(100) NOT NULL,
    description VARCHAR(255) NULL,
    CONSTRAINT uq_zones_object_name UNIQUE (object_id, name)
) ENGINE = INNODB;

-- Приміщення: кімнати та коридори
CREATE TABLE rooms (
    room_id      INT AUTO_INCREMENT PRIMARY KEY,
    object_id    INT NOT NULL,
    zone_id      INT NULL,
    room_type    ENUM('room','corridor','technical') NOT NULL DEFAULT 'room',
    name         VARCHAR(100) NOT NULL,
    floor_number TINYINT NOT NULL DEFAULT 1,
    area_m2      DECIMAL(6,2) NULL,
    CONSTRAINT uq_rooms_object_name UNIQUE (object_id, name)
) ENGINE = INNODB;

-- Користувачі, що мають доступ до об'єкта
CREATE TABLE user_object_access (
    access_id  INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    object_id  INT NOT NULL,
    granted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_uoa_user_object UNIQUE (user_id, object_id)
) ENGINE = INNODB;

-- Рівень доступу користувача до конкретної зони
CREATE TABLE zone_access (
    zone_access_id INT AUTO_INCREMENT PRIMARY KEY,
    access_id      INT NOT NULL,
    zone_id        INT NOT NULL,
    access_level   ENUM('guest','user','admin','owner','installer') NOT NULL DEFAULT 'guest',
    CONSTRAINT uq_zone_access UNIQUE (access_id, zone_id)
) ENGINE = INNODB;

-- Підключені датчики
CREATE TABLE devices (
    device_id     INT AUTO_INCREMENT PRIMARY KEY,
    room_id       INT NOT NULL,
    device_type   ENUM('motion','door','fire','leak','glass') NOT NULL,
    serial_number VARCHAR(30) NOT NULL,
    name          VARCHAR(100) NOT NULL,
    status        ENUM('online','offline','tamper') NOT NULL DEFAULT 'online',
    battery_level TINYINT UNSIGNED NULL,
    installed_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_devices_serial UNIQUE (serial_number),
    CONSTRAINT chk_devices_battery CHECK (battery_level IS NULL OR battery_level <= 100)
) ENGINE = INNODB;

-- Налаштування датчиків (ключ-значення)
CREATE TABLE device_settings (
    setting_id    INT AUTO_INCREMENT PRIMARY KEY,
    device_id     INT NOT NULL,
    setting_name  VARCHAR(60) NOT NULL,
    setting_value VARCHAR(50) NOT NULL,
    CONSTRAINT uq_device_settings UNIQUE (device_id, setting_name)
) ENGINE = INNODB;

-- Нотифікації (події) від датчиків
CREATE TABLE device_events (
    event_id    INT AUTO_INCREMENT PRIMARY KEY,
    device_id   INT NOT NULL,
    event_type  ENUM('motion','door_open','fire_alarm','leak','low_battery','tamper','glass_break','connection_lost') NOT NULL,
    occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    details     VARCHAR(255) NULL
) ENGINE = INNODB;

-- Налаштування сповіщень користувача
CREATE TABLE notification_settings (
    setting_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    object_id  INT NOT NULL,
    event_type ENUM('motion','door_open','fire_alarm','leak','low_battery','tamper','glass_break','connection_lost') NOT NULL,
    channel    ENUM('push','sms','email','call') NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_notif_settings UNIQUE (user_id, object_id, event_type, channel)
) ENGINE = INNODB;

-- Сповіщення від системи
CREATE TABLE system_notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    object_id       INT NOT NULL,
    event_id        INT NULL,
    channel         ENUM('push','sms','email','call') NOT NULL,
    title           VARCHAR(100) NOT NULL,
    message         VARCHAR(255) NOT NULL,
    sent_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_read         BOOLEAN NOT NULL DEFAULT FALSE
) ENGINE = INNODB;

-- =====================================================
-- 3. ЗОВНІШНІ КЛЮЧІ (ALTER TABLE)
-- =====================================================
ALTER TABLE objects
    ADD CONSTRAINT FK_objects_users
    FOREIGN KEY (owner_id) REFERENCES users (user_id);

ALTER TABLE zones
    ADD CONSTRAINT FK_zones_objects
    FOREIGN KEY (object_id) REFERENCES objects (object_id) ON DELETE CASCADE;

ALTER TABLE rooms
    ADD CONSTRAINT FK_rooms_objects
    FOREIGN KEY (object_id) REFERENCES objects (object_id) ON DELETE CASCADE,
    ADD CONSTRAINT FK_rooms_zones
    FOREIGN KEY (zone_id) REFERENCES zones (zone_id) ON DELETE SET NULL;

ALTER TABLE user_object_access
    ADD CONSTRAINT FK_uoa_users
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    ADD CONSTRAINT FK_uoa_objects
    FOREIGN KEY (object_id) REFERENCES objects (object_id) ON DELETE CASCADE;

ALTER TABLE zone_access
    ADD CONSTRAINT FK_zone_access_uoa
    FOREIGN KEY (access_id) REFERENCES user_object_access (access_id) ON DELETE CASCADE,
    ADD CONSTRAINT FK_zone_access_zones
    FOREIGN KEY (zone_id) REFERENCES zones (zone_id) ON DELETE CASCADE;

ALTER TABLE devices
    ADD CONSTRAINT FK_devices_rooms
    FOREIGN KEY (room_id) REFERENCES rooms (room_id);

ALTER TABLE device_settings
    ADD CONSTRAINT FK_device_settings_devices
    FOREIGN KEY (device_id) REFERENCES devices (device_id) ON DELETE CASCADE;

ALTER TABLE device_events
    ADD CONSTRAINT FK_device_events_devices
    FOREIGN KEY (device_id) REFERENCES devices (device_id) ON DELETE CASCADE;

ALTER TABLE notification_settings
    ADD CONSTRAINT FK_notif_settings_users
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    ADD CONSTRAINT FK_notif_settings_objects
    FOREIGN KEY (object_id) REFERENCES objects (object_id) ON DELETE CASCADE;

ALTER TABLE system_notifications
    ADD CONSTRAINT FK_sys_notif_users
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    ADD CONSTRAINT FK_sys_notif_objects
    FOREIGN KEY (object_id) REFERENCES objects (object_id) ON DELETE CASCADE,
    ADD CONSTRAINT FK_sys_notif_events
    FOREIGN KEY (event_id) REFERENCES device_events (event_id) ON DELETE SET NULL;

-- =====================================================
-- 4. ДОДАТКОВІ ІНДЕКСИ (за результатами аналізу запитів)
-- =====================================================
-- пошук користувача за прізвищем та іменем
CREATE INDEX idx_users_name ON users (last_name, first_name);
-- вибірка датчиків за статусом (offline / tamper)
CREATE INDEX idx_devices_status ON devices (status);
-- історія подій конкретного датчика за період
CREATE INDEX idx_events_device_time ON device_events (device_id, occurred_at);
-- звіти про події за період по всій системі
CREATE INDEX idx_events_time ON device_events (occurred_at);
-- непрочитані сповіщення користувача за часом
CREATE INDEX idx_sysnotif_user_read ON system_notifications (user_id, is_read, sent_at);

-- =====================================================
-- 5. ЗАПОВНЕННЯ ДАНИМИ (порядок: батьківські -> дочірні)
-- =====================================================

INSERT INTO users (user_id, email, phone, first_name, last_name, password_hash, created_at) VALUES
(1,  'oleh.kovalenko@example.com',    '+380501110001', 'Олег',    'Коваленко', 'hash_1', '2026-09-01 09:01:00'),
(2,  'iryna.melnyk@example.com',      '+380501110002', 'Ірина',   'Мельник',   'hash_2', '2026-09-01 09:02:00'),
(3,  'andrii.shevchenko@example.com', '+380501110003', 'Андрій',  'Шевченко',  'hash_3', '2026-09-01 09:03:00'),
(4,  'maria.bondar@example.com',      '+380501110004', 'Марія',   'Бондар',    'hash_4', '2026-09-01 09:04:00'),
(5,  'taras.kravchuk@example.com',    '+380501110005', 'Тарас',   'Кравчук',   'hash_5', '2026-09-01 09:05:00'),
(6,  'sofiia.lysenko@example.com',    '+380501110006', 'Софія',   'Лисенко',   'hash_6', '2026-09-01 09:06:00'),
(7,  'bohdan.tkachenko@example.com',  '+380501110007', 'Богдан',  'Ткаченко',  'hash_7', '2026-09-01 09:07:00'),
(8,  'olena.moroz@example.com',       '+380501110008', 'Олена',   'Мороз',     'hash_8', '2026-09-01 09:08:00'),
(9,  'viktor.savchenko@example.com',  '+380501110009', 'Віктор',  'Савченко',  'hash_9', '2026-09-01 09:09:00'),
(10, 'natalia.polishchuk@example.com','+380501110010', 'Наталія', 'Поліщук',   'hash_10', '2026-09-01 09:10:00'),
(11, 'dmytro.boyko@example.com',      '+380501110011', 'Дмитро',  'Бойко',     'hash_11', '2026-09-01 09:11:00'),
(12, 'yulia.rudenko@example.com',     '+380501110012', 'Юлія',    'Руденко',   'hash_12', '2026-09-01 09:12:00');

INSERT INTO objects (object_id, owner_id, name, address, created_at) VALUES
(1,  1, 'Квартира',   'м. Львів, вул. Зелена, 10, кв. 5', '2026-09-02 10:01:00'),
(2,  2, 'Офіс',       'м. Львів, пр. Свободи, 22', '2026-09-02 10:02:00'),
(3,  3, 'Склад',      'м. Львів, вул. Промислова, 3', '2026-09-02 10:03:00'),
(4,  1, 'Дача',       'с. Брюховичі, вул. Лісова, 7', '2026-09-02 10:04:00'),
(5,  4, 'Магазин',    'м. Львів, вул. Городоцька, 45', '2026-09-02 10:05:00'),
(6,  5, 'Кафе',       'м. Львів, вул. Руська, 12', '2026-09-02 10:06:00'),
(7,  6, 'Гараж',      'м. Львів, вул. Стрийська, 90', '2026-09-02 10:07:00'),
(8,  7, 'Майстерня',  'м. Львів, вул. Наукова, 18', '2026-09-02 10:08:00'),
(9,  8, 'Будинок',    'м. Винники, вул. Шевченка, 33', '2026-09-02 10:09:00'),
(10, 9, 'Аптека',     'м. Львів, вул. Личаківська, 55', '2026-09-02 10:10:00');

INSERT INTO zones (zone_id, object_id, name, description) VALUES
(1,  1,  'Денна зона',      'Вітальня, кухня, передпокій'),
(2,  1,  'Нічна зона',      'Спальня'),
(3,  2,  'Робоча зона',     'Open space, переговорна, коридор'),
(4,  2,  'Обмежена зона',   'Серверна'),
(5,  3,  'Зона зберігання', 'Склад і коридор завантаження'),
(6,  4,  'Дачний будинок',  'Кімнати дачі'),
(7,  5,  'Торговий зал',    'Торговий зал магазину'),
(8,  5,  'Підсобка',        'Складські приміщення магазину'),
(9,  6,  'Зал кафе',        'Зал для відвідувачів'),
(10, 6,  'Кухня кафе',      'Виробнича зона'),
(11, 7,  'Гаражна зона',    'Бокс і технічна кімната'),
(12, 10, 'Аптечний зал',    'Зал обслуговування');

INSERT INTO rooms (room_id, object_id, zone_id, room_type, name, floor_number, area_m2) VALUES
(1,  1, 1, 'room',      'Вітальня',             1, 24.50),
(2,  1, 1, 'room',      'Кухня',                1, 12.00),
(3,  1, 1, 'corridor',  'Передпокій',           1, 8.00),
(4,  1, 2, 'room',      'Спальня',              1, 16.00),
(5,  2, 3, 'room',      'Open space',           2, 80.00),
(6,  2, 4, 'technical', 'Серверна',             2, 10.00),
(7,  2, 3, 'corridor',  'Коридор 2 поверху',    2, 15.00),
(8,  2, 3, 'room',      'Переговорна',          2, 20.00),
(9,  3, 5, 'room',      'Зал зберігання',       1, 300.00),
(10, 3, 5, 'corridor',  'Коридор завантаження', 1, 30.00),
(11, 4, 6, 'room',      'Вітальня дачі',        1, 30.00),
(12, 5, 7, 'room',      'Торговий зал',         1, 120.00),
(13, 5, 8, 'technical', 'Підсобка',             1, 25.00),
(14, 6, 9, 'room',      'Зал кафе',             1, 70.00),
(15, 6, 10,'room',      'Кухня кафе',           1, 35.00);

INSERT INTO user_object_access (access_id, user_id, object_id, granted_at) VALUES
(1,  1, 1, '2026-09-03 11:01:00'),
(2,  2, 2, '2026-09-03 11:02:00'),
(3,  3, 3, '2026-09-03 11:03:00'),
(4,  4, 1, '2026-09-03 11:04:00'),
(5,  5, 2, '2026-09-03 11:05:00'),
(6,  6, 1, '2026-09-03 11:06:00'),
(7,  1, 4, '2026-09-03 11:07:00'),
(8,  4, 5, '2026-09-03 11:08:00'),
(9,  5, 6, '2026-09-03 11:09:00'),
(10, 7, 5, '2026-09-03 11:10:00'),
(11, 8, 6, '2026-09-03 11:11:00'),
(12, 9, 3, '2026-09-03 11:12:00');

INSERT INTO zone_access (zone_access_id, access_id, zone_id, access_level) VALUES
(1,  1,  1,  'owner'),
(2,  1,  2,  'owner'),
(3,  4,  1,  'admin'),
(4,  4,  2,  'user'),
(5,  6,  1,  'guest'),
(6,  2,  3,  'owner'),
(7,  2,  4,  'owner'),
(8,  5,  3,  'user'),
(9,  3,  5,  'owner'),
(10, 7,  6,  'owner'),
(11, 8,  7,  'owner'),
(12, 8,  8,  'owner'),
(13, 10, 7,  'installer'),
(14, 9,  9,  'owner'),
(15, 11, 10, 'user');

INSERT INTO devices (device_id, room_id, device_type, serial_number, name, status, battery_level, installed_at) VALUES
(1,  1,  'motion', 'AJX-MP-0001', 'Рух у вітальні',            'online',  95, '2026-09-04 12:01:00'),
(2,  3,  'door',   'AJX-DP-0002', 'Вхідні двері',              'online',  88, '2026-09-04 12:02:00'),
(3,  2,  'fire',   'AJX-FP-0003', 'Дим на кухні',              'online',  76, '2026-09-04 12:03:00'),
(4,  2,  'leak',   'AJX-LP-0004', 'Протікання під мийкою',     'online',  91, '2026-09-04 12:04:00'),
(5,  5,  'motion', 'AJX-MP-0005', 'Рух в open space',          'online',  67, '2026-09-04 12:05:00'),
(6,  6,  'door',   'AJX-DP-0006', 'Двері серверної',           'online',  54, '2026-09-04 12:06:00'),
(7,  9,  'glass',  'AJX-GP-0007', 'Скло на складі',            'offline', 12, '2026-09-04 12:07:00'),
(8,  4,  'motion', 'AJX-MP-0008', 'Рух у спальні',             'online',  99, '2026-09-04 12:08:00'),
(9,  12, 'door',   'AJX-DP-0009', 'Вхід до торгового залу',    'online',  82, '2026-09-04 12:09:00'),
(10, 12, 'glass',  'AJX-GP-0010', 'Вітрина магазину',          'online',  73, '2026-09-04 12:10:00'),
(11, 13, 'motion', 'AJX-MP-0011', 'Рух у підсобці',            'tamper',  45, '2026-09-04 12:11:00'),
(12, 14, 'fire',   'AJX-FP-0012', 'Дим у залі кафе',           'online',  89, '2026-09-04 12:12:00'),
(13, 15, 'leak',   'AJX-LP-0013', 'Протікання на кухні кафе',  'online',  64, '2026-09-04 12:13:00'),
(14, 10, 'door',   'AJX-DP-0014', 'Ворота розвантаження',      'online',  58, '2026-09-04 12:14:00'),
(15, 11, 'motion', 'AJX-MP-0015', 'Рух на дачі',               'offline', 8, '2026-09-04 12:15:00');

INSERT INTO device_settings (setting_id, device_id, setting_name, setting_value) VALUES
(1,  1,  'sensitivity',                 'high'),
(2,  1,  'pet_immunity',                'true'),
(3,  2,  'reed_switch_enabled',         'true'),
(4,  2,  'entry_delay_sec',             '30'),
(5,  3,  'temperature_alarm_threshold', '57'),
(6,  4,  'siren_on_leak',               'true'),
(7,  5,  'sensitivity',                 'medium'),
(8,  7,  'glass_break_sensitivity',     'low'),
(9,  8,  'led_indication',              'false'),
(10, 6,  'entry_delay_sec',             '10'),
(11, 9,  'entry_delay_sec',             '20'),
(12, 10, 'glass_break_sensitivity',     'high'),
(13, 11, 'sensitivity',                 'low'),
(14, 12, 'temperature_alarm_threshold', '60'),
(15, 13, 'siren_on_leak',               'false');

INSERT INTO device_events (event_id, device_id, event_type, occurred_at, details) VALUES
(1,  1,  'motion',          '2026-09-28 14:05:12', 'Рух у вітальні'),
(2,  2,  'door_open',       '2026-09-28 14:10:45', 'Відкрито вхідні двері'),
(3,  3,  'fire_alarm',      '2026-09-28 18:32:10', 'Перевищено рівень диму'),
(4,  4,  'leak',            '2026-09-27 09:15:00', 'Вода під мийкою'),
(5,  7,  'low_battery',     '2026-09-26 22:40:00', 'Заряд 12%'),
(6,  6,  'tamper',          '2026-09-28 02:11:30', 'Корпус датчика відкрито'),
(7,  8,  'connection_lost', '2026-09-25 03:12:00', 'Втрачено зв''язок з хабом'),
(8,  1,  'low_battery',     '2026-09-29 08:00:00', 'Перевірка заряду'),
(9,  10, 'glass_break',     '2026-09-30 23:47:05', 'Розбиття скла вітрини'),
(10, 9,  'door_open',       '2026-10-01 08:55:20', 'Відкрито вхід до торгового залу'),
(11, 11, 'tamper',          '2026-10-01 03:20:41', 'Спроба відкриття корпусу'),
(12, 12, 'fire_alarm',      '2026-10-02 19:12:09', 'Підвищена температура в залі'),
(13, 13, 'leak',            '2026-10-02 11:30:00', 'Вода на підлозі кухні'),
(14, 15, 'low_battery',     '2026-10-03 07:45:00', 'Заряд 8%'),
(15, 14, 'door_open',       '2026-10-03 09:05:33', 'Відчинено ворота розвантаження');

INSERT INTO notification_settings (setting_id, user_id, object_id, event_type, channel, is_enabled) VALUES
(1,  1, 1, 'fire_alarm',      'push',  TRUE),
(2,  1, 1, 'fire_alarm',      'call',  TRUE),
(3,  1, 1, 'leak',            'push',  TRUE),
(4,  2, 2, 'tamper',          'sms',   TRUE),
(5,  2, 2, 'motion',          'email', FALSE),
(6,  4, 1, 'fire_alarm',      'push',  TRUE),
(7,  3, 3, 'glass_break',     'sms',   TRUE),
(8,  5, 2, 'low_battery',     'email', TRUE),
(9,  4, 5, 'glass_break',     'push',  TRUE),
(10, 7, 5, 'door_open',       'sms',   TRUE),
(11, 4, 5, 'tamper',          'call',  TRUE),
(12, 5, 6, 'fire_alarm',      'push',  TRUE),
(13, 8, 6, 'leak',            'email', TRUE),
(14, 1, 4, 'low_battery',     'push',  TRUE),
(15, 9, 3, 'connection_lost', 'email', FALSE);

INSERT INTO system_notifications (notification_id, user_id, object_id, event_id, channel, title, message, sent_at, is_read) VALUES
(1,  1, 1, 3,    'push',  'Пожежна тривога',    'Кухня: перевищено рівень диму',            '2026-09-28 18:32:15', TRUE),
(2,  1, 1, 3,    'call',  'Пожежна тривога',    'Автоматичний дзвінок про пожежу',          '2026-09-28 18:32:20', TRUE),
(3,  4, 1, 3,    'push',  'Пожежна тривога',    'Кухня: перевищено рівень диму',            '2026-09-28 18:32:15', FALSE),
(4,  1, 1, 4,    'push',  'Протікання',         'Виявлено воду під мийкою',                 '2026-09-27 09:15:05', TRUE),
(5,  2, 2, 6,    'sms',   'Тривога вскриття',   'Серверна: відкрито корпус датчика',        '2026-09-28 02:11:35', FALSE),
(6,  3, 3, 5,    'email', 'Низький заряд',      'Датчик скла на складі: заряд 12%',         '2026-09-26 22:40:10', FALSE),
(7,  1, 1, NULL, 'push',  'Оновлення системи',  'Прошивку хаба оновлено до нової версії',   '2026-09-20 10:00:00', TRUE),
(8,  2, 2, NULL, 'email', 'Підписка',           'Термін дії підписки спливає через 7 днів', '2026-09-29 09:00:00', FALSE),
(9,  4, 5, 9,    'push',  'Розбиття скла',      'Вітрина магазину: розбиття скла',          '2026-09-30 23:47:10', FALSE),
(10, 7, 5, 10,   'sms',   'Відкрито двері',     'Торговий зал: відкрито вхід',              '2026-10-01 08:55:25', TRUE),
(11, 4, 5, 11,   'call',  'Тривога вскриття',   'Підсобка: спроба відкриття корпусу',       '2026-10-01 03:20:45', FALSE),
(12, 5, 6, 12,   'push',  'Пожежна тривога',    'Зал кафе: підвищена температура',          '2026-10-02 19:12:15', TRUE),
(13, 8, 6, 13,   'email', 'Протікання',         'Кухня кафе: виявлено воду',                '2026-10-02 11:30:10', TRUE),
(14, 1, 4, 14,   'push',  'Низький заряд',      'Дача: датчик руху має заряд 8%',           '2026-10-03 07:45:10', FALSE),
(15, 5, 6, NULL, 'email', 'Нагадування',        'Заплановане обслуговування системи у п''ятницю', '2026-10-03 12:00:00', FALSE);

-- =====================================================
-- 6. ПЕРЕВІРКА
-- =====================================================
-- SHOW TABLES;
-- SELECT COUNT(*) FROM device_events;
