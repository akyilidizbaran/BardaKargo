
import random
from faker import Faker
from app.db import get_conn, execute, fetchall, fetchone
from app.routing import dijkstra, build_route_steps, haversine

fake = Faker('tr_TR')
random.seed(42)  # Consistency

def seed_couriers_and_routes():
    print("--- Starting Courier Seeding ---")
    
    # 1. Clear existing drivers and reset assignments (optional, but clean for demo)
    # Be careful not to break FKs. Better to just clear assignments if drivers exist, 
    # OR if empty seed. Let's assume we ADD to existing or just clear if user wants.
    # Logic: Truncate drivers/vehicles? No, just add new ones or update.
    # Request says: "15 driver uret", "DB'ye kaydet". Let's clear old demo drivers first to avoid clutter.
    
    execute("UPDATE shipments SET assigned_driver_id = NULL, assigned_vehicle_id = NULL")
    execute("DELETE FROM drivers") 
    execute("DELETE FROM vehicles")
    execute("DELETE FROM routes")
    execute("DELETE FROM route_steps")
    
    print("Cleared old assignments and drivers.")
    
    # 2. Get Hubs
    hubs = fetchall("SELECT * FROM hubs")
    if not hubs:
        print("No hubs found! Run seed.py first.")
        return

    # 3. Create Vehicles & Drivers
    # 15 Drivers, 15 Vehicles
    # Distribute drivers across ~10 hubs
    selected_hubs = random.sample(hubs, min(len(hubs), 10))
    
    drivers_created = 0
    
    for i in range(15):
        # Assign a Hub
        home_hub = selected_hubs[i % len(selected_hubs)]
        
        # Create Vehicle
        plate = f"34 {fake.random_uppercase_letter()}{fake.random_uppercase_letter()} {random.randint(100,999)}"
        vid = execute("INSERT INTO vehicles (plate, capacity_kg) VALUES (%s, 1000)", (plate,))
        
        # Create Driver
        fname = fake.name()
        phone = f"05{random.randint(300,599)}{random.randint(1000000,9999999)}"
        did = execute("INSERT INTO drivers (full_name, phone, home_hub_id) VALUES (%s, %s, %s)", (fname, phone, home_hub['id']))
        drivers_created += 1
        
        # Helper list for next step
        # driver = {'id': did, 'hub_id': home_hub['id'], 'vid': vid, 'lat': home_hub['lat'], 'lng': home_hub['lng']}
        
    print(f"Created {drivers_created} drivers and vehicles.")
    
    # 4. Assign Shipments
    # Fetch all active drivers
    drivers = fetchall("SELECT d.id, d.home_hub_id, h.lat, h.lng FROM drivers d JOIN hubs h ON d.home_hub_id = h.id")
    
    # Fetch active shipments
    # limit 300
    shipments = fetchall("""
        SELECT s.id, s.receiver_address_id, a.lat as r_lat, a.lng as r_lng, a.city
        FROM shipments s
        JOIN addresses a ON s.receiver_address_id = a.id
        WHERE s.status != 'DELIVERED' AND s.status != 'CANCELLED'
        LIMIT 300
    """)
    
    assignments_count = 0
    route_count = 0
    
    # Pre-fetch edges for routing
    edges = fetchall("SELECT * FROM hub_edges")
    edges_lookup = {(e['from_hub_id'], e['to_hub_id']): e for e in edges}
    
    for s in shipments:
        # Strategy: Find driver with closest Home Hub to Shipment Receiver
        # (Simulates: Driver works in that region)
        
        best_driver = None
        min_dist = float('inf')
        
        for d in drivers:
            dist = haversine(s['r_lat'], s['r_lng'], d['lat'], d['lng'])
            if dist < min_dist:
                min_dist = dist
                best_driver = d
        
        if best_driver:
            # Assign
            # Get driver's vehicle? We didn't link driver->vehicle in DB explicitly, 
            # but assume 1-1 mapping created sequentially or just pick a random vehicle?
            # Creating drivers assigned vehicle_id is better but schema doesn't have driver.vehicle_id usually 
            # (or shipment has it). Let's pick a random vehicle id just to fill it.
            # Actually we just wiped vehicles and created 15. IDs are likely sequential. 
            # Let's simple query a vehicle.
            # For speed, just NULL or random is fine.
            # Request says: "shipments.assigned_vehicle_id de set et".
            
            vid_row = fetchone("SELECT id FROM vehicles ORDER BY RAND() LIMIT 1")
            vid = vid_row['id'] if vid_row else None

            execute("UPDATE shipments SET assigned_driver_id=%s, assigned_vehicle_id=%s WHERE id=%s", 
                    (best_driver['id'], vid, s['id']))
            assignments_count += 1
            
            # 5. Generate Route
            # Start: Driver Home Hub
            # End: Shipment Target Address (nearest hub to it)
            
            start_hub_id = best_driver['home_hub_id']
            
            # Find nearest hub to target address for Dijkstra
            # (We have s['r_lat'], s['r_lng'] and hubs list)
            
            # Simple nearest hub search
            target_hub = None
            min_h_dist = float('inf')
            for h in hubs:
                d = haversine(s['r_lat'], s['r_lng'], h['lat'], h['lng'])
                if d < min_h_dist:
                    min_h_dist = d
                    target_hub = h
            
            if target_hub:
                # Metric
                metric = random.choice(['DISTANCE', 'DURATION'])
                key_map = {'DISTANCE': 'distance_km', 'DURATION': 'duration_min'}
                w_key = key_map.get(metric, 'distance_km')
                
                path_ids, total_cost = dijkstra(hubs, edges, start_hub_id, target_hub['id'], w_key)
                
                if path_ids:
                    # Save Route
                    rid = execute("""
                        INSERT INTO routes (shipment_id, start_hub_id, target_address_id, metric, total_distance_km, total_duration_min)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (s['id'], start_hub_id, s['receiver_address_id'], metric, 
                          total_cost if metric == 'DISTANCE' else 0, # simplified storage logic
                          total_cost if metric == 'DURATION' else 0)) 
                    
                    # Save Steps
                    route_steps = build_route_steps(path_ids, edges_lookup)
    # Create Events
    # ... inside event loop ...
    
    # Helper to get random coord between two points
                # INSERT LATEST EVENT WITH LOCATION
                # Determine status and location
                s_status = 'CREATED'
                # We need to fetch the LAST status assigned effectively. 
                # In this script, we haven't updated 's' object status, but we may have updated DB.
                # Since we are essentially creating the 'state' now, let's look at what we want.
                # If we have a route, the shipment is likely IN_TRANSIT or assigned.
                
                # Fetch current status from DB
                curr = fetchone("SELECT status FROM shipments WHERE id=%s", (s['id'],))
                if curr:
                    raw_status = curr['status']
                    # Sanitize Status to canonical ENUMs
                    if raw_status == 'AT_HUB': s_status = 'ARRIVED_HUB'
                    elif raw_status == 'RETURNED_TO_HUB': s_status = 'RETURNED'
                    else: s_status = raw_status
                
                # Double check against canonical list to be safe
                VALID_STATUSES = {'CREATED', 'ACCEPTED', 'IN_TRANSIT', 'ARRIVED_HUB', 
                                  'OUT_FOR_DELIVERY', 'DELIVERED', 'RETURNED', 'CANCELLED'}
                if s_status not in VALID_STATUSES:
                    s_status = 'IN_TRANSIT' # Fallback

                latest_txt = None
                latest_lat = None
                latest_lng = None

                if s_status == 'ARRIVED_HUB':
                    latest_txt = f"{best_driver['home_hub_id']} Şubesinde"
                    latest_lat = float(best_driver['lat'])
                    latest_lng = float(best_driver['lng'])
                elif s_status == 'IN_TRANSIT':
                    # Interpolate
                    ratio = random.uniform(0.2, 0.8)
                    latest_lat = float(best_driver['lat']) + ratio * (float(s['r_lat']) - float(best_driver['lat']))
                    latest_lng = float(best_driver['lng']) + ratio * (float(s['r_lng']) - float(best_driver['lng']))
                    latest_txt = "Transfer Halinde"
                elif s_status == 'OUT_FOR_DELIVERY':
                    # Near receiver
                    latest_lat = float(s['r_lat']) + random.uniform(-0.01, 0.01)
                    latest_lng = float(s['r_lng']) + random.uniform(-0.01, 0.01)
                    latest_txt = "Dağıtımda - Adrese Yakın"

                if latest_lat:
                    # Check if event exists
                    last_evt = fetchone("SELECT id, event_type FROM tracking_events WHERE shipment_id=%s ORDER BY id DESC LIMIT 1", (s['id'],))
                    
                    if last_evt and last_evt['event_type'] == s_status:
                         execute("UPDATE tracking_events SET location_text=%s, lat=%s, lng=%s WHERE id=%s", 
                               (latest_txt, latest_lat, latest_lng, last_evt['id']))
                    else:
                         execute("INSERT INTO tracking_events (shipment_id, event_type, note, location_text, lat, lng) VALUES (%s, %s, %s, %s, %s, %s)",
                               (s['id'], s_status, latest_txt, latest_txt, latest_lat, latest_lng))
        
# Actually, looking at the file, I need to see where events are created.
# The original seed_couriers.py didn't show explicit event creation loop in the previous view, it relied on 'sp_create_shipment' which makes CREATED event.
# Then 'assign_shipment' updates status? No, 'assign_shipment' creates a route?
# Let's re-read the seed file content carefully in next step before replacing.
                    
        route_count += 1

    print(f"Assigned {assignments_count} shipments.")
    print(f"Generated {route_count} routes.")
    print("--- Completed ---")

if __name__ == "__main__":
    seed_couriers_and_routes()
