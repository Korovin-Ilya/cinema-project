package com.example.taskmanagermobile;

import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class LoginActivity extends AppCompatActivity {
    private EditText usernameField;
    private EditText passwordField;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_login);

        usernameField = findViewById(R.id.editUsername);
        passwordField = findViewById(R.id.editPassword);

        findViewById(R.id.buttonLogin).setOnClickListener(v -> login());
        ((TextView) findViewById(R.id.textRegisterLink)).setOnClickListener(v ->
                startActivity(new Intent(this, RegisterActivity.class)));
    }

    private void login() {
        String username = usernameField.getText().toString().trim();
        String password = passwordField.getText().toString().trim();
        if (username.isEmpty() || password.isEmpty()) {
            Toast.makeText(this, R.string.error_fill_fields, Toast.LENGTH_SHORT).show();
            return;
        }

        Button button = findViewById(R.id.buttonLogin);
        button.setEnabled(false);
        ApiClient.getService().login(new Credentials(username, password, null))
                .enqueue(new Callback<AuthResponse>() {
                    @Override
                    public void onResponse(Call<AuthResponse> call, Response<AuthResponse> response) {
                        button.setEnabled(true);
                        if (response.isSuccessful() && response.body() != null) {
                            TokenStore.save(LoginActivity.this, response.body());
                            startActivity(new Intent(LoginActivity.this, MainActivity.class));
                            finish();
                        } else {
                            ApiError.show(LoginActivity.this, response, R.string.error_generic);
                        }
                    }

                    @Override
                    public void onFailure(Call<AuthResponse> call, Throwable t) {
                        button.setEnabled(true);
                        Toast.makeText(LoginActivity.this, R.string.error_network, Toast.LENGTH_LONG).show();
                    }
                });
    }
}
