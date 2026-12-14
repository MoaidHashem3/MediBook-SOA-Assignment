<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="java.text.NumberFormat" %>
<%@ page import="java.util.Locale" %>
<%!
    private String esc(Object value) {
        if (value == null) return "";
        return String.valueOf(value).replace("&", "&amp;")
                .replace("<", "&lt;").replace(">", "&gt;")
                .replace("\"", "&quot;").replace("'", "&#39;");
    }
    private String text(JsonObject object, String key) {
        return object != null && object.has(key) && !object.get(key).isJsonNull()
                ? esc(object.get(key).getAsString()) : "";
    }
    private String money(JsonObject object, String key) {
        NumberFormat format = NumberFormat.getNumberInstance(Locale.US);
        format.setMinimumFractionDigits(2);
        format.setMaximumFractionDigits(2);
        return object != null && object.has(key) && !object.get(key).isJsonNull()
                ? format.format(object.get(key).getAsDouble()) : "0.00";
    }
%>
<% JsonObject booking = (JsonObject) request.getAttribute("booking");
   JsonObject doctor = booking != null && booking.has("doctor") ? booking.getAsJsonObject("doctor") : null;
   JsonObject slot = booking != null && booking.has("slot") ? booking.getAsJsonObject("slot") : null;
   JsonObject invoice = booking != null && booking.has("invoice") ? booking.getAsJsonObject("invoice") : null; %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Booking Confirmation - MediBook-T26</title>
    <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<header class="navbar">
    <div class="brand"><span class="brand-mark" aria-hidden="true"><svg class="icon" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span> MediBook-T26</div>
    <div class="nav-right"><a class="nav-link" href="${pageContext.request.contextPath}/logout"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 17l5-5-5-5M15 12H3M21 3v18"/></svg> Logout</a></div>
</header>
<main class="container">
    <% if (booking == null) { %>
        <div class="alert alert-error">The confirmation details are unavailable.</div>
    <% } else { %>
        <section class="page-heading confirmation-card">
            <div class="success-mark" aria-hidden="true"><svg class="icon" viewBox="0 0 24 24"><path d="m5 12 4 4L19 6"/></svg></div>
            <h1>Appointment confirmed</h1>
            <p>Your appointment has been booked successfully.</p>
            <div class="appointment-number"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4zM8 8h8M8 12h8M8 16h5"/></svg> Appointment #<%= text(booking, "appointment_id") %></div>
        </section>
        <section class="summary-card booking-card confirmation-card">
            <p><span class="status-confirmed"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg> <%= text(booking, "status") %></span></p>
            <div class="detail-grid">
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3v5a4 4 0 0 0 8 0V3M4 3h4M12 3h4M14 12a4 4 0 0 0 4 4h1a2 2 0 0 1 2 2v1"/><circle cx="21" cy="19" r="2"/></svg><div><span class="detail-label">Doctor</span><span class="detail-value"><%= text(doctor, "name") %></span></div></div>
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></svg><div><span class="detail-label">Room</span><span class="detail-value"><%= text(doctor, "room") %></span></div></div>
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg><div><span class="detail-label">Date</span><span class="detail-value"><%= text(slot, "slot_date") %></span></div></div>
                <div class="detail-item"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg><div><span class="detail-label">Time</span><span class="detail-value"><%= text(slot, "start_time") %></span></div></div>
            </div>
            <p class="quote-total"><span>Final amount due</span><strong><%= money(invoice, "total") %> EGP</strong></p>
            <% if ("FAILED".equalsIgnoreCase(text(booking, "notification"))) { %>
                <div class="alert alert-warning"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M10.3 3.7 2.5 17a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.7a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/></svg> Your booking succeeded, but the confirmation notification could not be sent.</div>
            <% } else { %>
                <div class="alert alert-success"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg> Confirmation notification: <strong><%= text(booking, "notification") %></strong></div>
            <% } %>
            <a class="btn btn-primary" href="${pageContext.request.contextPath}/doctors"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11 12 4l9 7"/><path d="M5 10v10h14V10M9 20v-6h6v6"/></svg> Back to doctors</a>
        </section>
    <% } %>
</main>
</body>
</html>
