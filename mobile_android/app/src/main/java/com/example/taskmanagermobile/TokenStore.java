package com.example.taskmanagermobile;

import android.content.Context;
import android.content.SharedPreferences;

public final class TokenStore {
    private static final String PREFS = "auth";
    private static final String ACCESS = "access";
    private static final String REFRESH = "refresh";
    private static final String USERNAME = "username";
    private static final String BASE_URL = "base_url";

    private TokenStore() {}

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    public static void save(Context context, AuthResponse response) {
        prefs(context).edit()
                .putString(ACCESS, response.access)
                .putString(REFRESH, response.refresh)
                .putString(USERNAME, response.user != null ? response.user.username : null)
                .apply();
    }

    public static void clear(Context context) {
        prefs(context).edit().remove(ACCESS).remove(REFRESH).remove(USERNAME).apply();
    }

    public static String getAccessToken(Context context) {
        return prefs(context).getString(ACCESS, null);
    }

    public static String getRefreshToken(Context context) {
        return prefs(context).getString(REFRESH, null);
    }

    public static void updateTokens(Context context, String access, String refresh) {
        SharedPreferences.Editor editor = prefs(context).edit().putString(ACCESS, access);
        if (refresh != null) {
            editor.putString(REFRESH, refresh);
        }
        editor.apply();
    }

    public static String getUsername(Context context) {
        return prefs(context).getString(USERNAME, "гость");
    }

    public static boolean isLoggedIn(Context context) {
        return getAccessToken(context) != null;
    }

    public static String getBaseUrl(Context context) {
        return prefs(context).getString(BASE_URL, ApiClient.DEFAULT_BASE_URL);
    }

    public static void setBaseUrl(Context context, String url) {
        prefs(context).edit().putString(BASE_URL, url).apply();
        ApiClient.rebuild(context);
    }
}
