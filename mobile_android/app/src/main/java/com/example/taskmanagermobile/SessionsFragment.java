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
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

public class SessionsFragment extends Fragment {
    private final List<SessionModel> sessions = new ArrayList<>();
    private SessionAdapter adapter;
    private TextView emptyView;
    private TextView offlineView;
    private EditText dateField;
    private Repository repository;
    private int initialMovieId = -1;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container,
                             @Nullable Bundle savedInstanceState) {
        View view = inflater.inflate(R.layout.fragment_sessions, container, false);
        dateField = view.findViewById(R.id.editDate);
        dateField.setText(new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date()));
        emptyView = view.findViewById(R.id.textEmpty);
        offlineView = view.findViewById(R.id.textOffline);
        repository = new Repository(requireContext());

        Bundle args = getArguments();
        if (args != null) initialMovieId = args.getInt("movie_id", -1);

        RecyclerView recycler = view.findViewById(R.id.recyclerSessions);
        recycler.setLayoutManager(new LinearLayoutManager(requireContext()));
        adapter = new SessionAdapter(sessions, session -> {
            Intent intent = new Intent(requireContext(), BookingActivity.class);
            intent.putExtra(BookingActivity.EXTRA_SESSION, session);
            startActivity(intent);
        });
        recycler.setAdapter(adapter);

        view.findViewById(R.id.buttonLoad).setOnClickListener(v ->
                loadSessions(dateField.getText().toString()));
        return view;
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        if (savedInstanceState != null && savedInstanceState.containsKey("sessions")) {
            ArrayList<SessionModel> restored = (ArrayList<SessionModel>) savedInstanceState.getSerializable("sessions");
            if (restored != null) {
                sessions.addAll(restored);
                adapter.notifyDataSetChanged();
                updateEmpty();
                return;
            }
        }
        loadSessions(null);
    }

    private void loadSessions(String date) {
        repository.loadSessions(date, new Repository.ListCallback<SessionModel>() {
            @Override
            public void onLoaded(List<SessionModel> items, boolean fromCache) {
                if (!isAdded()) return;
                sessions.clear();
                if (initialMovieId > 0) {
                    for (SessionModel session : items) {
                        if (session.movie == initialMovieId) sessions.add(session);
                    }
                } else {
                    sessions.addAll(items);
                }
                adapter.notifyDataSetChanged();
                updateEmpty();
                offlineView.setVisibility(fromCache ? View.VISIBLE : View.GONE);
            }

            @Override
            public void onError(String message) {
                if (isAdded()) Toast.makeText(requireContext(), message, Toast.LENGTH_SHORT).show();
            }
        });
    }

    private void updateEmpty() {
        emptyView.setVisibility(sessions.isEmpty() ? View.VISIBLE : View.GONE);
    }

    @Override
    public void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putSerializable("sessions", new ArrayList<>(sessions));
    }
}
