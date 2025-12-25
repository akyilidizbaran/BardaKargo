-- Create Tables

CREATE TABLE IF NOT EXISTS customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS addresses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT,
    label VARCHAR(50),
    city VARCHAR(50) NOT NULL,
    district VARCHAR(50),
    full_address TEXT,
    lat DECIMAL(10, 7),
    lng DECIMAL(10, 7),
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL,
    INDEX idx_city (city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS hubs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(50) NOT NULL,
    lat DECIMAL(10, 7) NOT NULL,
    lng DECIMAL(10, 7) NOT NULL,
    INDEX idx_city (city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS hub_edges (
    id INT AUTO_INCREMENT PRIMARY KEY,
    from_hub_id INT NOT NULL,
    to_hub_id INT NOT NULL,
    distance_km DECIMAL(10, 2) NOT NULL,
    duration_min DECIMAL(10, 2) NOT NULL,
    cost_score DECIMAL(10, 2) DEFAULT 1.0,
    FOREIGN KEY (from_hub_id) REFERENCES hubs(id) ON DELETE CASCADE,
    FOREIGN KEY (to_hub_id) REFERENCES hubs(id) ON DELETE CASCADE,
    CHECK (from_hub_id != to_hub_id),
    UNIQUE KEY uniq_edge (from_hub_id, to_hub_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vehicles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    plate VARCHAR(20) NOT NULL UNIQUE,
    capacity_kg DECIMAL(10, 2) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS drivers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS shipments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tracking_no VARCHAR(50) NOT NULL UNIQUE,
    sender_customer_id INT,
    receiver_customer_id INT,
    sender_address_id INT,
    receiver_address_id INT,
    status ENUM('CREATED','ACCEPTED','IN_TRANSIT','AT_HUB','OUT_FOR_DELIVERY','DELIVERED','RETURNED','CANCELLED') DEFAULT 'CREATED',
    weight_kg DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    assigned_driver_id INT,
    assigned_vehicle_id INT,
    FOREIGN KEY (sender_customer_id) REFERENCES customers(id) ON DELETE SET NULL,
    FOREIGN KEY (receiver_customer_id) REFERENCES customers(id) ON DELETE SET NULL,
    FOREIGN KEY (sender_address_id) REFERENCES addresses(id) ON DELETE SET NULL,
    FOREIGN KEY (receiver_address_id) REFERENCES addresses(id) ON DELETE SET NULL,
    FOREIGN KEY (assigned_driver_id) REFERENCES drivers(id) ON DELETE SET NULL,
    FOREIGN KEY (assigned_vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL,
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS tracking_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    shipment_id INT NOT NULL,
    hub_id INT,
    event_type ENUM('CREATED','ACCEPTED','IN_TRANSIT','ARRIVED_HUB','OUT_FOR_DELIVERY','DELIVERED','RETURNED','CANCELLED') NOT NULL,
    event_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    note TEXT,
    FOREIGN KEY (shipment_id) REFERENCES shipments(id) ON DELETE CASCADE,
    FOREIGN KEY (hub_id) REFERENCES hubs(id) ON DELETE SET NULL,
    INDEX idx_shipment_time (shipment_id, event_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS routes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    shipment_id INT,
    start_hub_id INT,
    target_address_id INT,
    metric ENUM('DISTANCE','DURATION') DEFAULT 'DISTANCE',
    total_distance_km DECIMAL(10, 2),
    total_duration_min DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (shipment_id) REFERENCES shipments(id) ON DELETE SET NULL,
    FOREIGN KEY (start_hub_id) REFERENCES hubs(id) ON DELETE SET NULL,
    FOREIGN KEY (target_address_id) REFERENCES addresses(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS route_steps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    route_id INT NOT NULL,
    step_no INT NOT NULL,
    from_hub_id INT,
    to_hub_id INT,
    distance_km DECIMAL(10, 2),
    duration_min DECIMAL(10, 2),
    FOREIGN KEY (route_id) REFERENCES routes(id) ON DELETE CASCADE,
    FOREIGN KEY (from_hub_id) REFERENCES hubs(id) ON DELETE SET NULL,
    FOREIGN KEY (to_hub_id) REFERENCES hubs(id) ON DELETE SET NULL,
    UNIQUE KEY uniq_route_step (route_id, step_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- View

CREATE OR REPLACE VIEW v_shipment_latest_status AS
SELECT 
    s.id AS shipment_id,
    s.tracking_no,
    s.status AS current_status,
    s.updated_at AS last_update_time, -- Will use subquery if needed, but s.created_at is static. Using events is better.
    te.event_time AS latest_event_time,
    te.event_type AS latest_event_type,
    te.note AS latest_note,
    a.city AS receiver_city
FROM shipments s
LEFT JOIN addresses a ON s.receiver_address_id = a.id
LEFT JOIN tracking_events te ON te.id = (
    SELECT id FROM tracking_events 
    WHERE shipment_id = s.id 
    ORDER BY event_time DESC, id DESC 
    LIMIT 1
);

-- Trigger

DELIMITER //
CREATE TRIGGER tracking_events_after_insert
AFTER INSERT ON tracking_events
FOR EACH ROW
BEGIN
    DECLARE new_status VARCHAR(20);
    
    SET new_status = CASE NEW.event_type
        WHEN 'CREATED' THEN 'CREATED'
        WHEN 'ACCEPTED' THEN 'ACCEPTED'
        WHEN 'IN_TRANSIT' THEN 'IN_TRANSIT'
        WHEN 'ARRIVED_HUB' THEN 'AT_HUB'
        WHEN 'OUT_FOR_DELIVERY' THEN 'OUT_FOR_DELIVERY'
        WHEN 'DELIVERED' THEN 'DELIVERED'
        WHEN 'RETURNED' THEN 'RETURNED'
        ELSE NULL
    END;
    
    IF new_status IS NOT NULL THEN
        UPDATE shipments SET status = new_status WHERE id = NEW.shipment_id;
    END IF;
END;
//
DELIMITER ;

-- Stored Procedure

DELIMITER //
CREATE PROCEDURE sp_create_shipment(
    IN p_sender_cust_id INT,
    IN p_receiver_cust_id INT,
    IN p_sender_addr_id INT,
    IN p_receiver_addr_id INT,
    IN p_weight_kg DECIMAL(10,2),
    OUT p_tracking_no VARCHAR(50)
)
BEGIN
    SET p_tracking_no = UPPER(SUBSTRING(UUID(), 1, 8));
    
    INSERT INTO shipments (tracking_no, sender_customer_id, receiver_customer_id, sender_address_id, receiver_address_id, weight_kg, status)
    VALUES (p_tracking_no, p_sender_cust_id, p_receiver_cust_id, p_sender_addr_id, p_receiver_addr_id, p_weight_kg, 'CREATED');
    
    SET @new_shipment_id = LAST_INSERT_ID();
    
    INSERT INTO tracking_events (shipment_id, event_type, note)
    VALUES (@new_shipment_id, 'CREATED', 'Shipment created via system');
    
    SELECT p_tracking_no;
END;
//
DELIMITER ;
