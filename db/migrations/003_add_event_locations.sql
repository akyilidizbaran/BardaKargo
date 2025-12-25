DELIMITER //
CREATE PROCEDURE sp_add_event_cols()
BEGIN
    DECLARE col_exists INT;
    
    -- Check for location_text
    SELECT COUNT(*) INTO col_exists FROM information_schema.columns 
    WHERE table_name = 'tracking_events' AND table_schema = DATABASE() AND column_name = 'location_text';
    IF col_exists = 0 THEN
        ALTER TABLE tracking_events ADD COLUMN location_text TEXT NULL;
    END IF;

    -- Check for lat
    SELECT COUNT(*) INTO col_exists FROM information_schema.columns 
    WHERE table_name = 'tracking_events' AND table_schema = DATABASE() AND column_name = 'lat';
    IF col_exists = 0 THEN
        ALTER TABLE tracking_events ADD COLUMN lat DECIMAL(10, 7) NULL;
    END IF;

    -- Check for lng
    SELECT COUNT(*) INTO col_exists FROM information_schema.columns 
    WHERE table_name = 'tracking_events' AND table_schema = DATABASE() AND column_name = 'lng';
    IF col_exists = 0 THEN
        ALTER TABLE tracking_events ADD COLUMN lng DECIMAL(10, 7) NULL;
    END IF;
END;
//
DELIMITER ;
CALL sp_add_event_cols();
DROP PROCEDURE sp_add_event_cols;
