package com.example.taskmanagermobile;

import android.os.Bundle;
import android.widget.EditText;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

public class AddMovieActivity extends AppCompatActivity {
    private EditText titleField;
    private EditText descriptionField;
    private EditText durationField;
    private Repository repository;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_add_movie);

        titleField = findViewById(R.id.editNewTitle);
        descriptionField = findViewById(R.id.editNewDescription);
        durationField = findViewById(R.id.editNewDuration);
        repository = new Repository(this);

        findViewById(R.id.buttonSaveMovie).setOnClickListener(v -> save());
    }

    private void save() {
        String title = titleField.getText().toString().trim();
        if (title.isEmpty()) {
            Toast.makeText(this, R.string.error_generic, Toast.LENGTH_SHORT).show();
            return;
        }
        int duration;
        try {
            duration = Integer.parseInt(durationField.getText().toString().trim());
        } catch (NumberFormatException e) {
            duration = 90;
        }

        String description = descriptionField.getText().toString().trim();
        repository.createMovie(title, description, "soon", duration, new Repository.BookingCallback() {
            @Override
            public void onSuccess(boolean queuedOffline) {
                Toast.makeText(AddMovieActivity.this,
                        queuedOffline ? R.string.queued_toast : R.string.booked_toast,
                        Toast.LENGTH_LONG).show();
                finish();
            }

            @Override
            public void onError(String message) {
                Toast.makeText(AddMovieActivity.this, message, Toast.LENGTH_SHORT).show();
            }
        });
    }
}
