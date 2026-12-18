package com.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.client.ApiClient;
import com.medibook.config.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.HashMap;
import java.util.Map;

@WebServlet("/doctor-dashboard")
public class DoctorDashboardServlet extends HttpServlet {
    @Override protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        try {
            JsonArray doctors = JsonParser.parseString(ApiClient.get(
                    AppConfig.get("doctor.service.url"), "/api/doctors")).getAsJsonArray();
            String doctorParam = request.getParameter("doctor_id");
            String date = request.getParameter("date");
            Integer doctorId = doctorParam == null || doctorParam.isBlank()
                    ? null : ServletSupport.positiveId(doctorParam);
            if (doctorParam != null && doctorId == null) {
                ServletSupport.forwardError(request, response, "Please select a valid doctor."); return;
            }
            if (date != null && !date.isBlank()) {
                try { LocalDate.parse(date); } catch (Exception e) {
                    ServletSupport.forwardError(request, response, "Please select a valid date."); return;
                }
            }
            JsonArray appointments = new JsonArray();
            if (doctorId != null && date != null && !date.isBlank()) {
                String endpoint = "/api/appointments?doctor_id=" + doctorId + "&date="
                        + URLEncoder.encode(date, StandardCharsets.UTF_8);
                JsonElement result = JsonParser.parseString(ApiClient.get(
                        AppConfig.get("appointment.service.url"), endpoint));
                appointments = result.isJsonObject() && result.getAsJsonObject().has("appointments")
                        ? result.getAsJsonObject().getAsJsonArray("appointments") : result.getAsJsonArray();
                Map<Integer, JsonObject> patients = new HashMap<>();
                Map<Integer, JsonObject> slots = new HashMap<>();
                for (JsonElement element : appointments) {
                    JsonObject appointment = element.getAsJsonObject();
                    enrich(appointment, "patient_id", patients, "patient", "patient.service.url", "/api/patients/");
                    enrich(appointment, "slot_id", slots, "slot", "doctor.service.url", "/api/slots/");
                }
            }
            request.setAttribute("doctors", doctors);
            request.setAttribute("appointments", appointments);
            request.setAttribute("selectedDoctorId", doctorId);
            request.setAttribute("selectedDate", date);
            request.setAttribute("message", request.getParameter("message"));
            request.getRequestDispatcher("/doctor.jsp").forward(request, response);
        } catch (ApiClient.ApiException e) {
            ServletSupport.forwardServiceError(request, response, e);
        } catch (Exception e) {
            ServletSupport.forwardUnavailable(request, response);
        }
    }
    private static void enrich(JsonObject appointment, String idKey, Map<Integer, JsonObject> cache,
                               String outputKey, String configKey, String path) throws Exception {
        if (!appointment.has(idKey) || appointment.get(idKey).isJsonNull()) return;
        int id = appointment.get(idKey).getAsInt();
        JsonObject value = cache.get(id);
        if (value == null) {
            value = JsonParser.parseString(ApiClient.get(AppConfig.get(configKey), path + id)).getAsJsonObject();
            cache.put(id, value);
        }
        appointment.add(outputKey, value);
    }
}
