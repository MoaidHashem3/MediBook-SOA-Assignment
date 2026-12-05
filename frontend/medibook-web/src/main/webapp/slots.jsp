<%@ page import="com.google.gson.JsonArray" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="com.google.gson.JsonElement" %>
<%@ page import="java.util.Map" %>
<%@ page import="java.util.LinkedHashMap" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.ArrayList" %>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Available Slots - MediBook-T26</title>
    <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>

<header class="navbar">
    <div class="brand">MediBook-T26</div>

    <div class="nav-right">
        <a href="${pageContext.request.contextPath}/index.jsp">Doctors</a>
        <a class="btn btn-outline" href="${pageContext.request.contextPath}/logout">Logout</a>
    </div>
</header>

<main class="container">

    <a class="back-link" href="${pageContext.request.contextPath}/index.jsp">
        &larr; Back to doctors
    </a>

    <% if (request.getAttribute("error") != null) { %>

        <div class="alert alert-error">
            <%= request.getAttribute("error") %>
        </div>

    <% } else { %>

        <%
            JsonObject doctor = (JsonObject) request.getAttribute("doctor");
            JsonArray slots = (JsonArray) request.getAttribute("slots");
        %>

        <% if (doctor != null) { %>

            <section class="page-heading">
                <h1><%= doctor.get("name").getAsString() %></h1>
                <p>
                    <%= doctor.get("specialty").getAsString() %>
                    | Room <%= doctor.get("room").getAsString() %>
                </p>
            </section>

            <form action="${pageContext.request.contextPath}/slots"
                  method="get" class="filter-form">

                <input type="hidden" name="doctor_id"
                       value="<%= doctor.get("doctor_id").getAsInt() %>">

                <div class="form-group">
                    <label for="date">Filter by date</label>
                    <input type="date" id="date" name="date"
                           value="${selectedDate}">
                </div>

                <button type="submit" class="btn btn-primary">Filter</button>

                <a class="btn btn-outline"
                   href="${pageContext.request.contextPath}/slots?doctor_id=<%= doctor.get("doctor_id").getAsInt() %>">
                    Clear
                </a>
            </form>

            <%
                Map<String, List<JsonObject>> groupedSlots = new LinkedHashMap<>();

                if (slots != null) {
                    for (JsonElement element : slots) {
                        JsonObject slot = element.getAsJsonObject();

                        String slotDate = slot.get("slot_date").getAsString();

                        groupedSlots.computeIfAbsent(
                            slotDate, key -> new ArrayList<>()
                        ).add(slot);
                    }
                }

                if (groupedSlots.isEmpty()) {
            %>

                <div class="empty-state">
                    <h2>No available slots</h2>
                    <p>There are currently no available appointments for this doctor and date.</p>
                </div>

            <%
                } else {
                    for (Map.Entry<String, List<JsonObject>> entry : groupedSlots.entrySet()) {
            %>

                <section class="date-section">

                    <h2><%= entry.getKey() %></h2>

                    <div class="slot-grid">

                        <% for (JsonObject slot : entry.getValue()) { %>

                            <div class="slot-card">
                                <div class="slot-time">
                                    <%= slot.get("start_time").getAsString() %>
                                </div>

                                <span class="status-available">
                                    Available
                                </span>
                            </div>

                        <% } %>

                    </div>

                </section>

            <%
                    }
                }
            %>

        <% } %>

    <% } %>

</main>

</body>
</html>