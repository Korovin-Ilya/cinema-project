package com.example.taskmanagermobile;

import android.content.Intent;
import android.os.Bundle;

import androidx.appcompat.app.AppCompatActivity;
import androidx.fragment.app.Fragment;

import com.google.android.material.bottomnavigation.BottomNavigationView;

public class MainActivity extends AppCompatActivity {
    public static final String EXTRA_TAB = "tab";
    public static final String EXTRA_TAB_SESSIONS = "sessions";
    public static final String EXTRA_MOVIE_ID = "movie_id";

    private static final String STATE_TAB = "selected_tab";
    private BottomNavigationView bottomNavigation;
    private int selectedTab = R.id.nav_movies;
    private int movieIdFilter = -1;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (!TokenStore.isLoggedIn(this)) {
            startActivity(new Intent(this, LoginActivity.class));
            finish();
            return;
        }

        setContentView(R.layout.activity_main);
        bottomNavigation = findViewById(R.id.bottomNavigation);

        Intent intent = getIntent();
        if (intent != null && EXTRA_TAB_SESSIONS.equals(intent.getStringExtra(EXTRA_TAB))) {
            selectedTab = R.id.nav_sessions;
            movieIdFilter = intent.getIntExtra(EXTRA_MOVIE_ID, -1);
        }
        if (savedInstanceState != null) {
            selectedTab = savedInstanceState.getInt(STATE_TAB, selectedTab);
        }

        bottomNavigation.setOnItemSelectedListener(item -> {
            selectTab(item.getItemId());
            return true;
        });
        bottomNavigation.setSelectedItemId(selectedTab);
    }

    private void selectTab(int tabId) {
        selectedTab = tabId;
        Fragment fragment;
        if (tabId == R.id.nav_sessions) {
            fragment = new SessionsFragment();
            Bundle args = new Bundle();
            args.putInt("movie_id", movieIdFilter);
            fragment.setArguments(args);
            movieIdFilter = -1;
        } else if (tabId == R.id.nav_profile) {
            fragment = new ProfileFragment();
        } else {
            fragment = new MoviesFragment();
        }
        getSupportFragmentManager().beginTransaction()
                .replace(R.id.fragmentContainer, fragment)
                .commit();
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putInt(STATE_TAB, selectedTab);
    }
}
