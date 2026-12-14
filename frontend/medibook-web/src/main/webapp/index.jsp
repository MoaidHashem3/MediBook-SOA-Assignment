<%@ page import="com.google.gson.JsonArray" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="com.google.gson.JsonElement" %>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Doctors - MediBook-T26</title>
    <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>

<header class="navbar">
    <div class="brand">
        <span class="brand-mark" aria-hidden="true">
            <svg class="icon" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>
        </span>
        MediBook-T26
    </div>

    <div class="nav-right">
        <span><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 21a8 8 0 0 0-16 0"/><circle cx="12" cy="7" r="4"/></svg> Welcome, <%= session.getAttribute("patientName") %></span>
        <a class="btn btn-outline" href="${pageContext.request.contextPath}/logout">Logout</a>
    </div>
</header>

<main class="container">

    <section class="page-heading">
        <div class="eyebrow"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3v5a4 4 0 0 0 8 0V3M4 3h4M12 3h4M14 12a4 4 0 0 0 4 4h1a2 2 0 0 1 2 2v1"/><circle cx="21" cy="19" r="2"/></svg> Trusted care, simpler booking</div>
        <h1>Find Your Doctor</h1>
        <p>Browse our doctors and find an appointment that suits you.</p>
    </section>

    <form action="${pageContext.request.contextPath}/doctors"
          method="get" class="filter-form">

        <div class="form-group">
            <label for="specialty"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg> Filter by specialty</label>

            <select name="specialty" id="specialty">
                <option value="">All Specialties</option>

                <option value="Cardiology">Cardiology</option>
                <option value="ENT">ENT</option>
                <option value="Dermatology">Dermatology</option>
                <option value="Neurology">Neurology</option>
                <option value="Pediatrics">Pediatrics</option>
                <option value="Orthopedics">Orthopedics</option>
            </select>
        </div>

        <button type="submit" class="btn btn-primary"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg> Search</button>
    </form>

    <% if (request.getAttribute("error") != null) { %>
        <div class="alert alert-error">
            <%= request.getAttribute("error") %>
        </div>
    <% } %>

    <section class="doctor-grid">

        <%
            JsonArray doctors = (JsonArray) request.getAttribute("doctors");

            if (doctors != null && doctors.size() > 0) {
                for (JsonElement element : doctors) {
                    JsonObject doctor = element.getAsJsonObject();
        %>

            <article class="doctor-card">

                <div class="doctor-icon" aria-hidden="true">
                    <svg class="icon" viewBox="0 0 24 24"><path d="M6 3v5a4 4 0 0 0 8 0V3M4 3h4M12 3h4M14 12a4 4 0 0 0 4 4h1a2 2 0 0 1 2 2v1"/><circle cx="21" cy="19" r="2"/></svg>
                </div>

                <h2><%= doctor.get("name").getAsString() %></h2>

                <span class="specialty">
                    <%= doctor.get("specialty").getAsString() %>
                </span>

                <p class="meta-row"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></svg> Room: <%= doctor.get("room").getAsString() %></p>

                <p class="meta-row fee">
                    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18M7 15h3"/></svg> Consultation fee:
                    <%= doctor.get("consultation_fee").getAsString() %>
                </p>

                <div class="card-action"><a class="btn btn-primary"
                   href="${pageContext.request.contextPath}/slots?doctor_id=<%= doctor.get("doctor_id").getAsInt() %>">
                    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/></svg> View Available Slots
                </a></div>

            </article>

        <%
                }
            } else if (doctors != null) {
        %>

            <div class="empty-state">
                <h2>No doctors found</h2>
                <p>Try selecting another specialty.</p>
            </div>

        <% } %>

    </section>

</main>

</body>
</html>
