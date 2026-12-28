package com.example.taskmanagermobile;

import android.os.Bundle;
import android.widget.EditText;
import android.widget.TextView;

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

        TextView priceField = findViewById(R.id.editPrice);
        priceField.setText(getString(R.string.price_value, parsePrice(session.price)));

        repository = new Repository(this);
        findViewById(R.id.buttonBook).setOnClickListener(v -> book());
    }

    private void book() {
        int row = parseInt(findViewById(R.id.editRow));
        int seat = parseInt(findViewById(R.id.editSeat));

        if (session.hall_details != null) {
            if (row < 1 || row > session.hall_details.rows_count
                    || seat < 1 || seat > session.hall_details.seats_per_row) {
                UiMessage.show(this, R.string.error_invalid_seat);
                return;
            }
        }

        repository.bookSeats(session, row, seat, parseDouble(session.price),
                new Repository.BookingCallback() {
                    @Override
                    public void onSuccess(boolean queuedOffline) {
                        UiMessage.showAndFinish(BookingActivity.this,
                                queuedOffline ? R.string.queued_toast : R.string.booked_toast);
                    }

                    @Override
                    public void onError(String message) {
                        UiMessage.show(BookingActivity.this, message);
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

    private static double parseDouble(String value) {
        try {
            return Double.parseDouble(value.trim().replace(',', '.'));
        } catch (Exception e) {
            return 0;
        }
    }

    private static String parsePrice(String value) {
        return value == null ? "0" : value;
    }
}
