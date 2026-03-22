let activeVehicle = {
  vehicleId: 0,
  vehicle: "BMW X7",
  image: "../assets/BMW.png",
  pricePerDay: 4000,
  type: "Car"
};

function attachNavbarActions() {
  const adminBtn = document.querySelector(".nav-actions .btn-outline");
  const loginBtn = document.querySelector(".nav-actions .btn-primary");

  adminBtn?.addEventListener("click", () => {
    window.location.href = "/admin-login/";
  });

  loginBtn?.addEventListener("click", () => {
    window.location.href = "/login.html";
  });
}

function populateVehicle() {
  const selected = JSON.parse(localStorage.getItem("selectedVehicle") || "null");
  if (selected && selected.vehicle && selected.pricePerDay) {
    activeVehicle = selected;
  }

  const imageEl = document.querySelector(".vehicle-image");
  const titleEl = document.querySelector(".vehicle-title");
  const priceEl = document.querySelector(".booking-box .price");

  if (imageEl) {
    imageEl.src = activeVehicle.image;
    imageEl.alt = activeVehicle.vehicle;
  }

  if (titleEl) {
    titleEl.textContent = activeVehicle.vehicle;
  }

  if (priceEl) {
    priceEl.innerHTML = `Rs ${activeVehicle.pricePerDay} <span>/ day</span>`;
  }
}

function calculateTotal() {
  const pickup = document.getElementById("pickup");
  const returnDate = document.getElementById("return");
  const totalPrice = document.getElementById("totalPrice");
  if (!pickup || !returnDate || !totalPrice) {
    return;
  }

  if (!pickup.value || !returnDate.value) {
    totalPrice.textContent = "0";
    return;
  }

  const start = new Date(pickup.value);
  const end = new Date(returnDate.value);
  const days = (end - start) / (1000 * 60 * 60 * 24);

  if (days > 0) {
    totalPrice.textContent = String(days * activeVehicle.pricePerDay);
  } else {
    totalPrice.textContent = "0";
  }
}

function handleBooking() {
  const pickup = document.getElementById("pickup");
  const returnDate = document.getElementById("return");
  if (!pickup || !returnDate) {
    return;
  }

  if (!activeVehicle.vehicleId) {
    alert("Vehicle data not found. Please book again from Cars/Bikes page.");
    return;
  }

  const user = JSON.parse(localStorage.getItem("loggedCustomer") || "null");
  if (!user) {
    alert("Please login as user first.");
    window.location.href = "/login.html";
    return;
  }

  if (
    !user.name ||
    !user.phone ||
    !user.email ||
    !user.address ||
    !user.lpuId ||
    !user.license ||
    !user.age
  ) {
    alert("Please complete your profile details before booking.");
    window.location.href = "/profile.html";
    return;
  }

  if (!user.drivingLicenseDoc || !user.studentIdDoc) {
    alert("Please upload Driving License and College ID Card in Profile before booking.");
    window.location.href = "/profile.html";
    return;
  }

  if (!pickup.value || !returnDate.value) {
    alert("Please select pickup and return dates.");
    return;
  }

  const days = (new Date(returnDate.value) - new Date(pickup.value)) / (1000 * 60 * 60 * 24);
  if (days <= 0) {
    alert("Return date must be after pickup date.");
    return;
  }

  const bookingData = {
    vehicleId: activeVehicle.vehicleId,
    vehicle: activeVehicle.vehicle,
    image: activeVehicle.image,
    type: activeVehicle.type || "Car",
    customerName: String(user.name).trim(),
    customerPhone: String(user.phone).trim(),
    customerEmail: String(user.email).trim(),
    customerAddress: String(user.address).trim(),
    customerLpuId: String(user.lpuId).trim(),
    customerLicenseNumber: String(user.license).trim(),
    customerAge: Number(user.age),
    drivingLicenseDoc: user.drivingLicenseDoc,
    studentIdDoc: user.studentIdDoc,
    pricePerDay: activeVehicle.pricePerDay,
    pickup: pickup.value,
    returnDate: returnDate.value,
    total: days * activeVehicle.pricePerDay
  };

  localStorage.setItem("pendingBooking", JSON.stringify(bookingData));
  window.location.href = "/payment.html";
}

// Set minimum date to today for all date inputs
function setMinDateToToday() {
  const today = new Date().toISOString().split('T')[0];
  const allDateInputs = document.querySelectorAll('input[type="date"]');
  
  allDateInputs.forEach(input => {
    input.setAttribute('min', today);
  });
}

// Set return date minimum based on pickup date
function setupDateValidation() {
  const pickup = document.getElementById("pickup");
  const returnDate = document.getElementById("return");
  
  if (pickup && returnDate) {
    pickup.addEventListener('change', () => {
      if (pickup.value) {
        // Set return date minimum to pickup date
        returnDate.setAttribute('min', pickup.value);
        
        // If return date is before pickup date, clear it
        if (returnDate.value && returnDate.value < pickup.value) {
          returnDate.value = '';
          calculateTotal(); // Recalculate total
        }
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if (localStorage.getItem("activeRole") === "admin") {
    alert("Admin session is active. Logout admin first to book as user.");
    window.location.href = "/admin-login/";
    return;
  }

  attachNavbarActions();
  populateVehicle();
  
  // Set minimum dates
  setMinDateToToday();
  setupDateValidation();

  const pickup = document.getElementById("pickup");
  const returnDate = document.getElementById("return");
  const bookBtn = document.querySelector(".booking-box .book-btn");

  pickup?.addEventListener("change", calculateTotal);
  returnDate?.addEventListener("change", calculateTotal);
  bookBtn?.addEventListener("click", handleBooking);
});
