let bookings = JSON.parse(localStorage.getItem("confirmedBookings")) || [];

const container = document.getElementById("bookingsContainer");
const sortSelect = document.getElementById("sortSelect");

function renderBookings() {

  container.innerHTML = "";

  if (bookings.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <h2>No Bookings Yet</h2>
        <p>You haven't made any bookings yet.</p>
        <a href="Car.html">Explore Vehicles</a>
      </div>
    `;
    return;
  }

  bookings.forEach((booking) => {

    const type = booking.type || (booking.vehicle.toLowerCase().includes("bike") ? "Bike" : "Car");

    const bookingCard = `
      <div class="booking-card">
        <div class="left-section">
          <img src="${booking.image}" class="booking-image">

          <div class="booking-info">
            <h2>${booking.vehicle}</h2>
            <p><strong>Rental:</strong> ${booking.pickup} to ${booking.returnDate}</p>
            <p><strong>Type:</strong> ${type}</p>
          </div>
        </div>

        <div class="right-section">
          <p class="price">₹${booking.total}</p>
          <p class="status">${booking.status || "Pending approval"}</p>
        </div>
      </div>
    `;

    container.innerHTML += bookingCard;
  });
}

function sortBookings(value) {

  if (value === "price") {
    bookings.sort((a, b) => a.total - b.total);
  }

  if (value === "date") {
    bookings.sort((a, b) =>
      new Date(a.pickup) - new Date(b.pickup)
    );
  }

  if (value === "name") {
    bookings.sort((a, b) =>
      a.vehicle.localeCompare(b.vehicle)
    );
  }

  if (value === "type") {
    bookings.sort((a, b) => {
      const typeA = (a.type || "").toLowerCase();
      const typeB = (b.type || "").toLowerCase();
      return typeA.localeCompare(typeB);
    });
  }

  renderBookings();
}

sortSelect.addEventListener("change", function () {
  sortBookings(this.value);
});

renderBookings();
