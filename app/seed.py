import random
from faker import Faker
from app.db import get_conn, execute, fetchall, fetchone
import datetime

fake = Faker('tr_TR')
Faker.seed(42)
random.seed(42)

HUBS_DATA = [
    {"name": "Istanbul Anadolu Hub", "city": "Istanbul", "lat": 40.99, "lng": 29.10},
    {"name": "Istanbul Avrupa Hub", "city": "Istanbul", "lat": 41.01, "lng": 28.97},
    {"name": "Ankara Hub", "city": "Ankara", "lat": 39.93, "lng": 32.85},
    {"name": "Izmir Hub", "city": "Izmir", "lat": 38.42, "lng": 27.14},
    {"name": "Bursa Hub", "city": "Bursa", "lat": 40.18, "lng": 29.06},
    {"name": "Antalya Hub", "city": "Antalya", "lat": 36.89, "lng": 30.71},
    {"name": "Adana Hub", "city": "Adana", "lat": 37.00, "lng": 35.32},
    {"name": "Konya Hub", "city": "Konya", "lat": 37.86, "lng": 32.48},
    {"name": "Gaziantep Hub", "city": "Gaziantep", "lat": 37.06, "lng": 37.38},
    {"name": "Kayseri Hub", "city": "Kayseri", "lat": 38.73, "lng": 35.48},
    {"name": "Mersin Hub", "city": "Mersin", "lat": 36.80, "lng": 34.64},
    {"name": "Eskisehir Hub", "city": "Eskisehir", "lat": 39.76, "lng": 30.52},
    {"name": "Samsun Hub", "city": "Samsun", "lat": 41.28, "lng": 36.33},
    {"name": "Trabzon Hub", "city": "Trabzon", "lat": 41.00, "lng": 39.71},
    {"name": "Diyarbakir Hub", "city": "Diyarbakir", "lat": 37.91, "lng": 40.23}
]

def clear_data():
    conn = get_conn()
    cursor = conn.cursor()
    # Disable foreign key checks to allow truncation
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    tables = ['tracking_events', 'shipments', 'hub_edges', 'hubs', 'addresses', 'customers', 'routes', 'route_steps']
    for table in tables:
        cursor.execute(f"TRUNCATE TABLE {table};")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    conn.close()
    print("Data truncated.")

def seed_hubs():
    print("Seeding Hubs...")
    for h in HUBS_DATA:
        sql = "INSERT INTO hubs (name, city, lat, lng) VALUES (%s, %s, %s, %s)"
        execute(sql, (h['name'], h['city'], h['lat'], h['lng']))

def seed_edges():
    print("Seeding Edges...")
    hubs = fetchall("SELECT id, lat, lng FROM hubs")
    hub_ids = [h['id'] for h in hubs]
    
    # helper for distance
    from app.routing import haversine
    
    # Ensure graph connectivity + random edges
    # Connect each hub to 3 closest hubs
    for i in range(len(hubs)):
        src = hubs[i]
        distances = []
        for j in range(len(hubs)):
            if i == j: continue
            dst = hubs[j]
            dist = haversine(src['lat'], src['lng'], dst['lat'], dst['lng'])
            distances.append((dist, dst['id']))
        
        # Sort by distance
        distances.sort(key=lambda x: x[0])
        
        # Pick 3 closest
        for k in range(3):
            dist_km = distances[k][0]
            target_id = distances[k][1]
            
            # Duration: distance * random factor (1.2 to 1.8)
            # speed 60-90 km/h -> 1/speed h/km. 60 min/h.
            # min = km / speed * 60
            speed = random.randint(60, 90)
            duration = (dist_km / speed) * 60
            
            # Insert A->B
            try:
                execute("INSERT IGNORE INTO hub_edges (from_hub_id, to_hub_id, distance_km, duration_min) VALUES (%s, %s, %s, %s)",
                       (src['id'], target_id, dist_km, duration))
            except: pass
            
            # Insert B->A
            try:
                execute("INSERT IGNORE INTO hub_edges (from_hub_id, to_hub_id, distance_km, duration_min) VALUES (%s, %s, %s, %s)",
                       (target_id, src['id'], dist_km, duration))
            except: pass

