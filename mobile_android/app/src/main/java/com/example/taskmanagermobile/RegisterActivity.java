package com.example.taskmanagermobile;

import android.content.Intent;
import android.os.Bundle;
import android.widget.EditText;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class RegisterActivity extends AppCompatActivity {
    private EditText usernameField;
    private EditText emailField;
    private EditText passwordField;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_register);

        usernameField = findViewById(R.id.editUsername);
        emailField = findViewById(R.id.editEmail);
        passwordField = findViewById(R.id.editPassword);

        findViewById(R.id.buttonRegister).setOnClickListener(v -> register());
        findViewById(R.id.textLoginLink).setOnClickListener(v -> finish());
    }

    private void register() {
        String username = usernameField.getText().toString().trim();
        String email = emailField.getText().toString().trim();
        String password = passwordField.getText().toString().trim();
        if (username.isEmpty() || password.isEmpty()) {
            Toast.makeText(this, R.string.error_fill_fields, Toast.LENGTH_SHORT).show();
            return;
        }
        if (password.length() < 8) {
            Toast.makeText(this, R.string.error_password_short, Toast.LENGTH_LONG).show();
            return;
        }

        ApiClient.getService().register(new Credentials(username, password, email))
                .enqueue(new Callback<AuthResponse>() {
                    @Override
                    public void onResponse(Call<AuthResponse> call, Response<AuthResponse> response) {
                        if (response.isSuccessful() && response.body() != null) {
                            TokenStore.save(RegisterActivity.this, response.body());
                            startActivity(new Intent(RegisterActivity.this, MainActivity.class));
                            finish();
                        } else {
                            ApiError.show(RegisterActivity.this, response, R.string.error_generic);
                        }
                    }

                    @Override
                    public void onFailure(Call<AuthResponse> call, Throwable t) {
                        Toast.makeText(RegisterActivity.this, R.string.error_network, Toast.LENGTH_LONG).show();
                    }
                });
    }
}
