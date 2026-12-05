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
    <div class="brand">MediBook-T26</div>

    <div class="nav-right">
        <span>Welcome, <%= session.getAttribute("patientName") %></span>
        <a class="btn btn-outline" href="${pageContext.request.contextPath}/logout">Logout</a>
    </div>
</header>

<main class="container">

    <section class="page-heading">
        <h1>Find Your Doctor</h1>
        <p>Browse our doctors and find an appointment that suits you.</p>
    </section>

    <form action="${pageContext.request.contextPath}/doctors"
          method="get" class="filter-form">

        <div class="form-group">
            <label for="specialty">Filter by specialty</label>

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

        <button type="submit" class="btn btn-primary">Search</button>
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

                <div class="doctor-icon">+</div>

                <h2><%= doctor.get("name").getAsString() %></h2>

                <span class="specialty">
                    <%= doctor.get("specialty").getAsString() %>
                </span>

                <p>
                    Room: <%= doctor.get("room").getAsString() %>
                </p>

                <p class="fee">
                    Consultation fee:
                    <%= doctor.get("consultation_fee").getAsString() %>
                </p>

                <a class="btn btn-primary"
                   href="${pageContext.request.contextPath}/slots?doctor_id=<%= doctor.get("doctor_id").getAsInt() %>">
                    View Available Slots
                </a>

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