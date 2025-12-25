import sys
import os
import random
from datetime import datetime
from werkzeug.security import generate_password_hash

# Allow import for app
sys.path.append(os.getcwd())

from app.db import execute, fetchall, fetchone

def seed_users():
    print("Beginning Bulk Seed...")
    
    # 1. Admin
    print("Checking Admin...")
    if not fetchone("SELECT id FROM auth_users WHERE username='admin'"):
         execute("INSERT INTO auth_users (username, password_hash, role) VALUES ('admin', %s, 'ADMIN')", 
                 (generate_password_hash("admin123"),))
         print("Created admin.")
    
    # 2. Customers (200)
    print("Seeding 200 Customers...")
    customer_ids = []
    
    # Check if we already have these
    existing_cust = fetchone("SELECT COUNT(*) as c FROM customers WHERE email LIKE 'musteri%@demo.local'")['c']
    if existing_cust < 200:
        for i in range(1, 201):
            if i % 50 == 0: print(f"... {i}")
            
            # Deterministic data
            name = f"Müşteri {i}"
            phone = f"5550000{str(i).zfill(3)}"
            email = f"musteri{i}@demo.local"
            username = f"musteri{i}"
            
            # Check exist (slow but safe)
            if fetchone("SELECT id FROM customers WHERE email=%s", (email,)):
                continue

            # Create Customer
            cid = execute("INSERT INTO customers (full_name, phone, email) VALUES (%s, %s, %s)", (name, phone, email))
            customer_ids.append(cid)
            
            # Create Auth
            execute("INSERT INTO auth_users (username, email, phone, password_hash, role, customer_id) VALUES (%s, %s, %s, %s, 'CUSTOMER', %s)",
                    (username, email, phone, generate_password_hash(username), cid))
    else:
        print("Customers already seeded.")
        # Fetch existing
        rows = fetchall("SELECT id FROM customers LIMIT 200")
        customer_ids = [r['id'] for r in rows]

    # 3. Couriers (40)
    print("Seeding 40 Couriers...")
    driver_ids = []
    
    # Check if we already have these
    existing_drv = fetchone("SELECT COUNT(*) as c FROM drivers WHERE full_name LIKE 'Kurye %'")['c']
    if existing_drv < 40:
         for i in range(1, 41):
            name = f"Kurye {i}"
            phone = f"5551000{str(i).zfill(2)}"
            username = f"kurye{i}"
            
            if fetchone("SELECT id FROM drivers WHERE full_name=%s", (name,)):
                continue
                
            did = execute("INSERT INTO drivers (full_name, phone) VALUES (%s, %s)", (name, phone))
            driver_ids.append(did)
            
            execute("INSERT INTO auth_users (username, phone, password_hash, role, driver_id) VALUES (%s, %s, %s, 'COURIER', %s)",
                    (username, phone, generate_password_hash(username), did))
    else:
        print("Couriers already seeded.")
        rows = fetchall("SELECT id FROM drivers LIMIT 40")
        driver_ids = [r['id'] for r in rows]

    print("Seeding Shipments & Tracking...")
    
    # Ensure Hubs
    hubs = fetchall("SELECT id FROM hubs")
    if not hubs:
        execute("INSERT INTO hubs (name, city, lat, lng) VALUES ('Istanbul Anadolu', 'Istanbul', 40.99, 29.10)")
        execute("INSERT INTO hubs (name, city, lat, lng) VALUES ('Istanbul Avrupa', 'Istanbul', 41.04, 28.95)")
        execute("INSERT INTO hubs (name, city, lat, lng) VALUES ('Ankara Merkez', 'Ankara', 39.93, 32.85)")
        hubs = fetchall("SELECT id FROM hubs")
    
    h_ids = [h['id'] for h in hubs]
    
    SHIPMENT_PER_CUSTOMER = 10
    total_assigned_count = 0
    
    # Prefetch existing counts to avoid nested cursor issues "Unread result found"
    cust_counts_raw = fetchall("SELECT sender_customer_id, COUNT(*) as c FROM shipments GROUP BY sender_customer_id")
    cust_counts = {r['sender_customer_id']: r['c'] for r in cust_counts_raw}
    
    # Prefetch address IDs
    addrs_raw = fetchall("SELECT customer_id, id FROM addresses")
    cust_addrs = {r['customer_id']: r['id'] for r in addrs_raw}
    
    print("Generating shipments...")
    
    for cust_id in customer_ids:
        current_count = cust_counts.get(cust_id, 0)
        
        if current_count < SHIPMENT_PER_CUSTOMER:
            needed = SHIPMENT_PER_CUSTOMER - current_count
            
            # Address Check
            aid = cust_addrs.get(cust_id)
            if not aid:
                # Need to insert address. 
                # WARNING: 'execute' inside loop might use shared cursor. app.db usually manages this but 
                # if 'fetchall' was lazy/unbuffered it causes issues.
                # However, our 'fetchall' implementation usually reads all. 
                # The issue might be that 'execute' reuses a connection/cursor that wasn't fully clean?
                # Safer to execute this.
                aid = execute("INSERT INTO addresses (customer_id, label, city, district, full_address, lat, lng) VALUES (%s, 'Ev', 'Istanbul', 'Bilinmeyen', 'Adres Detayı Yok', 41.0, 29.0)", (cust_id,))
                cust_addrs[cust_id] = aid
            
            for k in range(needed):
                # Round Robin Driver
                drv = None
                if driver_ids:
                    drv = driver_ids[total_assigned_count % len(driver_ids)]
                    total_assigned_count += 1
                
                # Tracking
                trk = f"TRK{cust_id}-{current_count + k + 1}-{random.randint(1000,9999)}"
                
                # Status
                roll = random.random()
                status = 'IN_TRANSIT'
                if roll < 0.1: status = 'CREATED'
                elif roll < 0.2: status = 'ACCEPTED'
                elif roll < 0.6: status = 'IN_TRANSIT'
                elif roll < 0.8: status = 'AT_HUB'
                elif roll < 0.9: status = 'OUT_FOR_DELIVERY'
                else: status = 'DELIVERED'
                
                sid = execute("""
                    INSERT INTO shipments (tracking_no, sender_customer_id, receiver_customer_id, receiver_address_id, weight_kg, status, assigned_driver_id)
                    VALUES (%s, %s, %s, %s, 5.0, %s, %s)
                """, (trk, cust_id, cust_id, aid, status, drv))
                
                # Events
                execute("INSERT INTO tracking_events (shipment_id, event_type, note) VALUES (%s, 'CREATED', 'Sistem oluşturdu')", (sid,))
                if status != 'CREATED':
                     execute("INSERT INTO tracking_events (shipment_id, event_type, note) VALUES (%s, 'IN_TRANSIT', 'İşlem görüyor')", (sid,))
    
    print("Seed Complete. Database filled.")

if __name__ == "__main__":
    seed_users()
