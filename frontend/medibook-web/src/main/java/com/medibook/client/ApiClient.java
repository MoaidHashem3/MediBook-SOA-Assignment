package com.medibook.client;

import com.google.gson.Gson;
import com.medibook.config.AppConfig;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

public class ApiClient {

    private static final HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(
                    AppConfig.getInt("api.timeout.seconds")))
            .build();

    private static final Gson gson = new Gson();

    public static String get(String serviceUrl, String endpoint)
            throws Exception {

        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(serviceUrl + endpoint))
                .timeout(Duration.ofSeconds(
                        AppConfig.getInt("api.timeout.seconds")))
                .GET()
                .build();

        return send(request);
    }

    public static String post(String serviceUrl, String endpoint, Object body)
            throws Exception {

        String json = gson.toJson(body);

        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(serviceUrl + endpoint))
                .timeout(Duration.ofSeconds(
                        AppConfig.getInt("api.timeout.seconds")))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(json))
                .build();

        return send(request);
    }

    public static String put(String serviceUrl, String endpoint, Object body)
            throws Exception {

        String json = gson.toJson(body == null ? java.util.Map.of() : body);

        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(serviceUrl + endpoint))
                .timeout(Duration.ofSeconds(
                        AppConfig.getInt("api.timeout.seconds")))
                .header("Content-Type", "application/json")
                .PUT(HttpRequest.BodyPublishers.ofString(json))
                .build();

        return send(request);
    }

    private static String send(HttpRequest request) throws Exception {

        HttpResponse<String> response = client.send(
                request,
                HttpResponse.BodyHandlers.ofString()
        );

        int status = response.statusCode();

        if (status >= 200 && status < 300) {
            return response.body();
        }

        throw new ApiException(status, response.body());
    }

    public static class ApiException extends Exception {

        private final int statusCode;
        private final String responseBody;

        public ApiException(int statusCode, String responseBody) {
            super("API request failed with status: " + statusCode);
            this.statusCode = statusCode;
            this.responseBody = responseBody;
        }

        public int getStatusCode() {
            return statusCode;
        }

        public String getResponseBody() {
            return responseBody;
        }
    }
}