def seed_customers_addresses():
    print("Seeding Customers & Addresses...")
    cust_ids = []
    for _ in range(200):
        fname = fake.name()
        phone = fake.phone_number()
        email = fake.email()
        cid = execute("INSERT INTO customers (full_name, phone, email) VALUES (%s, %s, %s)", (fname, phone, email))
        cust_ids.append(cid)
        
        # Create 1-2 addresses for this customer
        for _ in range(random.randint(1, 2)):
            city = random.choice([h['city'] for h in HUBS_DATA]) # simplified: addresses in hub cities for better routing logic
            # Offset lat/lng slightly from city center
            hub_info = next(h for h in HUBS_DATA if h['city'] == city)
            lat = hub_info['lat'] + random.uniform(-0.1, 0.1)
            lng = hub_info['lng'] + random.uniform(-0.1, 0.1)
            
            addr_sql = """INSERT INTO addresses (customer_id, label, city, district, full_address, lat, lng) 
                          VALUES (%s, %s, %s, %s, %s, %s, %s)"""
            execute(addr_sql, (cid, "Home", city, "Merkez", fake.address(), lat, lng))

def seed_shipments():
    print("Seeding Shipments...")
    customers = fetchall("SELECT id FROM customers")
    cust_ids = [c['id'] for c in customers]
    
    addresses = fetchall("SELECT id, customer_id FROM addresses")
    # map customer to addresses
    cust_addr_map = {}
    for a in addresses:
        cid = a['customer_id']
        if cid not in cust_addr_map: cust_addr_map[cid] = []
        cust_addr_map[cid].append(a['id'])
        
    for _ in range(1000):
        sender_id = random.choice(cust_ids)
        receiver_id = random.choice(cust_ids)
        while receiver_id == sender_id: receiver_id = random.choice(cust_ids)
        
        if sender_id not in cust_addr_map or receiver_id not in cust_addr_map: continue
        
        s_addr = random.choice(cust_addr_map[sender_id])
        r_addr = random.choice(cust_addr_map[receiver_id])
        
        tracking_no = fake.uuid4()[:8].upper()
        weight = random.uniform(1, 50)
        
        # Determine final status flow
        # shipment.status (shipments ENUM)
        ship_statuses = ['CREATED', 'ACCEPTED', 'IN_TRANSIT', 'AT_HUB', 'OUT_FOR_DELIVERY', 'DELIVERED']
        
        # tracking_events.event_type (tracking_events ENUM)
        event_statuses = ['CREATED', 'ACCEPTED', 'IN_TRANSIT', 'ARRIVED_HUB', 'OUT_FOR_DELIVERY', 'DELIVERED']
        
        steps_count = random.randint(1, len(ship_statuses))
        ship_flow = ship_statuses[:steps_count]
        event_flow = event_statuses[:steps_count]
        
        final_status = ship_flow[-1]
        
        # Insert Shipment
        created_at = fake.date_time_between(start_date='-30d', end_date='now')
        
        execute("""INSERT INTO shipments (tracking_no, sender_customer_id, receiver_customer_id, 
                   sender_address_id, receiver_address_id, status, weight_kg, created_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""", 
                   (tracking_no, sender_id, receiver_id, s_addr, r_addr, final_status, weight, created_at))
        
        sid = fetchone("SELECT id FROM shipments WHERE tracking_no=%s", (tracking_no,))['id']
        
        # Insert Events
        event_time = created_at
        for ev in event_flow:
            execute(
                "INSERT INTO tracking_events (shipment_id, event_type, event_time, note) VALUES (%s, %s, %s, %s)",
                (sid, ev, event_time, f"Status changed to {ev}")
            )
            event_time += datetime.timedelta(hours=random.randint(1, 24))

def run():
    clear_data()
    seed_hubs()
    seed_edges()
    seed_customers_addresses()
    seed_shipments()
    print("Seeding Completed.")

if __name__ == "__main__":
    run()
