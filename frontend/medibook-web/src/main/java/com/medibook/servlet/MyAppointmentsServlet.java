package com.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.client.ApiClient;
import com.medibook.config.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        Object value = session == null ? null : session.getAttribute("patientId");
        Integer patientId = value instanceof Integer ? (Integer) value : null;
        if (patientId == null || patientId <= 0) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }
        try {
            JsonObject result = JsonParser.parseString(ApiClient.get(
                    AppConfig.get("patient.service.url"),
                    "/api/patients/" + patientId + "/appointments")).getAsJsonObject();
            JsonArray appointments = result.has("appointments")
                    ? result.getAsJsonArray("appointments") : new JsonArray();
            Map<Integer, JsonObject> doctors = new HashMap<>();
            Map<Integer, JsonObject> slots = new HashMap<>();
            for (var element : appointments) {
                JsonObject appointment = element.getAsJsonObject();
                enrich(appointment, "doctor_id", doctors, "doctor", "doctor.service.url", "/api/doctors/");
                enrich(appointment, "slot_id", slots, "slot", "doctor.service.url", "/api/slots/");
                Integer id = id(appointment, "appointment_id");
                if (id != null) {
                    String invoice = ApiClient.get(AppConfig.get("billing.service.url"),
                            "/api/billing/invoices/" + id);
                    JsonObject invoiceObject = JsonParser.parseString(invoice).getAsJsonObject();
                    appointment.add("invoice", invoiceObject);
                }
            }
            request.setAttribute("appointments", appointments);
            request.setAttribute("message", request.getParameter("message"));
            request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);
        } catch (ApiClient.ApiException e) {
            ServletSupport.forwardServiceError(request, response, e);
        } catch (Exception e) {
            ServletSupport.forwardUnavailable(request, response);
        }
    }

    private static Integer id(JsonObject object, String key) {
        return object.has(key) && object.get(key).isJsonPrimitive() ? object.get(key).getAsInt() : null;
    }

    private static void enrich(JsonObject appointment, String idKey, Map<Integer, JsonObject> cache,
                               String outputKey, String configKey, String path) throws Exception {
        Integer id = id(appointment, idKey);
        if (id == null) return;
        JsonObject value = cache.get(id);
        if (value == null) {
            value = JsonParser.parseString(ApiClient.get(AppConfig.get(configKey), path + id)).getAsJsonObject();
            cache.put(id, value);
        }
        appointment.add(outputKey, value);
    }
}
