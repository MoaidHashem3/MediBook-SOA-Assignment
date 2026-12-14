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
    <div class="brand"><span class="brand-mark" aria-hidden="true"><svg class="icon" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span> MediBook-T26</div>

    <div class="nav-right">
        <a class="nav-link" href="${pageContext.request.contextPath}/index.jsp"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11 12 4l9 7"/><path d="M5 10v10h14V10M9 20v-6h6v6"/></svg> Doctors</a>
        <a class="btn btn-outline" href="${pageContext.request.contextPath}/logout">Logout</a>
    </div>
</header>

<main class="container">

    <a class="back-link" href="${pageContext.request.contextPath}/index.jsp">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg> Back to doctors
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
                <div class="eyebrow"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg> Choose a convenient time</div>
                <h1><%= doctor.get("name").getAsString() %></h1>
                <p>
                    <span class="specialty"><%= doctor.get("specialty").getAsString() %></span>
                    &nbsp; Room <%= doctor.get("room").getAsString() %>
                </p>
            </section>

            <form action="${pageContext.request.contextPath}/slots"
                  method="get" class="filter-form">

                <input type="hidden" name="doctor_id"
                       value="<%= doctor.get("doctor_id").getAsInt() %>">

                <div class="form-group">
                    <label for="date"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg> Filter by date</label>
                    <input type="date" id="date" name="date"
                           value="${selectedDate}">
                </div>

                <button type="submit" class="btn btn-primary"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16l-6 7v6l-4 2v-8L4 4Z"/></svg> Filter</button>

                <a class="btn btn-outline"
                   href="${pageContext.request.contextPath}/slots?doctor_id=<%= doctor.get("doctor_id").getAsInt() %>">
                    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v6h6"/></svg> Clear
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

                    <h2><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg> <%= entry.getKey() %></h2>

                    <div class="slot-grid">

                        <% for (JsonObject slot : entry.getValue()) { %>

                            <div class="slot-card">
                                <div class="slot-time">
                                    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>
                                    <%= slot.get("start_time").getAsString() %>
                                </div>

                                <% String status = slot.has("status") && !slot.get("status").isJsonNull()
                                        ? slot.get("status").getAsString() : ""; %>

                                <% if ("AVAILABLE".equalsIgnoreCase(status)) { %>
                                    <span class="status-available"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg> Available</span>
                                    <form action="${pageContext.request.contextPath}/quote" method="get">
                                        <input type="hidden" name="doctor_id"
                                               value="<%= doctor.get("doctor_id").getAsInt() %>">
                                        <input type="hidden" name="slot_id"
                                               value="<%= slot.get("slot_id").getAsInt() %>">
                                        <button type="submit" class="btn btn-primary"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14H3V6a2 2 0 0 1 2-2Z"/><path d="M8 14h3"/></svg> Select Slot</button>
                                    </form>
                                <% } else { %>
                                    <span class="status-unavailable">Unavailable</span>
                                <% } %>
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
