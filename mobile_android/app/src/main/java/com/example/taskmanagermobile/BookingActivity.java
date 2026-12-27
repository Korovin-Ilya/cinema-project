package com.example.taskmanagermobile;

import android.os.Bundle;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

public class BookingActivity extends AppCompatActivity {
    public static final String EXTRA_SESSION = "session";

    private SessionModel session;
    private Repository repository;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        session = (SessionModel) getIntent().getSerializableExtra(EXTRA_SESSION);
        if (session == null) {
            finish();
            return;
        }
        setContentView(R.layout.activity_booking);

        ((TextView) findViewById(R.id.textBookingSession)).setText(
                session.getMovieTitle() + " — " + session.getHallLabel()
                        + " — " + session.starts_at);

        EditText priceField = findViewById(R.id.editPrice);
        priceField.setText(parsePrice(session.price));

        repository = new Repository(this);
        findViewById(R.id.buttonBook).setOnClickListener(v -> book(priceField));
    }

    private void book(EditText priceField) {
        int row = parseInt(findViewById(R.id.editRow));
        int seat = parseInt(findViewById(R.id.editSeat));
        double price = parseDouble(priceField);

        if (session.hall_details != null) {
            if (row < 1 || row > session.hall_details.rows_count
                    || seat < 1 || seat > session.hall_details.seats_per_row) {
                Toast.makeText(this, "Неверный ряд или место", Toast.LENGTH_SHORT).show();
                return;
            }
        }

        repository.bookSeats(session, row, seat, price, new Repository.BookingCallback() {
            @Override
            public void onSuccess(boolean queuedOffline) {
                Toast.makeText(BookingActivity.this,
                        queuedOffline ? R.string.queued_toast : R.string.booked_toast,
                        Toast.LENGTH_SHORT).show();
                finish();
            }

            @Override
            public void onError(String message) {
                Toast.makeText(BookingActivity.this, message, Toast.LENGTH_SHORT).show();
            }
        });
    }

    private static int parseInt(EditText field) {
        try {
            return Integer.parseInt(field.getText().toString().trim());
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private static double parseDouble(EditText field) {
        try {
            return Double.parseDouble(field.getText().toString().trim().replace(',', '.'));
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    private static String parsePrice(String value) {
        return value == null ? "0" : value;
    }
}
