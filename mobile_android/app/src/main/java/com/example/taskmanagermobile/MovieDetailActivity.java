package com.example.taskmanagermobile;

import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

public class MovieDetailActivity extends AppCompatActivity {
    public static final String EXTRA_MOVIE = "movie";

    private MovieModel movie;
    private Repository repository;
    private TextView metaView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        movie = (MovieModel) getIntent().getSerializableExtra(EXTRA_MOVIE);
        if (movie == null) {
            finish();
            return;
        }
        setContentView(R.layout.activity_movie_detail);
        metaView = findViewById(R.id.textDetailMeta);
        repository = new Repository(this);

        render(movie);

        findViewById(R.id.buttonRefreshDetail).setOnClickListener(v -> refresh());
        findViewById(R.id.buttonShowSessions).setOnClickListener(v -> {
            Intent intent = new Intent(this, MainActivity.class);
            intent.putExtra(MainActivity.EXTRA_TAB, MainActivity.EXTRA_TAB_SESSIONS);
            intent.putExtra(MainActivity.EXTRA_MOVIE_ID, movie.id);
            intent.setFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            startActivity(intent);
        });
    }

    /** IT-03: pull the current status from the API after the desktop admin changes it. */
    private void refresh() {
        repository.loadMovie(movie.id, new Repository.ItemCallback<MovieModel>() {
            @Override
            public void onLoaded(MovieModel item, boolean fromCache) {
                movie = item;
                render(item);
                Toast.makeText(MovieDetailActivity.this,
                        fromCache ? R.string.offline_badge : R.string.refresh_detail,
                        Toast.LENGTH_SHORT).show();
            }

            @Override
            public void onError(String message) {
                Toast.makeText(MovieDetailActivity.this, message, Toast.LENGTH_SHORT).show();
            }
        });
    }

    private void render(MovieModel item) {
        ((TextView) findViewById(R.id.textDetailTitle)).setText(item.getTitle());
        metaView.setText("Статус: " + statusLabel(item.getStatus())
                + " | Длительность: " + item.getDuration() + " мин."
                + " | Премьера: " + (item.getPremiereDate() == null
                ? "не указана" : item.getPremiereDate().substring(0, 10)));
        metaView.setTextColor(statusColor(item.getStatus()));
        ((TextView) findViewById(R.id.textDetailDescription)).setText(
                item.getDescription() == null ? "Описание пока нет." : item.getDescription());
    }

    private static String statusLabel(String status) {
        if ("now".equals(status)) return "В прокате";
        if ("soon".equals(status)) return "Скоро";
        if ("archive".equals(status)) return "Архив";
        return status == null ? "" : status;
    }

    private static int statusColor(String status) {
        if ("now".equals(status)) return Color.rgb(0, 120, 60);
        if ("soon".equals(status)) return Color.rgb(180, 110, 0);
        if ("archive".equals(status)) return Color.rgb(120, 120, 120);
        return Color.GRAY;
    }
}
