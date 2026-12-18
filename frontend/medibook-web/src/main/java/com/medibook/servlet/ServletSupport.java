package com.medibook.servlet;

import com.google.gson.JsonElement;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import com.medibook.client.ApiClient;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

public final class ServletSupport {

    private ServletSupport() {
    }

    public static Integer positiveId(String value) {
        try {
            int id = Integer.parseInt(value);
            return id > 0 ? id : null;
        } catch (Exception e) {
            return null;
        }
    }

    private static String apiError(ApiClient.ApiException exception) {
        String body = exception.getResponseBody();
        if (body == null || body.isBlank()) {
            return connectionError();
        }

        try {
            JsonElement root = JsonParser.parseString(body);
            if (root.isJsonObject()) {
                JsonElement error = root.getAsJsonObject().get("error");
                if (error != null && error.isJsonObject()) {
                    JsonElement message = error.getAsJsonObject().get("message");
                    if (message != null && message.isJsonPrimitive() && message.getAsJsonPrimitive().isString()) {
                        return message.getAsString();
                    }
                }
            }
        } catch (JsonParseException ignored) {
            // The service did not return a usable JSON error.
        }
        return connectionError();
    }

    public static String connectionError() {
        return "This service is temporarily unavailable, please try again";
    }

    public static void forwardServiceError(HttpServletRequest request, HttpServletResponse response,
                                           ApiClient.ApiException exception)
            throws ServletException, IOException {
        int status = exception.getStatusCode();
        response.setStatus(status >= 400 && status < 600 ? status : HttpServletResponse.SC_BAD_GATEWAY);
        forwardError(request, response, apiError(exception));
    }

    public static void forwardUnavailable(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
        forwardError(request, response, connectionError());
    }

    public static void forwardError(HttpServletRequest request,
                                    HttpServletResponse response,
                                    String message)
            throws ServletException, IOException {
        request.setAttribute("error.message", message == null || message.isBlank()
                ? connectionError() : message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }
}
