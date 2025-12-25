DROP PROCEDURE IF EXISTS sp_create_shipment;
DROP TRIGGER IF EXISTS tracking_events_after_insert;
DROP VIEW IF EXISTS v_shipment_latest_status;

DROP TABLE IF EXISTS route_steps;
DROP TABLE IF EXISTS routes;
DROP TABLE IF EXISTS tracking_events;
DROP TABLE IF EXISTS shipments;
DROP TABLE IF EXISTS drivers;
DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS hub_edges;
DROP TABLE IF EXISTS hubs;
DROP TABLE IF EXISTS addresses;
DROP TABLE IF EXISTS customers;
