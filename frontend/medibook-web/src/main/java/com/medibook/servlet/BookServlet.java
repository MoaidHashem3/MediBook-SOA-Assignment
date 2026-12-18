package com.medibook.servlet;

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
import java.util.Map;

@WebServlet("/book")
public class BookServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");
        HttpSession session = request.getSession(false);
        Object patientValue = session == null ? null : session.getAttribute("patientId");
        Integer patientId = patientValue instanceof Integer ? (Integer) patientValue : null;
        Integer doctorId = ServletSupport.positiveId(request.getParameter("doctor_id"));
        Integer slotId = ServletSupport.positiveId(request.getParameter("slot_id"));
        String reason = request.getParameter("reason");

        if (patientId == null || patientId <= 0) {
            request.setAttribute("error", "Please log in before booking an appointment.");
        } else if (doctorId == null || slotId == null) {
            request.setAttribute("error", "A valid doctor and slot are required.");
        } else if (reason == null || reason.isBlank()) {
            request.setAttribute("error", "Please enter a reason for the appointment.");
        } else if (reason.trim().length() > 255) {
            request.setAttribute("error", "The reason must be 255 characters or fewer.");
        } else {
            try {
                var booking = JsonParser.parseString(ApiClient.post(
                        AppConfig.get("appointment.service.url"), "/api/appointments/book",
                        Map.of("patient_id", patientId, "doctor_id", doctorId,
                               "slot_id", slotId, "reason", reason.trim()))).getAsJsonObject();

                if (!booking.has("appointment_id") || !booking.has("invoice")) {
                    request.setAttribute("error", "The booking response was invalid. Please try again.");
                } else {
                    request.setAttribute("booking", booking);
                    request.getRequestDispatcher("/confirmation.jsp").forward(request, response);
                    return;
                }
            } catch (ApiClient.ApiException e) {
                ServletSupport.forwardServiceError(request, response, e);
                return;
            } catch (Exception e) {
                ServletSupport.forwardUnavailable(request, response);
                return;
            }
        }

        request.getRequestDispatcher("/book.jsp").forward(request, response);
    }
}
