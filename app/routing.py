import math
import heapq

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # Convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(math.radians, [float(lat1), float(lon1), float(lat2), float(lon2)])

    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles
    return c * r

def nearest_hub_for_address(address_lat, address_lng, hubs):
    """
    Finds the nearest hub for a given coordinate.
    hubs: list of dicts with 'id', 'lat', 'lng', 'name'
    Returns: hub dict
    """
    if not hubs:
        return None
    
    nearest = None
    min_dist = float('inf')
    
    for hub in hubs:
        dist = haversine(address_lat, address_lng, hub['lat'], hub['lng'])
        if dist < min_dist:
            min_dist = dist
            nearest = hub
            
    return nearest

def dijkstra(hubs, edges, start_hub_id, target_hub_id, weight_key='distance_km'):
    """
    Dijkstra's shortes path algorithm.
    hubs: list of dicts (needed for verification if needed, but primarily we depend on IDs)
    edges: list of dicts {'from_hub_id', 'to_hub_id', 'distance_km', 'duration_min'}
    weight_key: 'distance_km' or 'duration_min'
    
    Returns: (path_hub_ids, total_weight)
    """
    # Build adjacency chart
    graph = {}
    for edge in edges:
        u = edge['from_hub_id']
        v = edge['to_hub_id']
        w = float(edge[weight_key])
        
        if u not in graph: graph[u] = []
        # if v not in graph: graph[v] = [] # Directed graph assumption from schema, but schema says bi-directional edges should be added if we want undirected. 
        # The schema says "from_hub_id, to_hub_id UNIQUE", implying directionality in storage but we will likely seed bi-directional.
        # User requirement: "hub_edges: her hub'ı en az 3 komşuya bağla (çift yönlü edge ekle)"
        # So we can treat the graph as directed per the edge list.
        
        graph[u].append((v, w))

    # Priority queue: (current_cost, current_node, path)
    pq = [(0, start_hub_id, [start_hub_id])]
    visited = set()
    
    while pq:
        cost, current, path = heapq.heappop(pq)
        
        if current == target_hub_id:
            return path, cost
        
        if current in visited:
            continue
        visited.add(current)
        
        if current in graph:
            for neighbor, weight in graph[current]:
                if neighbor not in visited:
                    heapq.heappush(pq, (cost + weight, neighbor, path + [neighbor]))
                    
    return None, float('inf')

def build_route_steps(path_hub_ids, edges_lookup):
    """
    Reconstructs the detailed steps from a list of hub IDs.
    edges_lookup: dict keyed by (from, to) -> edge dict
    """
    if not path_hub_ids or len(path_hub_ids) < 2:
        return []
    
    steps = []
    for i in range(len(path_hub_ids) - 1):
        u = path_hub_ids[i]
        v = path_hub_ids[i+1]
        edge = edges_lookup.get((u, v))
        if edge:
            steps.append({
                'step_no': i + 1,
                'from_hub_id': u,
                'to_hub_id': v,
                'distance_km': float(edge['distance_km']),
                'duration_min': float(edge['duration_min'])
            })
    return steps

import requests

def get_osrm_route(coordinates, overview='full'):
    """
    Fetch route from OSRM demo server.
    coordinates: List of (lat, lng) tuples. Order matters.
    Returns: {
        'geometry': 'polyline_string',
        'distance': meters,
        'duration': seconds,
        'waypoints': [...]
    }
    """
    if not coordinates or len(coordinates) < 2:
        return None

    # OSRM expects: {lon},{lat};{lon},{lat}...
    # Note: coordinates input is (lat, lng), OSRM needs (lng, lat)
    coords_str = ";".join([f"{lng},{lat}" for lat, lng in coordinates])
    
    # Use 'driving' profile on public demo server
    # For production, this should be an env var
    base_url = "http://router.project-osrm.org/route/v1/driving"
    
    url = f"{base_url}/{coords_str}?overview={overview}&geometries=geojson"
    
    try:
        # User-Agent is polite for OSM services
        headers = {'User-Agent': 'Bardakargo/1.0'}
        r = requests.get(url, headers=headers, timeout=5)
        
        if r.status_code == 200:
            data = r.json()
            if data['code'] == 'Ok' and data['routes']:
                route = data['routes'][0]
                return {
                    'geometry': route['geometry'], # GeoJSON LineString
                    'distance': route['distance'], # meters
                    'duration': route['duration'], # seconds
                    'legs': route.get('legs', [])
                }
    except Exception as e:
        print(f"OSRM Error: {e}")
        
    return None
