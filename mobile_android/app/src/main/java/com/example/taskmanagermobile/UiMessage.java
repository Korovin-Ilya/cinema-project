package com.example.taskmanagermobile;

import android.app.Activity;
import android.view.View;

import com.google.android.material.snackbar.Snackbar;

/** Single place for user-facing messages: Material Snackbar instead of Toast. */
public final class UiMessage {
    private UiMessage() {}

    public static void show(Activity activity, int messageRes) {
        if (activity != null) {
            show(activity, activity.getString(messageRes));
        }
    }

    public static void show(Activity activity, String message) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) return;
        View root = activity.findViewById(android.R.id.content);
        if (root != null) {
            Snackbar.make(root, message, Snackbar.LENGTH_LONG).show();
        }
    }

    public static void showAndFinish(Activity activity, int messageRes) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) return;
        View root = activity.findViewById(android.R.id.content);
        if (root == null) {
            activity.finish();
            return;
        }
        Snackbar.make(root, activity.getString(messageRes), Snackbar.LENGTH_LONG)
                .addCallback(new Snackbar.Callback() {
                    @Override
                    public void onDismissed(Snackbar transientBottomBar, int event) {
                        activity.finish();
                    }
                })
                .show();
    }

    public static void show(View anchor, int messageRes) {
        if (anchor != null) {
            show(anchor, anchor.getContext().getString(messageRes));
        }
    }

    public static void show(View anchor, String message) {
        if (anchor != null) {
            Snackbar.make(anchor, message, Snackbar.LENGTH_LONG).show();
        }
    }
}
