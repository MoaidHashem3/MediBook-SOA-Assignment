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

@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        String email = request.getParameter("email");
        String password = request.getParameter("password");

        if (email == null || password == null ||
                email.isBlank() || password.isBlank()) {

            request.setAttribute("error", "Please enter your email and password.");
            request.getRequestDispatcher("/login.jsp").forward(request, response);
            return;
        }

        try {
            String result = ApiClient.post(
                AppConfig.get("patient.service.url"),
                "/api/patients/login",
                Map.of("email", email, "password", password)
            );

            JsonObject patient = JsonParser.parseString(result).getAsJsonObject();

            int patientId = patient.get("patient_id").getAsInt();
            String patientName = patient.get("name").getAsString();

            HttpSession oldSession = request.getSession(false);

            if (oldSession != null) {
                oldSession.invalidate();
            }

            HttpSession session = request.getSession(true);
            session.setAttribute("patientId", patientId);
            session.setAttribute("patientName", patientName);
            session.setMaxInactiveInterval(30 * 60);

            response.sendRedirect(request.getContextPath() + "/doctors");

        } catch (ApiClient.ApiException e) {

            if (e.getStatusCode() == 401) {
                request.setAttribute("error", "Invalid email or password.");
            } else if (e.getStatusCode() == 503) {
                request.setAttribute("error", "Login service is currently unavailable.");
            } else {
                request.setAttribute("error", "Login failed. Please try again.");
            }

            request.getRequestDispatcher("/login.jsp").forward(request, response);

        } catch (Exception e) {
            request.setAttribute(
                "error",
                "Unable to connect to the login service. Please try again later."
            );

            request.getRequestDispatcher("/login.jsp").forward(request, response);
        }
    }
}