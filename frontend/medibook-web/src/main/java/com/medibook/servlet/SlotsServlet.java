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

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;

@WebServlet("/slots")
public class SlotsServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request,
                         HttpServletResponse response)
            throws ServletException, IOException {

        String doctorId = request.getParameter("doctor_id");
        String date = request.getParameter("date");

        if (doctorId == null || !doctorId.matches("\\d+")) {
            response.sendError(HttpServletResponse.SC_BAD_REQUEST,
                    "A valid doctor ID is required.");
            return;
        }

        if (date != null && !date.isBlank()) {
            try {
                LocalDate.parse(date);
            } catch (Exception e) {
                request.setAttribute("error", "Invalid date format.");
                request.getRequestDispatcher("/slots.jsp")
                        .forward(request, response);
                return;
            }
        }

        String baseUrl = AppConfig.get("doctor.service.url");

if ("true".equalsIgnoreCase(AppConfig.get("demo.mode"))) {

    int id = Integer.parseInt(doctorId);

    if (id < 1 || id > 4) {
        request.setAttribute("error", "Doctor not found.");
        request.getRequestDispatcher("/slots.jsp")
                .forward(request, response);
        return;
    }

    String[] names = {
        "Dr. Mona Khaled",
        "Dr. Ahmed Hassan",
        "Dr. Sara Mohamed",
        "Dr. Omar Ali"
    };

    String[] specialties = {
        "Cardiology", "ENT", "Dermatology", "ENT"
    };

    String[] rooms = {
        "A-101", "B-202", "A-103", "B-204"
    };

    double[] fees = {600.00, 450.00, 500.00, 400.00};

    JsonObject doctor = new JsonObject();
    doctor.addProperty("doctor_id", id);
    doctor.addProperty("name", names[id - 1]);
    doctor.addProperty("specialty", specialties[id - 1]);
    doctor.addProperty("room", rooms[id - 1]);
    doctor.addProperty("consultation_fee", fees[id - 1]);

    String slotDate = (date == null || date.isBlank())
            ? "2026-12-27" : date;

    JsonArray slots = new JsonArray();

    String[] times = {"09:00", "10:30", "13:00"};

    for (int i = 0; i < times.length; i++) {
        JsonObject slot = new JsonObject();
        slot.addProperty("slot_id", i + 1);
        slot.addProperty("doctor_id", id);
        slot.addProperty("slot_date", slotDate);
        slot.addProperty("start_time", times[i]);
        slot.addProperty("status", "AVAILABLE");
        slots.add(slot);
    }

    request.setAttribute("doctor", doctor);
    request.setAttribute("slots", slots);
    request.setAttribute("selectedDate", date);

    request.getRequestDispatcher("/slots.jsp")
            .forward(request, response);
    return;
}

        try {
            
            String doctorResult = ApiClient.get(
                    baseUrl,
                    "/api/doctors/" + doctorId
            );

            JsonObject doctor = JsonParser.parseString(doctorResult)
                    .getAsJsonObject();

            
            String slotsEndpoint = "/api/doctors/" + doctorId + "/slots";

            if (date != null && !date.isBlank()) {
                slotsEndpoint += "?date=" +
                        URLEncoder.encode(date, StandardCharsets.UTF_8);
            }

            String slotsResult = ApiClient.get(baseUrl, slotsEndpoint);

            JsonArray slots = JsonParser.parseString(slotsResult)
                    .getAsJsonArray();

            request.setAttribute("doctor", doctor);
            request.setAttribute("slots", slots);
            request.setAttribute("selectedDate", date);

        } catch (ApiClient.ApiException e) {

            if (e.getStatusCode() == 404) {
                request.setAttribute(
                        "error",
                        "Doctor not found."
                );
            } else {
                request.setAttribute(
                        "error",
                        "Unable to retrieve appointment slots."
                );
            }

        } catch (Exception e) {
            request.setAttribute(
                    "error",
                    "The doctor service is currently unavailable."
            );
        }

        request.getRequestDispatcher("/slots.jsp")
                .forward(request, response);
    }
}