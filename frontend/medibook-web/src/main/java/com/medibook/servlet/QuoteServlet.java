package com.medibook.servlet;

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
import java.util.Map;

@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        HttpSession session = request.getSession(false);
        Object patientValue = session == null ? null : session.getAttribute("patientId");
        Integer patientId = patientValue instanceof Integer ? (Integer) patientValue : null;
        Integer doctorId = ServletSupport.positiveId(request.getParameter("doctor_id"));
        Integer slotId = ServletSupport.positiveId(request.getParameter("slot_id"));

        if (patientId == null || patientId <= 0) {
            request.setAttribute("error", "Please log in before booking an appointment.");
            request.getRequestDispatcher("/book.jsp").forward(request, response);
            return;
        }
        if (doctorId == null || slotId == null) {
            request.setAttribute("error", "A valid doctor and slot are required.");
            request.getRequestDispatcher("/book.jsp").forward(request, response);
            return;
        }

        try {
            JsonObject doctor = JsonParser.parseString(ApiClient.get(
                    AppConfig.get("doctor.service.url"), "/api/doctors/" + doctorId)).getAsJsonObject();
            JsonObject slot = JsonParser.parseString(ApiClient.get(
                    AppConfig.get("doctor.service.url"), "/api/slots/" + slotId)).getAsJsonObject();

            if (!slot.has("doctor_id") || slot.get("doctor_id").getAsInt() != doctorId) {
                request.setAttribute("error", "The selected slot does not belong to this doctor.");
                request.getRequestDispatcher("/book.jsp").forward(request, response);
                return;
            }
            if (!slot.has("status") || !"AVAILABLE".equalsIgnoreCase(slot.get("status").getAsString())) {
                request.setAttribute("error", "This slot is no longer available. Please choose another slot.");
                request.getRequestDispatcher("/book.jsp").forward(request, response);
                return;
            }

            JsonObject quote = JsonParser.parseString(ApiClient.post(
                    AppConfig.get("billing.service.url"), "/api/billing/quote",
                    Map.of("patient_id", patientId, "doctor_id", doctorId))).getAsJsonObject();

            request.setAttribute("doctor", doctor);
            request.setAttribute("slot", slot);
            request.setAttribute("quote", quote);
        } catch (ApiClient.ApiException e) {
            ServletSupport.forwardServiceError(request, response, e);
            return;
        } catch (Exception e) {
            ServletSupport.forwardUnavailable(request, response);
            return;
        }

        request.getRequestDispatcher("/book.jsp").forward(request, response);
    }
}
