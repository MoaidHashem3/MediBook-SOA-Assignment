package com.medibook.servlet;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.client.ApiClient;
import com.medibook.config.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.Map;

@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {
    @Override protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        Integer patientId = session != null && session.getAttribute("patientId") instanceof Integer
                ? (Integer) session.getAttribute("patientId") : null;
        Integer appointmentId = ServletSupport.positiveId(request.getParameter("appointment_id"));
        if (patientId == null || appointmentId == null) {
            ServletSupport.forwardError(request, response, "A valid appointment is required."); return;
        }
        try {
            JsonObject appointment = JsonParser.parseString(ApiClient.get(
                    AppConfig.get("appointment.service.url"), "/api/appointments/" + appointmentId)).getAsJsonObject();
            if (!appointment.has("patient_id") || appointment.get("patient_id").getAsInt() != patientId) {
                ServletSupport.forwardError(request, response, "You cannot cancel this appointment."); return;
            }
            if (!"CONFIRMED".equalsIgnoreCase(appointment.has("status") ? appointment.get("status").getAsString() : "")) {
                ServletSupport.forwardError(request, response, "Only confirmed appointments can be cancelled."); return;
            }
            ApiClient.put(AppConfig.get("appointment.service.url"),
                    "/api/appointments/" + appointmentId + "/cancel", Map.of());
            response.sendRedirect(request.getContextPath() + "/my-appointments?message=cancelled");
        } catch (ApiClient.ApiException e) {
            ServletSupport.forwardServiceError(request, response, e);
        } catch (Exception e) {
            ServletSupport.forwardUnavailable(request, response);
        }
    }
}
