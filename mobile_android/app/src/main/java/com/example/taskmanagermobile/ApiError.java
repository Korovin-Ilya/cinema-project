package com.example.taskmanagermobile;

import android.app.Activity;
import android.content.Context;

import org.json.JSONObject;

import java.util.Iterator;

import okhttp3.ResponseBody;
import retrofit2.Response;

/** Показывает пользователю причину отказа API вместо общего «Ошибка». */
public final class ApiError {
    private ApiError() {}

    public static void show(Context context, Response<?> response, int fallbackRes) {
        String text = message(context, response, fallbackRes, true);
        if (context instanceof Activity) {
            UiMessage.show((Activity) context, text);
        }
    }

    public static String message(Context context, Response<?> response, int fallbackRes) {
        return message(context, response, fallbackRes, false);
    }

    private static String message(Context context, Response<?> response, int fallbackRes,
                                  boolean authRequest) {
        if (authRequest && (response.code() == 401 || response.code() == 403)) {
            return "Неверное имя пользователя или пароль";
        }
        if (!authRequest && response.code() == 401) {
            return context.getString(R.string.error_session_expired);
        }
        if (!authRequest && response.code() == 403) {
            return context.getString(R.string.error_forbidden);
        }

        ResponseBody body = response.errorBody();
        if (body == null) {
            return context.getString(fallbackRes) + " (" + response.code() + ")";
        }

        try {
            String raw = body.string();
            JSONObject json = new JSONObject(raw);

            if (json.has("detail")) {
                String detail = json.optString("detail", "");
                if (!detail.isEmpty()) {
                    return detail;
                }
            }

            StringBuilder result = new StringBuilder();
            Iterator<String> keys = json.keys();
            while (keys.hasNext()) {
                String field = keys.next();
                Object value = json.get(field);
                String text = value instanceof org.json.JSONArray
                        ? ((org.json.JSONArray) value).optString(0)
                        : String.valueOf(value);
                if (text.isEmpty() || "null".equals(text)) {
                    continue;
                }
                if (result.length() > 0) {
                    result.append("\n");
                }
                result.append(label(field)).append(": ").append(text);
            }
            return result.length() > 0
                    ? result.toString()
                    : context.getString(fallbackRes) + " (" + response.code() + ")";
        } catch (Exception ignored) {
            return context.getString(fallbackRes) + " (" + response.code() + ")";
        }
    }

    private static String label(String field) {
        switch (field) {
            case "username":
                return "Имя пользователя";
            case "password":
                return "Пароль";
            case "email":
                return "Email";
            case "non_field_errors":
                return "Ошибка";
            default:
                return field;
        }
    }
}
