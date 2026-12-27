package com.example.taskmanagermobile;

import android.app.Application;
import android.net.ConnectivityManager;
import android.net.Network;
import android.os.Build;

public class App extends Application {
    @Override
    public void onCreate() {
        super.onCreate();
        ApiClient.init(this);
        registerAutoSync();
    }

    private void registerAutoSync() {
        ConnectivityManager manager = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        if (manager == null) return;

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            manager.registerDefaultNetworkCallback(new ConnectivityManager.NetworkCallback() {
                @Override
                public void onAvailable(Network network) {
                    syncWhenOnline();
                }
            });
        } else {
            android.content.IntentFilter filter =
                    new android.content.IntentFilter(ConnectivityManager.CONNECTIVITY_ACTION);
            registerReceiver(new android.content.BroadcastReceiver() {
                @Override
                public void onReceive(android.content.Context context, android.content.Intent intent) {
                    syncWhenOnline();
                }
            }, filter);
        }
    }

    private void syncWhenOnline() {
        if (!TokenStore.isLoggedIn(this)) return;
        final Repository repository = new Repository(this);
        repository.pendingCountAsync(count -> {
            if (count > 0) {
                repository.syncPending(new Repository.BookingCallback() {
                    @Override
                    public void onSuccess(boolean queuedOffline) { }

                    @Override
                    public void onError(String message) { }
                });
            }
        });
    }
}
