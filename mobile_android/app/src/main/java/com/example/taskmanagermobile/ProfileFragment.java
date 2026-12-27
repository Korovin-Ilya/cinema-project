package com.example.taskmanagermobile;

import android.content.Intent;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;

public class ProfileFragment extends Fragment {
    private TextView pendingView;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container,
                             @Nullable Bundle savedInstanceState) {
        View view = inflater.inflate(R.layout.fragment_profile, container, false);
        ((TextView) view.findViewById(R.id.textUsername)).setText(
                "Пользователь: " + TokenStore.getUsername(requireContext()));

        pendingView = view.findViewById(R.id.textPending);
        updatePending();

        EditText baseUrl = view.findViewById(R.id.editBaseUrl);
        baseUrl.setText(TokenStore.getBaseUrl(requireContext()));
        view.findViewById(R.id.buttonSaveUrl).setOnClickListener(v -> {
            String value = baseUrl.getText().toString().trim();
            if (!value.endsWith("/")) value += "/";
            TokenStore.setBaseUrl(requireContext(), value);
            Toast.makeText(requireContext(), "Адрес API сохранён", Toast.LENGTH_SHORT).show();
        });

        Repository repository = new Repository(requireContext());
        view.findViewById(R.id.buttonSync).setOnClickListener(v ->
                repository.syncPending(new Repository.BookingCallback() {
                    @Override
                    public void onSuccess(boolean queuedOffline) {
                        if (!isAdded()) return;
                        updatePending();
                        Toast.makeText(requireContext(), R.string.synced_toast, Toast.LENGTH_SHORT).show();
                    }

                    @Override
                    public void onError(String message) {
                        if (isAdded()) Toast.makeText(requireContext(), message, Toast.LENGTH_SHORT).show();
                    }
                }));

        view.findViewById(R.id.buttonLogout).setOnClickListener(v -> {
            TokenStore.clear(requireContext());
            Intent intent = new Intent(requireContext(), LoginActivity.class);
            intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
            startActivity(intent);
        });
        return view;
    }

    @Override
    public void onResume() {
        super.onResume();
        updatePending();
    }

    private void updatePending() {
        if (pendingView != null && isAdded()) {
            new Repository(requireContext()).pendingCountAsync(count -> {
                if (isAdded()) {
                    pendingView.setText(getString(R.string.pending_label) + ": " + count);
                }
            });
        }
    }
}
