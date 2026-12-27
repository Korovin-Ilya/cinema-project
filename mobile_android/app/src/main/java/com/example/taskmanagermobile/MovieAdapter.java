package com.example.taskmanagermobile;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;

import java.util.List;

public class MovieAdapter extends RecyclerView.Adapter<MovieAdapter.MovieViewHolder> {
    public interface OnMovieClick {
        void onMovieClick(MovieModel movie);
    }

    private final List<MovieModel> movies;
    private final OnMovieClick listener;

    public MovieAdapter(List<MovieModel> movies, OnMovieClick listener) {
        this.movies = movies;
        this.listener = listener;
    }

    @NonNull
    @Override
    public MovieViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View view = LayoutInflater.from(parent.getContext()).inflate(R.layout.item_movie, parent, false);
        return new MovieViewHolder(view);
    }

    @Override
    public void onBindViewHolder(@NonNull MovieViewHolder holder, int position) {
        MovieModel movie = movies.get(position);
        holder.title.setText(movie.getTitle());
        holder.description.setText(movie.getDescription() == null ? "" : movie.getDescription());
        holder.status.setText("Длительность: " + movie.getDuration() + " мин. | "
                + statusLabel(movie.getStatus()) + " | Премьера: " + shortDate(movie.getPremiereDate()));
        holder.itemView.setOnClickListener(v -> listener.onMovieClick(movie));
    }

    @Override
    public int getItemCount() {
        return movies.size();
    }

    private static String statusLabel(String status) {
        if ("now".equals(status)) return "В прокате";
        if ("soon".equals(status)) return "Скоро";
        if ("archive".equals(status)) return "Архив";
        return status == null ? "" : status;
    }

    private static String shortDate(String value) {
        return value == null || value.length() < 10 ? "не указана" : value.substring(0, 10);
    }

    static class MovieViewHolder extends RecyclerView.ViewHolder {
        final TextView title;
        final TextView status;
        final TextView description;

        MovieViewHolder(View itemView) {
            super(itemView);
            title = itemView.findViewById(R.id.textTitle);
            status = itemView.findViewById(R.id.textStatus);
            description = itemView.findViewById(R.id.textDescription);
        }
    }
}
