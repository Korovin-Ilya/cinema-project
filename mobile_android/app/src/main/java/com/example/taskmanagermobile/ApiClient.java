package com.example.taskmanagermobile;

import android.content.Context;

import java.util.concurrent.TimeUnit;

import okhttp3.Interceptor;
import okhttp3.OkHttpClient;
import retrofit2.Retrofit;
import retrofit2.converter.gson.GsonConverterFactory;

public final class ApiClient {
    // 10.0.2.2 is the Android emulator alias for the host's 127.0.0.1:8000.
    public static final String DEFAULT_BASE_URL = "http://10.0.2.2:8000/";

    private static Context appContext;
    private static Retrofit retrofit;

    private ApiClient() {}

    public static void init(Context context) {
        appContext = context.getApplicationContext();
        rebuild(appContext);
    }

    public static void rebuild(Context context) {
        appContext = context.getApplicationContext();
        Interceptor auth = chain -> {
            okhttp3.Request original = chain.request();
            String token = TokenStore.getAccessToken(appContext);
            okhttp3.Request request = token == null ? original
                    : original.newBuilder().header("Authorization", "Bearer " + token).build();
            return chain.proceed(request);
        };

        OkHttpClient client = new OkHttpClient.Builder()
                .connectTimeout(10, TimeUnit.SECONDS)
                .readTimeout(15, TimeUnit.SECONDS)
                .addInterceptor(auth)
                .build();

        retrofit = new Retrofit.Builder()
                .baseUrl(TokenStore.getBaseUrl(appContext))
                .client(client)
                .addConverterFactory(GsonConverterFactory.create())
                .build();
    }

    public static ApiService getService() {
        if (retrofit == null) {
            throw new IllegalStateException("ApiClient.init(context) was not called");
        }
        return retrofit.create(ApiService.class);
    }
}
