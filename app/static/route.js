document.addEventListener('DOMContentLoaded', function () {
    // 1. Guard against Leaflet not being loaded
    if (typeof L === 'undefined') {
        // console.warn("L unavailable. Skipping map init.");
        return;
    }

    // 2. Guard against missing map container
    var mapElement = document.getElementById('map');
    if (!mapElement) {
        return;
    }

    // 3. Initialize Map
    var map = L.map('map').setView([39.0, 35.0], 6); // Default Turkey View

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        attribution: '© OpenStreetMap'
    }).addTo(map);

    // Hub Icons
    var hubIcon = L.divIcon({
        className: 'custom-div-icon',
        html: "<div style='background-color:#0d6efd; width:12px; height:12px; border-radius:50%; border:2px solid white;'></div>",
        iconSize: [12, 12],
        iconAnchor: [6, 6]
    });

    // Markers for all hubs
    if (typeof hubsData !== 'undefined') {
        hubsData.forEach(function (hub) {
            L.marker([hub.lat, hub.lng], { icon: hubIcon })
                .addTo(map)
                .bindPopup(`<b>${hub.name}</b><br>${hub.city}`);
        });
    }

    // Logic for clicking map to select target (Route Planner Page)
    var targetMarker = null;
    map.on('click', function (e) {
        // Only if form inputs exist (Route Page)
        var latInput = document.querySelector('input[name="target_lat"]');
        var lngInput = document.querySelector('input[name="target_lng"]');

        if (latInput && lngInput) {
            if (targetMarker) map.removeLayer(targetMarker);

            targetMarker = L.marker(e.latlng, {
                icon: L.divIcon({
                    className: 'target-icon',
                    html: '<i class="fas fa-map-marker-alt fa-2x text-danger"></i>',
                    iconSize: [24, 24],
                    iconAnchor: [12, 24]
                })
            }).addTo(map);

            latInput.value = e.latlng.lat;
            lngInput.value = e.latlng.lng;
        }
    });

    // Render Route if data exists
    if (typeof routeData !== 'undefined' && routeData) {
        var metric = routeData.metric;
        // Polyline Color
        var polyColor = (metric === 'DURATION') ? '#198754' : '#0d6efd'; // Green for time, Blue for distance

        // OSRM GeoJSON rendering
        if (routeData.osrm_geometry) {
            var routeLayer = L.geoJSON(routeData.osrm_geometry, {
                style: {
                    color: polyColor,
                    weight: 5,
                    opacity: 0.8
                }
            }).addTo(map);

            map.fitBounds(routeLayer.getBounds(), { padding: [50, 50] });

        } else if (routeData.path_coords && routeData.path_coords.length > 0) {
            // Fallback: Legacy simple polyline
            var coords = routeData.path_coords;

            // Draw Polyline
            var polyline = L.polyline(coords, {
                color: polyColor,
                weight: 5,
                opacity: 0.8,
                dashArray: (metric === 'DURATION' ? '10, 10' : null)
            }).addTo(map);

            map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
        }

        // Numbered Markers for Steps
        coords.forEach((c, idx) => {
            // Last point is target
            if (idx === coords.length - 1) return;

            var numIcon = L.divIcon({
                className: 'step-icon',
                html: `<div style="background:${polyColor}; color:white; width:24px; height:24px; border-radius:50%; text-align:center; line-height:24px; font-weight:bold; border:2px solid white;">${idx + 1}</div>`,
                iconSize: [24, 24],
                iconAnchor: [12, 12]
            });

            L.marker(c, { icon: numIcon }).addTo(map);
        });

        // Target Marker setup (for Courier Route View)
        var lastPt = coords[coords.length - 1];
        var endMarker = L.marker(lastPt, {
            icon: L.divIcon({
                className: 'target-icon',
                html: '<i class="fas fa-flag-checkered fa-2x text-danger"></i>',
                iconSize: [30, 30],
                iconAnchor: [5, 28]
            })
        }).addTo(map);

        endMarker.bindPopup("<b>HEDEF</b><br>Varış Noktası").openPopup();
    }
});
