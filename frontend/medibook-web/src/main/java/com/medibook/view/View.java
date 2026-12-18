package com.medibook.view;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.medibook.config.AppConfig;

import java.text.NumberFormat;
import java.util.Locale;

public final class View {

    private View() {
    }

    public static String clinicName() {
        return "MediBook-" + AppConfig.getInt("clinic.team-number");
    }

    public static String html(Object value) {
        return value == null ? "" : value.toString().replace("&", "&amp;")
                .replace("<", "&lt;").replace(">", "&gt;")
                .replace("\"", "&quot;").replace("'", "&#39;");
    }

    public static String text(JsonObject object, String key) {
        return text(object, key, "");
    }

    public static String text(JsonObject object, String key, String fallback) {
        JsonElement value = object == null ? null : object.get(key);
        return html(value != null && value.isJsonPrimitive() ? value.getAsString() : fallback);
    }

    public static String money(JsonObject object, String key) {
        JsonElement value = object == null ? null : object.get(key);
        if (value == null || !value.isJsonPrimitive()) {
            return "Not available";
        }

        NumberFormat format = NumberFormat.getNumberInstance(Locale.US);
        format.setMinimumFractionDigits(2);
        format.setMaximumFractionDigits(2);
        try {
            return format.format(value.getAsBigDecimal()) + " EGP";
        } catch (NumberFormatException e) {
            return "Not available";
        }
    }
}
