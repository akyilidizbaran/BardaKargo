import sys
import os
import random
import datetime
from decimal import Decimal

sys.path.append(os.getcwd())
from app.db import execute, fetchall, get_conn

def enrich():
    print("Starting Data Enrichment...")
    
    # 1. Fetch Customers and Drivers
    print("Fetching Customers and Drivers...")
    customers = fetchall("SELECT id FROM customers WHERE full_name LIKE 'Müşteri %'")
    drivers = fetchall("SELECT id FROM drivers WHERE full_name LIKE 'Kurye %'")
    
    if not customers or not drivers:
        print("Error: No customers or drivers found. Run seed_bulk_users.py first.")
        return

    # Pre-fetch some receiver addresses to reuse (or just created ones)
    # Start with existing addresses to avoid bloating too much if not needed, 
    # but strictly we should have unique receiver addresses for realism.
    # We'll just pick random cities/districts.
    
    cities = ['Istanbul', 'Ankara', 'Izmir', 'Bursa', 'Antalya']
    districts = ['Merkez', 'Kadikoy', 'Cankaya', 'Nilufer', 'Konak']
    
    total_added = 0
    
    conn = get_conn()
    cursor = conn.cursor()
    
    try:
        for cust in customers:
            cid = cust['id']
            # Random count 5-12
            count = random.randint(5, 12)
            
            for _ in range(count):
                # 2. Prepare Data
                # Status distribution
                r = random.random()
                if r < 0.1: status = 'CREATED'
                elif r < 0.3: status = 'AT_HUB'
                elif r < 0.7: status = 'IN_TRANSIT'
                else: status = 'OUT_FOR_DELIVERY'
                
                # Assign Driver?
                # If created, maybe not. Others yes.
                assigned_did = None
                if status != 'CREATED':
                     assigned_did = random.choice(drivers)['id']
                
                # Receiver Address
                city = random.choice(cities)
                dist = random.choice(districts)
                addr_text = f"Mahalle X, Sokak Y, No:{random.randint(1,100)}"
                
                cursor.execute("INSERT INTO addresses (customer_id, city, district, full_address) VALUES (NULL, %s, %s, %s)", (city, dist, addr_text))
                rec_addr_id = cursor.lastrowid
                
                # Sender Address (reuse one of customer's or NULL? Schema allows sender_address_id)
                # We'll just leave sender_addr_id NULL or pick one if we had time. 
                # Better: pick the FIRST address of this customer if exists.
                # Optimization: Don't query every time. Just use NULL or a fixed ID?
                # Let's use NULL for speed, or fix later. The UI handles it.
                
                # Create Shipment
                # tracking_no: TR-RANDOM
                track_no = f"TR-{random.randint(100000, 999999)}"
                weight = random.randint(1, 20)
                # No price column in schema
                
                cursor.execute("""
                    INSERT INTO shipments 
                    (tracking_no, sender_customer_id, receiver_address_id, assigned_driver_id, status, weight_kg, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, NOW(), NOW())
                """, (track_no, cid, rec_addr_id, assigned_did, status, weight))
                shipment_id = cursor.lastrowid
                
                # 3. Create History (Tracking Events)
                # Always CREATED
                cursor.execute("INSERT INTO tracking_events (shipment_id, event_type, event_time, note) VALUES (%s, 'CREATED', DATE_SUB(NOW(), INTERVAL 3 DAY), 'Sipariş alındı') ", (shipment_id,))
                
                if status in ['AT_HUB', 'IN_TRANSIT', 'OUT_FOR_DELIVERY']:
                    # Use hub_id 1 (Merkez) for simplicity, or just note
                    # Schema has ARRIVED_HUB for events, AT_HUB for shipment status
                    cursor.execute("INSERT INTO tracking_events (shipment_id, event_type, event_time, hub_id, note) VALUES (%s, 'ARRIVED_HUB', DATE_SUB(NOW(), INTERVAL 2 DAY), 1, 'Ana Merkez') ", (shipment_id,))
                
                if status in ['IN_TRANSIT', 'OUT_FOR_DELIVERY']:
                    cursor.execute("INSERT INTO tracking_events (shipment_id, event_type, event_time, note) VALUES (%s, 'IN_TRANSIT', DATE_SUB(NOW(), INTERVAL 1 DAY), 'Yola çıktı') ", (shipment_id,))
                
                if status == 'OUT_FOR_DELIVERY':
                    cursor.execute("INSERT INTO tracking_events (shipment_id, event_type, event_time, note) VALUES (%s, 'OUT_FOR_DELIVERY', NOW(), 'Dağıtımda') ", (shipment_id,))
                    
                total_added += 1
                
        conn.commit()
        print(f"Successfully added {total_added} new shipments.")
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    enrich()
