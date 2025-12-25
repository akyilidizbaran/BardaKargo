-- Add assignment columns to shipments table
-- Using a safe approach for MySQL where IF NOT EXISTS for columns isn't direct in ALTER

DROP PROCEDURE IF EXISTS sp_add_cols;

DELIMITER //
CREATE PROCEDURE sp_add_cols()
BEGIN
    DECLARE col_exists INT;
    
    SELECT COUNT(*) INTO col_exists 
    FROM information_schema.columns 
    WHERE table_name = 'shipments' 
    AND table_schema = DATABASE() 
    AND column_name = 'assigned_driver_id';
    
    IF col_exists = 0 THEN
        ALTER TABLE shipments ADD COLUMN assigned_driver_id INT NULL;
        ALTER TABLE shipments ADD CONSTRAINT fk_shipment_driver FOREIGN KEY (assigned_driver_id) REFERENCES drivers(id) ON DELETE SET NULL;
    END IF;

    SELECT COUNT(*) INTO col_exists 
    FROM information_schema.columns 
    WHERE table_name = 'shipments' 
    AND table_schema = DATABASE() 
    AND column_name = 'assigned_vehicle_id';
    
    IF col_exists = 0 THEN
        ALTER TABLE shipments ADD COLUMN assigned_vehicle_id INT NULL;
        ALTER TABLE shipments ADD CONSTRAINT fk_shipment_vehicle FOREIGN KEY (assigned_vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL;
    END IF;
END;
//
DELIMITER ;

CALL sp_add_cols();
DROP PROCEDURE sp_add_cols;
