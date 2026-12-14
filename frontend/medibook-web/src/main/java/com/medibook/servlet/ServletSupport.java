package com.medibook.servlet;

import com.google.gson.JsonParser;
import com.medibook.client.ApiClient;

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

    public static String apiError(ApiClient.ApiException e) {
        if (e.getStatusCode() == 503) {
            return "This service is temporarily unavailable, please try again";
        }

        try {
            var root = JsonParser.parseString(e.getResponseBody());
            if (root.isJsonObject() && root.getAsJsonObject().has("error")) {
                var error = root.getAsJsonObject().get("error");
                if (error.isJsonObject() && error.getAsJsonObject().has("message")) {
                    return error.getAsJsonObject().get("message").getAsString();
                }
            }
        } catch (Exception ignored) {
        }

        return switch (e.getStatusCode()) {
            case 400 -> "The booking information is invalid. Please check your details.";
            case 404 -> "The selected doctor or slot could not be found.";
            case 409 -> "This slot is no longer available. Please choose another slot.";
            default -> "Unable to complete the request. Please try again.";
        };
    }

    public static String connectionError() {
        return "This service is temporarily unavailable, please try again";
    }
}
