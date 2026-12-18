<%@ page import="com.medibook.view.View" %>
<%@ page import="com.google.gson.JsonObject" %>
<% JsonObject doctor = (JsonObject) request.getAttribute("doctor");
   JsonObject slot = (JsonObject) request.getAttribute("slot");
   JsonObject quote = (JsonObject) request.getAttribute("quote"); %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Book Appointment - <%= View.clinicName() %></title>
    <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<%@ include file="/WEB-INF/jspf/navigation.jspf" %>
<main class="container">
    <a class="back-link" href="${pageContext.request.contextPath}/index.jsp"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg> Back to doctors</a>
    <% if (request.getAttribute("error") != null) { %>
        <div class="alert alert-error"><%= View.html(request.getAttribute("error")) %></div>
    <% } else if (doctor == null || slot == null || quote == null) { %>
        <div class="alert alert-error">A valid quote is required before confirming a booking.</div>
    <% } else { %>
        <section class="page-heading">
            <div class="eyebrow"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg> Review your appointment</div>
            <h1>Confirm your appointment</h1>
            <p>Review the appointment details and quote before booking.</p>
        </section>
        <section class="summary-card booking-card">
            <h2><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3v5a4 4 0 0 0 8 0V3M4 3h4M12 3h4M14 12a4 4 0 0 0 4 4h1a2 2 0 0 1 2 2v1"/><circle cx="21" cy="19" r="2"/></svg> <%= View.text(doctor, "name") %></h2>
            <span class="specialty"><%= View.text(doctor, "specialty") %></span>
            <div class="detail-grid">
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></svg><div><span class="detail-label">Room</span><span class="detail-value"><%= View.text(doctor, "room") %></span></div></div>
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg><div><span class="detail-label">Appointment date</span><span class="detail-value"><%= View.text(slot, "slot_date") %></span></div></div>
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg><div><span class="detail-label">Appointment time</span><span class="detail-value"><%= View.text(slot, "start_time") %></span></div></div>
            </div>

            <div class="quote-summary">
                <div class="quote-line"><span>Consultation fee</span><strong><%= View.money(quote, "consultation_fee") %></strong></div>
                <div class="quote-line discount"><span>Loyalty discount</span><strong>- <%= View.money(quote, "loyalty_discount") %></strong></div>
                <div class="quote-line"><span>Insurance plan</span><strong><%= quote.has("insurance_plan") && !quote.get("insurance_plan").isJsonNull()
                        ? View.text(quote, "insurance_plan") : "None" %></strong></div>
                <div class="quote-line coverage"><span>Insurance coverage</span><strong>- <%= View.money(quote, "insurance_covered") %></strong></div>
                <div class="quote-line"><span>Booking fee</span><strong><%= View.money(quote, "booking_fee") %></strong></div>
                <div class="quote-total"><span>Total amount to pay</span><strong><%= View.money(quote, "total") %></strong></div>
            </div>

            <form action="${pageContext.request.contextPath}/book" method="post" id="booking-form">
                <input type="hidden" name="doctor_id" value="<%= View.text(doctor, "doctor_id") %>">
                <input type="hidden" name="slot_id" value="<%= View.text(slot, "slot_id") %>">
                <div class="form-group">
                    <label for="reason"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4zM8 8h8M8 12h8M8 16h5"/></svg> Reason for appointment</label>
                    <textarea id="reason" name="reason" maxlength="255" required></textarea>
                </div>
                <button type="submit" class="btn btn-primary" id="confirm-button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg> Confirm Booking</button>
            </form>
        </section>
    <% } %>
</main>
<script>
    const form = document.getElementById('booking-form');
    if (form) form.addEventListener('submit', function () {
        const button = document.getElementById('confirm-button');
        button.disabled = true;
        button.textContent = 'Booking...';
    });
</script>
</body>
</html>
