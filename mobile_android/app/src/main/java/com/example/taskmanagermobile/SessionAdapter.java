package com.example.taskmanagermobile;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;

import java.util.List;

public class SessionAdapter extends RecyclerView.Adapter<SessionAdapter.SessionViewHolder> {
    public interface OnSessionClick {
        void onSessionClick(SessionModel session);
    }

    private final List<SessionModel> sessions;
    private final OnSessionClick listener;

    public SessionAdapter(List<SessionModel> sessions, OnSessionClick listener) {
        this.sessions = sessions;
        this.listener = listener;
    }

    @NonNull
    @Override
    public SessionViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View view = LayoutInflater.from(parent.getContext()).inflate(R.layout.item_session, parent, false);
        return new SessionViewHolder(view);
    }

    @Override
    public void onBindViewHolder(@NonNull SessionViewHolder holder, int position) {
        SessionModel session = sessions.get(position);
        holder.title.setText(session.getMovieTitle());
        holder.info.setText(formatDate(session.starts_at) + " | " + session.price + " ₽ | "
                + statusLabel(session.status));
        holder.hall.setText(session.getHallLabel());
        holder.itemView.setOnClickListener(v -> listener.onSessionClick(session));
    }

    @Override
    public int getItemCount() {
        return sessions.size();
    }

    private static String formatDate(String value) {
        return value == null ? "" : value.replace('T', ' ').substring(0, Math.min(16, value.length()));
    }

    private static String statusLabel(String status) {
        if ("scheduled".equals(status)) return "Запланирован";
        if ("cancelled".equals(status)) return "Отменён";
        if ("completed".equals(status)) return "Завершён";
        return status == null ? "" : status;
    }

    static class SessionViewHolder extends RecyclerView.ViewHolder {
        final TextView title;
        final TextView info;
        final TextView hall;

        SessionViewHolder(View itemView) {
            super(itemView);
            title = itemView.findViewById(R.id.textSessionTitle);
            info = itemView.findViewById(R.id.textSessionInfo);
            hall = itemView.findViewById(R.id.textSessionHall);
        }
    }
}
