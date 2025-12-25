DROP PROCEDURE IF EXISTS sp_add_driver_hub;

DELIMITER //
CREATE PROCEDURE sp_add_driver_hub()
BEGIN
    DECLARE col_exists INT;
    
    SELECT COUNT(*) INTO col_exists 
    FROM information_schema.columns 
    WHERE table_name = 'drivers' 
    AND table_schema = DATABASE() 
    AND column_name = 'home_hub_id';
    
    IF col_exists = 0 THEN
        ALTER TABLE drivers ADD COLUMN home_hub_id INT NULL;
        ALTER TABLE drivers ADD CONSTRAINT fk_driver_hub FOREIGN KEY (home_hub_id) REFERENCES hubs(id) ON DELETE SET NULL;
    END IF;
END;
//
DELIMITER ;

CALL sp_add_driver_hub();
DROP PROCEDURE sp_add_driver_hub;
