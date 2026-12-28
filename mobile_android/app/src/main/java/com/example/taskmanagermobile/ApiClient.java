package com.example.taskmanagermobile;

import android.content.Context;
import android.content.Intent;
import android.os.Handler;
import android.os.Looper;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.util.concurrent.TimeUnit;

import okhttp3.Authenticator;
import okhttp3.Interceptor;
import okhttp3.MediaType;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;
import okhttp3.ResponseBody;
import retrofit2.Retrofit;
import retrofit2.converter.gson.GsonConverterFactory;

public final class ApiClient {
    // 10.0.2.2 is the Android emulator alias for the host's 127.0.0.1:8000.
    public static final String DEFAULT_BASE_URL = "http://10.0.2.2:8000/";
    private static final MediaType JSON = MediaType.parse("application/json; charset=utf-8");

    private static Context appContext;
    private static Retrofit retrofit;
    private static OkHttpClient refreshClient;
    private static final Object REFRESH_LOCK = new Object();

    private ApiClient() {}

    public static void init(Context context) {
        appContext = context.getApplicationContext();
        rebuild(appContext);
    }

    public static void rebuild(Context context) {
        appContext = context.getApplicationContext();
        final String baseUrl = TokenStore.getBaseUrl(appContext);

        refreshClient = new OkHttpClient.Builder()
                .connectTimeout(10, TimeUnit.SECONDS)
                .readTimeout(15, TimeUnit.SECONDS)
                .build();

        Interceptor auth = chain -> {
            Request original = chain.request();
            String path = original.url().encodedPath();
            String token = TokenStore.getAccessToken(appContext);
            if (token == null || path.endsWith("/api/token/")
                    || path.endsWith("/api/token/refresh/")
                    || path.endsWith("/api/register/")) {
                return chain.proceed(original);
            }
            Request request = original.newBuilder()
                    .header("Authorization", "Bearer " + token)
                    .build();
            return chain.proceed(request);
        };

        Authenticator authenticator = (route, response) -> {
            String path = response.request().url().encodedPath();
            if (path.endsWith("/api/token/") || path.endsWith("/api/token/refresh/")
                    || path.endsWith("/api/register/")) {
                return null;
            }
            if (responseCount(response) >= 2) {
                return null;
            }

            String failedHeader = response.request().header("Authorization");
            String failedToken = failedHeader != null && failedHeader.startsWith("Bearer ")
                    ? failedHeader.substring(7)
                    : null;

            synchronized (REFRESH_LOCK) {
                String current = TokenStore.getAccessToken(appContext);
                if (current != null && !current.equals(failedToken)) {
                    return withBearer(response.request(), current);
                }

                String refresh = TokenStore.getRefreshToken(appContext);
                if (refresh == null) {
                    expireSession();
                    return null;
                }

                Request refreshRequest = new Request.Builder()
                        .url(baseUrl + "api/token/refresh/")
                        .post(RequestBody.create(JSON,
                                new Gson().toJson(new TokenRefreshRequest(refresh))))
                        .build();

                try (Response refreshResponse = refreshClient.newCall(refreshRequest).execute()) {
                    if (!refreshResponse.isSuccessful()) {
                        if (refreshResponse.code() >= 400 && refreshResponse.code() < 500) {
                            expireSession();
                        }
                        return null;
                    }
                    ResponseBody body = refreshResponse.body();
                    if (body == null) {
                        expireSession();
                        return null;
                    }
                    JsonObject json = new JsonParser().parse(body.string()).getAsJsonObject();
                    if (!json.has("access") || json.get("access").isJsonNull()) {
                        expireSession();
                        return null;
                    }
                    String access = json.get("access").getAsString();
                    String newRefresh = json.has("refresh") && !json.get("refresh").isJsonNull()
                            ? json.get("refresh").getAsString()
                            : refresh;
                    TokenStore.updateTokens(appContext, access, newRefresh);
                    return withBearer(response.request(), access);
                } catch (Exception e) {
                    // Network failure while refreshing: keep the tokens and report the original 401.
                    return null;
                }
            }
        };

        OkHttpClient client = new OkHttpClient.Builder()
                .connectTimeout(10, TimeUnit.SECONDS)
                .readTimeout(15, TimeUnit.SECONDS)
                .authenticator(authenticator)
                .addInterceptor(auth)
                .build();

        retrofit = new Retrofit.Builder()
                .baseUrl(baseUrl)
                .client(client)
                .addConverterFactory(GsonConverterFactory.create())
                .build();
    }

    private static Request withBearer(Request request, String token) {
        return request.newBuilder()
                .header("Authorization", "Bearer " + token)
                .build();
    }

    private static int responseCount(Response response) {
        int count = 1;
        while (response.priorResponse() != null) {
            count++;
            response = response.priorResponse();
        }
        return count;
    }

    private static void expireSession() {
        TokenStore.clear(appContext);
        final Context context = appContext;
        new Handler(Looper.getMainLooper()).post(() -> {
            Intent intent = new Intent(context, LoginActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
            context.startActivity(intent);
        });
    }

    public static ApiService getService() {
        if (retrofit == null) {
            throw new IllegalStateException("ApiClient.init(context) was not called");
        }
        return retrofit.create(ApiService.class);
    }
}
