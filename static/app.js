
const API = "/api";

let courts = [];
let selectedStartHour = null;
let currentUser = null;
let currentQuote = null;

const $ = (id) => document.getElementById(id);

function showMessage(message, isError = false) {
    $("message").textContent = message;
    $("message").style.color = isError ? "#b42318" : "#17634f";
}

async function apiRequest(path, options = {}) {
    const response = await fetch(API + path, {
        credentials: "same-origin",
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || data.error || "Something went wrong");
    }

    return data;
}

function showAuth() {
    $("authSection").hidden = false;
    $("bookingSection").hidden = true;
    $("myBookingsSection").hidden = true;
    $("staffSection").hidden = true;
}

function showDashboard() {
    $("authSection").hidden = true;
    $("bookingSection").hidden = false;
    $("myBookingsSection").hidden = false;
    $("logoutButton").hidden = false;

    $("userSection").innerHTML =
        `<span>Welcome, ${escapeHTML(currentUser.name)}</span>`;

    if (currentUser.role === "staff") {
        $("staffSection").hidden = false;
    } else {
        $("staffSection").hidden = true;
    }

    loadBookings();
    loadCourts();
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

// Switch between login and registration
$("showLogin").addEventListener("click", () => {
    $("loginForm").hidden = false;
    $("registerForm").hidden = true;
});

$("showRegister").addEventListener("click", () => {
    $("loginForm").hidden = true;
    $("registerForm").hidden = false;
});

// Registration
$("registerFormElement").addEventListener("submit", async (event) => {
    event.preventDefault();

    try {
        const data = await apiRequest("/register", {
            method: "POST",
            body: JSON.stringify({
                name: $("registerName").value.trim(),
                email: $("registerEmail").value.trim(),
                password: $("registerPassword").value
            })
        });

        showMessage(data.message || "Registration successful. Please login.");

        $("registerFormElement").reset();
        $("loginForm").hidden = false;
        $("registerForm").hidden = true;

    } catch (error) {
        showMessage(error.message, true);
    }
});

// Login
$("loginFormElement").addEventListener("submit", async (event) => {
    event.preventDefault();

    try {
        const data = await apiRequest("/login", {
            method: "POST",
            body: JSON.stringify({
                email: $("loginEmail").value.trim(),
                password: $("loginPassword").value
            })
        });

        currentUser = data.user;

        $("loginFormElement").reset();

        showMessage("Login successful!");
        showDashboard();

    } catch (error) {
        showMessage(error.message, true);
    }
});

// Load current user when page opens
async function checkLogin() {
    try {
        const data = await apiRequest("/me");
        currentUser = data.user;
        showDashboard();
    } catch {
        currentUser = null;
        showAuth();
        $("loginForm").hidden = false;
        $("registerForm").hidden = true;
        $("logoutButton").hidden = true;
        $("userSection").innerHTML =
            '<button id="showLogin">Login</button>' +
            '<button id="showRegister">Register</button>';

        $("showLogin").addEventListener("click", () => {
            $("loginForm").hidden = false;
            $("registerForm").hidden = true;
        });

        $("showRegister").addEventListener("click", () => {
            $("loginForm").hidden = true;
            $("registerForm").hidden = false;
        });
    }
}

// Load courts
async function loadCourts() {
    try {
        const data = await apiRequest("/courts");
        courts = data.courts || [];

        filterCourts();

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Filter courts by sport
$("sportSelect").addEventListener("change", filterCourts);

function filterCourts() {
    const sport = $("sportSelect").value;

    const filtered = courts.filter(court =>
        !sport || court.sport === sport
    );

    $("courtSelect").innerHTML =
        '<option value="">Choose a court</option>';

    filtered.forEach(court => {
        const option = document.createElement("option");
        option.value = court.id;
        option.textContent =
            `${court.name} - ₹${court.price_per_hour}/hour`;

        $("courtSelect").appendChild(option);
    });

    $("slotsContainer").innerHTML = "";
    selectedStartHour = null;
    currentQuote = null;
}

// Load available slots
async function loadSlots() {
    const courtId = $("courtSelect").value;
    const date = $("bookingDate").value;

    $("slotsContainer").innerHTML = "";
    selectedStartHour = null;
    currentQuote = null;

    if (!courtId || !date) return;

    try {
        const data = await apiRequest(
            `/courts/${courtId}/slots?date=${encodeURIComponent(date)}`
        );

        const slots = data.slots || [];

        slots.forEach(slot => {
            const button = document.createElement("button");
            const hour = Number(slot.start_hour);

            button.type = "button";
            button.className = "slot-button";
            button.textContent =
                `${String(hour).padStart(2, "0")}:00`;

            if (!slot.available) {
                button.disabled = true;
                button.classList.add("booked");
                button.textContent += " Booked";
            } else {
                button.addEventListener("click", () => {
                    document.querySelectorAll(".slot-button.selected")
                        .forEach(item => item.classList.remove("selected"));

                    button.classList.add("selected");
                    selectedStartHour = hour;
                    currentQuote = null;
                    $("quoteDetails").textContent =
                        "Click Get Price to view the booking amount.";
                });
            }

            $("slotsContainer").appendChild(button);
        });

    } catch (error) {
        showMessage(error.message, true);
    }
}

$("courtSelect").addEventListener("change", loadSlots);
$("bookingDate").addEventListener("change", loadSlots);

// Get price quote
$("getQuote").addEventListener("click", async () => {
    const courtId = $("courtSelect").value;
    const date = $("bookingDate").value;
    const hours = Number($("duration").value);

    if (!courtId || !date || selectedStartHour === null) {
        showMessage("Please select a court, date and time slot.", true);
        return;
    }

    try {
        const data = await apiRequest("/quote", {
            method: "POST",
            body: JSON.stringify({
                court_id: Number(courtId),
                date: date,
                start_hour: selectedStartHour,
                hours: hours
            })
        });

        currentQuote = data.price_details;

        const p = currentQuote;

        $("quoteDetails").innerHTML = `
            <p>Base Amount: ₹${p.base_amount}</p>
            <p>Peak Charge: ₹${p.peak_amount}</p>
            <p>Weekend Charge: ₹${p.weekend_amount}</p>
            <p>Subtotal: ₹${p.subtotal}</p>
            <p>GST: ₹${p.gst}</p>
            <h3>Total Amount: ₹${p.total}</h3>
        `;

        showMessage("Price calculated successfully.");

    } catch (error) {
        currentQuote = null;
        showMessage(error.message, true);
    }
});

// Confirm booking
$("confirmBooking").addEventListener("click", async () => {
    const courtId = $("courtSelect").value;
    const date = $("bookingDate").value;
    const hours = Number($("duration").value);

    if (!courtId || !date || selectedStartHour === null) {
        showMessage("Please select a court, date and time slot.", true);
        return;
    }

    if (!currentQuote) {
        showMessage("Please get the price quote first.", true);
        return;
    }

    try {
        const data = await apiRequest("/bookings", {
            method: "POST",
            body: JSON.stringify({
                court_id: Number(courtId),
                date: date,
                start_hour: selectedStartHour,
                hours: hours
            })
        });

        showMessage(data.message || "Booking successful!");

        selectedStartHour = null;
        currentQuote = null;
        $("quoteDetails").textContent = "Your booking is confirmed.";

        await loadSlots();
        await loadBookings();

    } catch (error) {
        showMessage(error.message, true);
        await loadSlots();
    }
});

// Load customer bookings
async function loadBookings() {
    try {
        const data = await apiRequest("/bookings");
        const bookings = data.bookings || [];

        $("myBookings").innerHTML = "";

        if (bookings.length === 0) {
            $("myBookings").textContent = "No bookings found.";
            return;
        }

        bookings.forEach(booking => {
            const div = document.createElement("div");
            div.className = "booking-card";

            div.innerHTML = `
                <p><strong>${escapeHTML(booking.court)}</strong></p>
                <p>Date: ${escapeHTML(booking.date || booking.play_date)}</p>
                <p>Start: ${escapeHTML(booking.start_hour)}:00</p>
                <p>Duration: ${escapeHTML(booking.hours)} hour(s)</p>
                <p>Amount: ₹${escapeHTML(booking.amount)}</p>
                <p>Status: ${escapeHTML(booking.status)}</p>
            `;

            if (booking.status === "booked") {
                const cancelButton = document.createElement("button");
                cancelButton.textContent = "Cancel Booking";
                cancelButton.addEventListener("click", () =>
                    cancelBooking(booking.id)
                );
                div.appendChild(cancelButton);
            }

            $("myBookings").appendChild(div);
        });

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Cancel booking
async function cancelBooking(bookingId) {
    if (!confirm("Are you sure you want to cancel this booking?")) {
        return;
    }

    try {
        const data = await apiRequest(
            `/bookings/${bookingId}/cancel`,
            { method: "POST" }
        );

        showMessage(data.message || "Booking cancelled.");
        loadBookings();

        if ($("courtSelect").value && $("bookingDate").value) {
            loadSlots();
        }

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Staff: view all bookings for selected date
$("loadStaffBookings").addEventListener("click", async () => {
    const date = $("staffDate").value;

    if (!date) {
        showMessage("Please select a date.", true);
        return;
    }

    try {
        const data = await apiRequest(
            `/bookings?date=${encodeURIComponent(date)}`
        );

        const bookings = data.bookings || [];
        $("staffBookings").innerHTML = "";

        if (bookings.length === 0) {
            $("staffBookings").textContent = "No bookings for this date.";
            return;
        }

        bookings.forEach(booking => {
            const div = document.createElement("div");
            div.className = "booking-card";

            div.innerHTML = `
                <p><strong>${escapeHTML(booking.court)}</strong></p>
                <p>Customer: ${escapeHTML(booking.customer_name || booking.name || "")}</p>
                <p>Email: ${escapeHTML(booking.email || "")}</p>
                <p>Time: ${escapeHTML(booking.start_hour)}:00</p>
                <p>Duration: ${escapeHTML(booking.hours)} hour(s)</p>
                <p>Amount: ₹${escapeHTML(booking.amount)}</p>
                <p>Status: ${escapeHTML(booking.status)}</p>
            `;

            $("staffBookings").appendChild(div);
        });

    } catch (error) {
        showMessage(error.message, true);
    }
});

// Logout
$("logoutButton").addEventListener("click", async () => {
    try {
        await apiRequest("/logout", { method: "POST" });

        currentUser = null;
        selectedStartHour = null;
        currentQuote = null;

        $("logoutButton").hidden = true;
        $("userSection").innerHTML =
            '<button id="showLogin">Login</button>' +
            '<button id="showRegister">Register</button>';

        $("showLogin").addEventListener("click", () => {
            $("loginForm").hidden = false;
            $("registerForm").hidden = true;
        });

        $("showRegister").addEventListener("click", () => {
            $("loginForm").hidden = true;
            $("registerForm").hidden = false;
        });

        showAuth();
        $("loginForm").hidden = false;
        $("registerForm").hidden = true;

        showMessage("Logout successful.");

    } catch (error) {
        showMessage(error.message, true);
    }
});

// Initial setup
$("loginForm").hidden = false;
$("registerForm").hidden = true;
checkLogin();

