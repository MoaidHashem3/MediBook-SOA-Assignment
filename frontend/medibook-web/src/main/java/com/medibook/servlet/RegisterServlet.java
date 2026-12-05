package com.medibook.servlet;

import com.medibook.client.ApiClient;
import com.medibook.config.AppConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        String name = request.getParameter("name");
        String email = request.getParameter("email");
        String phone = request.getParameter("phone");
        String password = request.getParameter("password");
        String insurance = request.getParameter("insurance_plan_code");

        if (name == null || email == null || phone == null ||
                password == null || name.isBlank() ||
                email.isBlank() || phone.isBlank() || password.isBlank()) {

            request.setAttribute("error", "Please fill in all required fields.");
            request.getRequestDispatcher("/register.jsp").forward(request, response);
            return;
        }

        Map<String, String> patientData = new HashMap<>();
        patientData.put("name", name);
        patientData.put("email", email);
        patientData.put("phone", phone);
        patientData.put("password", password);

        if (insurance != null && !insurance.isBlank()) {
            patientData.put("insurance_plan_code", insurance);
        }

        try {
            ApiClient.post(
                AppConfig.get("patient.service.url"),
                "/api/patients/register",
                patientData
            );

            response.sendRedirect(
                request.getContextPath() + "/login.jsp?registered=1"
            );

        } catch (ApiClient.ApiException e) {

            if (e.getStatusCode() == 409) {
                request.setAttribute("error", "This email is already registered.");
            } else if (e.getStatusCode() == 400) {
                request.setAttribute("error", "Please check your registration details.");
            } else if (e.getStatusCode() == 503) {
                request.setAttribute("error", "Registration service is currently unavailable.");
            } else {
                request.setAttribute("error", "Registration failed. Please try again.");
            }

            request.getRequestDispatcher("/register.jsp").forward(request, response);

        } catch (Exception e) {
            request.setAttribute(
                "error",
                "Unable to connect to the registration service. Please try again later."
            );

            request.getRequestDispatcher("/register.jsp").forward(request, response);
        }
    }
}