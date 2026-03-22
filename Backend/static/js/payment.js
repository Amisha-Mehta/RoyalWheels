const booking = JSON.parse(localStorage.getItem("pendingBooking") || "null");

if (!booking) {
  alert("No booking found.");
  window.location.href = "/Car.html";
}

if (booking) {
  document.getElementById("vehicleName").innerText = booking.vehicle || "";
  document.getElementById("pickup").innerText = booking.pickup || "";
  document.getElementById("return").innerText = booking.returnDate || "";
  document.getElementById("total").innerText = booking.total || "";
  document.getElementById("vehicleImage").src = booking.image || "";
}

function processPayment() {
  const method = document.querySelector("input[name='method']:checked");
  if (!method) {
    alert("Select a payment method.");
    return;
  }

  fetch("/api/bookings/create/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      vehicle_id: booking.vehicleId,
      customer_name: booking.customerName,
      customer_phone: booking.customerPhone,
      customer_email: booking.customerEmail,
      customer_address: booking.customerAddress,
      customer_lpu_id: booking.customerLpuId,
      customer_license_number: booking.customerLicenseNumber,
      customer_age: booking.customerAge,
      driving_license_doc: booking.drivingLicenseDoc,
      student_id_doc: booking.studentIdDoc,
      start_date: booking.pickup,
      end_date: booking.returnDate,
      total_price: booking.total
    })
  })
    .then(async (res) => {
      const text = await res.text();
      if (!res.ok) {
        throw new Error(text || "Booking failed");
      }
      return text ? JSON.parse(text) : {};
    })
    .then(() => {
      const confirmedBookings = JSON.parse(localStorage.getItem("confirmedBookings") || "[]");
      confirmedBookings.push({
        ...booking,
        status: "Pending approval"
      });
      localStorage.setItem("confirmedBookings", JSON.stringify(confirmedBookings));
      localStorage.removeItem("pendingBooking");
      alert("Booking placed successfully. Awaiting admin approval.");
      window.location.href = "/MyBooking.html";
    })
    .catch((error) => {
      alert(`Unable to place booking: ${error.message}`);
    });
}
