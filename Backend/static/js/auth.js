function signup() {
  if (localStorage.getItem("activeRole") === "admin") {
    alert("Admin is currently logged in. Logout from admin first.");
    window.location.href = "/admin-login/";
    return;
  }

  // Get all input values
  const name = document.getElementById("name")?.value?.trim();
  const email = document.getElementById("email")?.value?.trim();
  const phone = document.getElementById("phone")?.value?.trim();
  const age = document.getElementById("age")?.value?.trim();
  const address = document.getElementById("address")?.value?.trim();
  const license = document.getElementById("license")?.value?.trim();
  const lpuId = document.getElementById("lpuId")?.value?.trim();
  const password = document.getElementById("password")?.value;

  // Validate required fields
  if (!name) {
    alert("Please enter your full name");
    return;
  }

  if (!email) {
    alert("Please enter your email address");
    return;
  }

  // Basic email validation
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(email)) {
    alert("Please enter a valid email address");
    return;
  }

  if (!password || password.length < 6) {
    alert("Please enter a password (minimum 6 characters)");
    return;
  }

  // Check if user already exists
  const existingUser = localStorage.getItem("customer");
  if (existingUser) {
    const existing = JSON.parse(existingUser);
    if (existing.email === email || existing.lpuId === lpuId) {
      alert("An account with this email or LPU ID already exists. Please login instead.");
      return;
    }
  }

  // Create user object
  const user = {
    name: name,
    email: email,
    phone: phone || "",
    age: age || "",
    address: address || "",
    license: license || "",
    lpuId: lpuId || "",
    password: password,
    profilePhoto: "" // Default empty, can be updated later
  };

  // Save user data
  try {
    localStorage.setItem("customer", JSON.stringify(user));
    alert("Signup successful! Please login.");
    window.location.href = "login.html";
  } catch (error) {
    alert("Error saving account. Please try again.");
    console.error("Signup error:", error);
  }
}

function login() {
  if (localStorage.getItem("activeRole") === "admin") {
    alert("Admin is currently logged in. Logout from admin first.");
    window.location.href = "/admin-login/";
    return;
  }

  const email = document.getElementById("loginEmail")?.value?.trim();
  const password = document.getElementById("loginPassword")?.value;

  if (!email) {
    alert("Please enter your email or LPU ID");
    return;
  }

  if (!password) {
    alert("Please enter your password");
    return;
  }

  const savedUser = JSON.parse(localStorage.getItem("customer") || "null");

  if (!savedUser) {
    alert("No account found. Please signup first.");
    return;
  }

  if (
    (email === savedUser.email || email === savedUser.lpuId) &&
    password === savedUser.password
  ) {
    localStorage.setItem("loggedCustomer", JSON.stringify(savedUser));
    localStorage.setItem("activeRole", "customer");
    alert("Login successful!");
    window.location.href = "Home_index.html";
  } else {
    alert("Invalid email/ID or password. Please try again.");
  }
}
