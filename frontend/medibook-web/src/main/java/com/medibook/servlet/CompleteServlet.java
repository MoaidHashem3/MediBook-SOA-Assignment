package com.medibook.servlet;

import com.medibook.client.ApiClient;
import com.medibook.config.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.Map;

@WebServlet("/complete")
public class CompleteServlet extends HttpServlet {
    @Override protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || !(session.getAttribute("patientId") instanceof Integer)) {
            response.sendRedirect(request.getContextPath() + "/login.jsp"); return;
        }
        Integer appointmentId = ServletSupport.positiveId(request.getParameter("appointment_id"));
        if (appointmentId == null) { ServletSupport.forwardError(request, response, "A valid appointment is required."); return; }
        try {
            ApiClient.put(AppConfig.get("appointment.service.url"),
                    "/api/appointments/" + appointmentId + "/complete", Map.of());
            redirect(request, response, "completed");
        } catch (ApiClient.ApiException e) {
            ServletSupport.forwardServiceError(request, response, e);
        } catch (Exception e) {
            ServletSupport.forwardUnavailable(request, response);
        }
    }
    private void redirect(HttpServletRequest request, HttpServletResponse response, String message) throws IOException {
        String doctor = request.getParameter("doctor_id"); String date = request.getParameter("date");
        String target = request.getContextPath() + "/doctor-dashboard?message=" + message;
        if (ServletSupport.positiveId(doctor) != null) target += "&doctor_id=" + doctor;
        if (date != null && date.matches("\\d{4}-\\d{2}-\\d{2}")) target += "&date=" + date;
        response.sendRedirect(target);
    }
}
