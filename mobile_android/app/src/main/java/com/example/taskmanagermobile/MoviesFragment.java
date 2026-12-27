package com.example.taskmanagermobile;

import android.content.Intent;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import java.util.ArrayList;
import java.util.List;

public class MoviesFragment extends Fragment {
    private final List<MovieModel> movies = new ArrayList<>();
    private MovieAdapter adapter;
    private TextView emptyView;
    private TextView offlineView;
    private EditText searchField;
    private Repository repository;
    private boolean reloadOnResume;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container,
                             @Nullable Bundle savedInstanceState) {
        View view = inflater.inflate(R.layout.fragment_movies, container, false);
        searchField = view.findViewById(R.id.editSearch);
        emptyView = view.findViewById(R.id.textEmpty);
        offlineView = view.findViewById(R.id.textOffline);
        repository = new Repository(requireContext());

        RecyclerView recycler = view.findViewById(R.id.recyclerMovies);
        recycler.setLayoutManager(new LinearLayoutManager(requireContext()));
        adapter = new MovieAdapter(movies, movie -> {
            Intent intent = new Intent(requireContext(), MovieDetailActivity.class);
            intent.putExtra(MovieDetailActivity.EXTRA_MOVIE, movie);
            startActivity(intent);
        });
        recycler.setAdapter(adapter);

        view.findViewById(R.id.buttonSearch).setOnClickListener(v ->
                loadMovies(searchField.getText().toString()));
        view.findViewById(R.id.buttonAddMovie).setOnClickListener(v -> {
            reloadOnResume = true;
            startActivity(new Intent(requireContext(), AddMovieActivity.class));
        });
        return view;
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        if (savedInstanceState != null && savedInstanceState.containsKey("movies")) {
            ArrayList<MovieModel> restored = (ArrayList<MovieModel>) savedInstanceState.getSerializable("movies");
            if (restored != null) {
                movies.addAll(restored);
                adapter.notifyDataSetChanged();
                updateEmpty();
                return;
            }
        }
        loadMovies(null);
    }

    private void loadMovies(String query) {
        repository.loadMovies(query, new Repository.ListCallback<MovieModel>() {
            @Override
            public void onLoaded(List<MovieModel> items, boolean fromCache) {
                if (!isAdded()) return;
                movies.clear();
                movies.addAll(items);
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
        emptyView.setVisibility(movies.isEmpty() ? View.VISIBLE : View.GONE);
    }

    @Override
    public void onResume() {
        super.onResume();
        if (reloadOnResume) {
            reloadOnResume = false;
            loadMovies(null);
        }
    }

    @Override
    public void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putSerializable("movies", new ArrayList<>(movies));
    }
}
