document.addEventListener("DOMContentLoaded", function () {
  const mapElement = document.getElementById("map");

  if (!mapElement) return;

  // Initialize map
  const map = L.map("map").setView([12.9716, 77.5946], 13);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors"
  }).addTo(map);

  let marker;

  const latInput = document.getElementById("latitude");
  const lonInput = document.getElementById("longitude");

  // --- 1️⃣ Add marker by clicking (for Add Place page)
  if (latInput && lonInput) {
    map.on("click", function (e) {
      const { lat, lng } = e.latlng;
      latInput.value = lat.toFixed(6);
      lonInput.value = lng.toFixed(6);

      if (marker) marker.setLatLng(e.latlng);
      else marker = L.marker(e.latlng).addTo(map);
    });
  }

  // --- 2️⃣ Load existing places (for Map page)
  fetch("/api/places")
    .then((response) => response.json())
    .then((places) => {
      places.forEach((place) => {
        L.marker([place.latitude, place.longitude])
          .addTo(map)
          .bindPopup(
            `<b>${place.name}</b><br>${place.description}<br><i>Accessibility: ${place.accessibility || 'N/A'}</i>`
          );
      });
    })
    .catch((err) => console.error("Error loading places:", err));
});
