package com.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonParser;
import com.medibook.client.ApiClient;
import com.medibook.config.AppConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        String specialty = request.getParameter("specialty");

if ("true".equalsIgnoreCase(AppConfig.get("demo.mode"))) {

    String demoJson = """
        [
            {
                "doctor_id": 1,
                "name": "Dr. Mona Khaled",
                "specialty": "Cardiology",
                "consultation_fee": 600.00,
                "room": "A-101"
            },
            {
                "doctor_id": 2,
                "name": "Dr. Ahmed Hassan",
                "specialty": "ENT",
                "consultation_fee": 450.00,
                "room": "B-202"
            },
            {
                "doctor_id": 3,
                "name": "Dr. Sara Mohamed",
                "specialty": "Dermatology",
                "consultation_fee": 500.00,
                "room": "A-103"
            },
            {
                "doctor_id": 4,
                "name": "Dr. Omar Ali",
                "specialty": "ENT",
                "consultation_fee": 400.00,
                "room": "B-204"
            }
        ]
        """;

    JsonArray doctors = JsonParser.parseString(demoJson).getAsJsonArray();

    if (specialty != null && !specialty.isBlank()) {
        JsonArray filtered = new JsonArray();

        for (var element : doctors) {
            if (element.getAsJsonObject()
                    .get("specialty").getAsString()
                    .equalsIgnoreCase(specialty)) {
                filtered.add(element);
            }
        }

        doctors = filtered;
    }

    request.setAttribute("doctors", doctors);
    request.setAttribute("selectedSpecialty", specialty);

    request.getRequestDispatcher("/index.jsp")
            .forward(request, response);
    return;
}


        String endpoint = "/api/doctors";

        if (specialty != null && !specialty.isBlank()) {
            endpoint += "?specialty=" +
                    URLEncoder.encode(specialty, StandardCharsets.UTF_8);
        }

        try {
            String result = ApiClient.get(
                    AppConfig.get("doctor.service.url"),
                    endpoint
            );

            JsonArray doctors = JsonParser.parseString(result).getAsJsonArray();

            request.setAttribute("doctors", doctors);
            request.setAttribute("selectedSpecialty", specialty);

        } catch (ApiClient.ApiException e) {
            ServletSupport.forwardServiceError(request, response, e);
            return;
        } catch (Exception e) {
            ServletSupport.forwardUnavailable(request, response);
            return;
        }

        request.getRequestDispatcher("/index.jsp")
                .forward(request, response);
    }
}
