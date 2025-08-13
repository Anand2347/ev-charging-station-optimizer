import React, { useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import axios from 'axios';

// Custom icon for clicked point (red marker)
const clickedPointIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  shadowSize: [41, 41]
});

// Custom icon for optimal locations (green markers)
const optimalLocationIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  shadowSize: [41, 41]
});

function MapComponent() {
  const [markers, setMarkers] = useState([]);
  const [clickedPoint, setClickedPoint] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [center] = useState([37.7749, -122.4194]); // Default: San Francisco

  const LocationFinder = () => {
    useMapEvents({
      click: async (e) => {
        const lat = e.latlng.lat;
        const lon = e.latlng.lng;
        setClickedPoint({ lat, lon });
        setLoading(true);
        setError(null);
        try {
          const response = await axios.get(`/optimal-locations?lat=${lat}&lon=${lon}`);
          setMarkers(response.data);
          setLoading(false);
        } catch (error) {
          console.error('Error fetching locations:', error);
          setError('Failed to fetch optimal locations. Please try again.');
          setLoading(false);
        }
      },
    });
    return null;
  };

  return (
    <div>
      {loading && <p>Loading optimal locations...</p>}
      {error && <p style={{ color: 'red' }}>{error}</p>}
      <MapContainer center={center} zoom={12} style={{ height: '600px', width: '100%' }}>
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        <LocationFinder />
        {clickedPoint && (
          <Marker position={[clickedPoint.lat, clickedPoint.lon]} icon={clickedPointIcon}>
            <Popup>
              <b>Selected Point</b><br />
              Latitude: {clickedPoint.lat.toFixed(4)}<br />
              Longitude: {clickedPoint.lon.toFixed(4)}
            </Popup>
          </Marker>
        )}
        {markers.map((loc, idx) => (
          <Marker key={idx} position={[loc.lat, loc.lon]} icon={optimalLocationIcon}>
            <Popup>
              <b>Optimal Location #{idx + 1}</b><br />
              Suitability Score: {loc.predicted_score.toFixed(2)} / 10<br />
              Population Density: {loc.population_density} people/km²<br />
              Traffic Volume: {loc.traffic_volume} vehicles/day<br />
              Grid Capacity: {loc.grid_capacity} kW<br />
              Latitude: {loc.lat.toFixed(4)}<br />
              Longitude: {loc.lon.toFixed(4)}
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}

export default MapComponent;