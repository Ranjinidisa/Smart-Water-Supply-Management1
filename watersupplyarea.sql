-- CREATE DATABASE 
CREATE DATABASE water_supply_db;
USE water_supply_db;
-- CREATE TABLE areas
CREATE TABLE areas (
    area_id INT AUTO_INCREMENT PRIMARY KEY,
    area_name VARCHAR(100) NOT NULL UNIQUE,
    city VARCHAR(100) NOT NULL,
    pincode VARCHAR(10)
);
-- CREATE TABLE users 
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(15),
    role ENUM('admin','resident','worker') NOT NULL,
    area_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (area_id)
    REFERENCES areas(area_id)
);
-- CREATE TABLE water_schedules
CREATE TABLE water_schedules (
    schedule_id INT AUTO_INCREMENT PRIMARY KEY,
    area_id INT NOT NULL,
    supply_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    status ENUM('scheduled','completed','cancelled')
        DEFAULT 'scheduled',
    created_by INT,

    FOREIGN KEY (area_id) REFERENCES areas(area_id),
    FOREIGN KEY (created_by) REFERENCES users(user_id)
);
-- CREATE TABLE complaints 
CREATE TABLE complaints (
    complaint_id INT AUTO_INCREMENT PRIMARY KEY,
    resident_id INT NOT NULL,
    area_id INT NOT NULL,
    complaint_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    priority ENUM('low','medium','high') DEFAULT 'medium',
    status ENUM(
        'pending',
        'assigned',
        'in_progress',
        'completed',
        'rejected'
    ) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (resident_id) REFERENCES users(user_id),
    FOREIGN KEY (area_id) REFERENCES areas(area_id)
);
-- CREATE TABLE worker_assignments
CREATE TABLE worker_assignments (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id INT NOT NULL,
    worker_id INT NOT NULL,
    assigned_by INT NOT NULL,
    assignment_status ENUM(
        'assigned','in_progress','completed'
    ) DEFAULT 'assigned',
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (complaint_id)
        REFERENCES complaints(complaint_id),
    FOREIGN KEY (worker_id)
        REFERENCES users(user_id),
    FOREIGN KEY (assigned_by)
        REFERENCES users(user_id)
);
-- Notifications
CREATE TABLE notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message VARCHAR(500) NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)
        REFERENCES users (user_id)
);
-- Feedback
CREATE TABLE feedback (
    feedback_id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id INT NOT NULL,
    user_id INT NOT NULL,
    rating INT NOT NULL,
    comments TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (complaint_id, user_id),
    CHECK (rating BETWEEN 1 AND 5),

    FOREIGN KEY (complaint_id)
        REFERENCES complaints(complaint_id),
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
);
USE water_supply_db;

DESCRIBE areas;

USE water_supply_db;

ALTER TABLE areas
ADD COLUMN ward_name VARCHAR(100),
ADD COLUMN street_name VARCHAR(150),
ADD COLUMN landmark VARCHAR(150),
ADD COLUMN is_active BOOLEAN DEFAULT TRUE;
DESCRIBE users;
USE water_supply_db;

ALTER TABLE users
ADD COLUMN address_line VARCHAR(255),
ADD COLUMN landmark VARCHAR(150),
ADD COLUMN latitude DECIMAL(10,7),
ADD COLUMN longitude DECIMAL(10,7);

DESCRIBE areas;

INSERT INTO areas
(area_name, city, pincode, ward_name, street_name, landmark)
VALUES
('Anna Nagar', 'Chennai', '600040',
 'Ward 102', '2nd Avenue', 'Near Tower Park');
 SELECT * FROM areas;
 DESCRIBE users;

USE water_supply_db;

SHOW COLUMNS FROM users LIKE 'is_active';

SHOW COLUMNS FROM notifications;

SHOW TABLES;

ALTER TABLE users
ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE; 

USE water_supply_db;

DESCRIBE users;
DESCRIBE areas;
DESCRIBE complaints;
DESCRIBE water_schedules;  

SELECT *
FROM complaints
ORDER BY complaint_id DESC;

SELECT *
FROM notifications
ORDER BY notification_id DESC;

DESCRIBE worker_assignments;
DESCRIBE notifications;
DESCRIBE feedback;
ALTER TABLE water_schedules
ADD COLUMN notes VARCHAR(500) NULL;  

USE water_supply_db;

SELECT user_id, username, full_name, role, is_active
FROM users;

SELECT
    user_id,
    username,
    role,
    is_active,
    LENGTH(password_hash) AS hash_length
FROM users
WHERE username = 'admin';  

SELECT *
FROM notifications
ORDER BY notification_id DESC; 

SELECT *
FROM notifications
WHERE is_read = 0;

SELECT notification_id, user_id, message, is_read
FROM notifications
ORDER BY notification_id DESC;  

SELECT
    a.area_name,
    COUNT(c.complaint_id) AS total_complaints
FROM areas a
LEFT JOIN complaints c
    ON a.area_id = c.area_id
GROUP BY a.area_id, a.area_name
ORDER BY a.area_name;

SELECT
    status,
    COUNT(*) AS total_complaints
FROM complaints
GROUP BY status;


SELECT
    u.user_id,
    u.full_name,
    u.username,
    u.email,
    u.phone,
    a.area_name,
    u.is_active
FROM users u
LEFT JOIN areas a
    ON u.area_id = a.area_id
WHERE u.role = 'resident';