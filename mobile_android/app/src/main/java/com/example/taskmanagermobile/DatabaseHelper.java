package com.example.taskmanagermobile;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public class DatabaseHelper extends SQLiteOpenHelper {
    private static final String DB_NAME = "cinema.db";
    private static final int DB_VERSION = 3;

    public DatabaseHelper(Context context) {
        super(context, DB_NAME, null, DB_VERSION);
    }

    @Override
    public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE movies (id INTEGER PRIMARY KEY, title TEXT, description TEXT, "
                + "status TEXT, duration INTEGER, premiere_date TEXT)");
        db.execSQL("CREATE TABLE sessions (id INTEGER PRIMARY KEY, "
                + "movie_id INTEGER REFERENCES movies(id) ON DELETE SET NULL, movie_title TEXT, "
                + "hall_id INTEGER, hall_name TEXT, rows_count INTEGER, seats_per_row INTEGER, "
                + "starts_at TEXT, price TEXT, status TEXT)");
        db.execSQL("CREATE TABLE pending_movies (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                + "title TEXT, description TEXT, status TEXT, duration INTEGER, created_at TEXT)");
        db.execSQL("CREATE TABLE pending_bookings (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                + "session_id INTEGER REFERENCES sessions(id) ON DELETE SET NULL, "
                + "row_number INTEGER, seat_number INTEGER, price REAL, created_at TEXT, "
                + "server_booking_id INTEGER)");
    }

    @Override
    public void onOpen(SQLiteDatabase db) {
        super.onOpen(db);
        db.execSQL("PRAGMA foreign_keys=ON");
    }

    @Override
    public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        if (oldVersion < 2) {
            db.execSQL("PRAGMA foreign_keys=OFF");
            db.execSQL("DROP TABLE IF EXISTS pending_bookings");
            db.execSQL("DROP TABLE IF EXISTS pending_movies");
            db.execSQL("DROP TABLE IF EXISTS sessions");
            db.execSQL("DROP TABLE IF EXISTS movies");
            onCreate(db);
            db.execSQL("PRAGMA foreign_keys=ON");
            return;
        }
        if (oldVersion < 3) {
            db.execSQL("ALTER TABLE pending_bookings ADD COLUMN server_booking_id INTEGER");
        }
    }

    private static String now() {
        return new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).format(new java.util.Date());
    }

    public void cacheMovies(List<MovieModel> movies) {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            for (MovieModel movie : movies) {
                ContentValues values = new ContentValues();
                values.put("id", movie.id);
                values.put("title", movie.title);
                values.put("description", movie.description);
                values.put("status", movie.status);
                values.put("duration", movie.duration);
                values.put("premiere_date", movie.premiere_date);
                db.insertWithOnConflict("movies", null, values, SQLiteDatabase.CONFLICT_REPLACE);
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    public List<MovieModel> getMovies() {
        List<MovieModel> result = new ArrayList<>();
        SQLiteDatabase db = getReadableDatabase();
        Cursor cursor = db.rawQuery("SELECT * FROM movies ORDER BY id DESC", null);
        try {
            while (cursor.moveToNext()) {
                MovieModel movie = new MovieModel();
                movie.id = cursor.getInt(cursor.getColumnIndexOrThrow("id"));
                movie.title = cursor.getString(cursor.getColumnIndexOrThrow("title"));
                movie.description = cursor.getString(cursor.getColumnIndexOrThrow("description"));
                movie.status = cursor.getString(cursor.getColumnIndexOrThrow("status"));
                movie.duration = cursor.getInt(cursor.getColumnIndexOrThrow("duration"));
                movie.premiere_date = cursor.getString(cursor.getColumnIndexOrThrow("premiere_date"));
                result.add(movie);
            }
        } finally {
            cursor.close();
        }
        return result;
    }

    public MovieModel getMovie(int id) {
        SQLiteDatabase db = getReadableDatabase();
        Cursor cursor = db.rawQuery("SELECT * FROM movies WHERE id=?", new String[]{String.valueOf(id)});
        try {
            if (cursor.moveToFirst()) {
                MovieModel movie = new MovieModel();
                movie.id = cursor.getInt(cursor.getColumnIndexOrThrow("id"));
                movie.title = cursor.getString(cursor.getColumnIndexOrThrow("title"));
                movie.description = cursor.getString(cursor.getColumnIndexOrThrow("description"));
                movie.status = cursor.getString(cursor.getColumnIndexOrThrow("status"));
                movie.duration = cursor.getInt(cursor.getColumnIndexOrThrow("duration"));
                movie.premiere_date = cursor.getString(cursor.getColumnIndexOrThrow("premiere_date"));
                return movie;
            }
        } finally {
            cursor.close();
        }
        return null;
    }

    public void cacheSessions(List<SessionModel> sessions) {
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            for (SessionModel session : sessions) {
                ContentValues values = new ContentValues();
                values.put("id", session.id);
                values.put("movie_id", session.movie);
                values.put("movie_title", session.movie_details != null ? session.movie_details.title : null);
                values.put("hall_id", session.hall);
                values.put("hall_name", session.hall_details != null ? session.hall_details.name : null);
                values.put("rows_count", session.hall_details != null ? session.hall_details.rows_count : 0);
                values.put("seats_per_row", session.hall_details != null ? session.hall_details.seats_per_row : 0);
                values.put("starts_at", session.starts_at);
                values.put("price", session.price);
                values.put("status", session.status);
                db.insertWithOnConflict("sessions", null, values, SQLiteDatabase.CONFLICT_REPLACE);
            }
            db.setTransactionSuccessful();
        } finally {
            db.endTransaction();
        }
    }

    public List<SessionModel> getSessions() {
        List<SessionModel> result = new ArrayList<>();
        SQLiteDatabase db = getReadableDatabase();
        Cursor cursor = db.rawQuery("SELECT * FROM sessions ORDER BY starts_at", null);
        try {
            while (cursor.moveToNext()) {
                SessionModel session = new SessionModel();
                session.id = cursor.getInt(cursor.getColumnIndexOrThrow("id"));
                session.movie = cursor.getInt(cursor.getColumnIndexOrThrow("movie_id"));
                session.hall = cursor.getInt(cursor.getColumnIndexOrThrow("hall_id"));
                session.starts_at = cursor.getString(cursor.getColumnIndexOrThrow("starts_at"));
                session.price = cursor.getString(cursor.getColumnIndexOrThrow("price"));
                session.status = cursor.getString(cursor.getColumnIndexOrThrow("status"));

                SessionModel.MovieBrief movie = new SessionModel.MovieBrief();
                movie.id = session.movie;
                movie.title = cursor.getString(cursor.getColumnIndexOrThrow("movie_title"));
                session.movie_details = movie;

                SessionModel.HallBrief hall = new SessionModel.HallBrief();
                hall.id = session.hall;
                hall.name = cursor.getString(cursor.getColumnIndexOrThrow("hall_name"));
                hall.rows_count = cursor.getInt(cursor.getColumnIndexOrThrow("rows_count"));
                hall.seats_per_row = cursor.getInt(cursor.getColumnIndexOrThrow("seats_per_row"));
                session.hall_details = hall;
                result.add(session);
            }
        } finally {
            cursor.close();
        }
        return result;
    }

    public void queueBooking(int sessionId, int row, int seat, double price, int serverBookingId) {
        ContentValues values = new ContentValues();
        values.put("session_id", sessionId);
        values.put("row_number", row);
        values.put("seat_number", seat);
        values.put("price", price);
        values.put("created_at", now());
        values.put("server_booking_id", serverBookingId);
        getWritableDatabase().insert("pending_bookings", null, values);
    }

    public void updatePendingBookingServerId(long id, int serverBookingId) {
        ContentValues values = new ContentValues();
        values.put("server_booking_id", serverBookingId);
        getWritableDatabase().update("pending_bookings", values, "id=?",
                new String[]{String.valueOf(id)});
    }

    public List<PendingBooking> getPendingBookings() {
        List<PendingBooking> result = new ArrayList<>();
        Cursor cursor = getReadableDatabase().rawQuery("SELECT * FROM pending_bookings ORDER BY id", null);
        try {
            while (cursor.moveToNext()) {
                PendingBooking item = new PendingBooking();
                item.id = cursor.getLong(cursor.getColumnIndexOrThrow("id"));
                item.sessionId = cursor.getInt(cursor.getColumnIndexOrThrow("session_id"));
                item.row = cursor.getInt(cursor.getColumnIndexOrThrow("row_number"));
                item.seat = cursor.getInt(cursor.getColumnIndexOrThrow("seat_number"));
                item.price = cursor.getDouble(cursor.getColumnIndexOrThrow("price"));
                item.serverBookingId = cursor.getInt(cursor.getColumnIndexOrThrow("server_booking_id"));
                result.add(item);
            }
        } finally {
            cursor.close();
        }
        return result;
    }

    public void deletePending(long id) {
        getWritableDatabase().delete("pending_bookings", "id=?", new String[]{String.valueOf(id)});
    }

    public void queueMovie(String title, String description, String status, int duration) {
        ContentValues values = new ContentValues();
        values.put("title", title);
        values.put("description", description);
        values.put("status", status);
        values.put("duration", duration);
        values.put("created_at", now());
        getWritableDatabase().insert("pending_movies", null, values);
    }

    public List<PendingMovie> getPendingMovies() {
        List<PendingMovie> result = new ArrayList<>();
        Cursor cursor = getReadableDatabase().rawQuery("SELECT * FROM pending_movies ORDER BY id", null);
        try {
            while (cursor.moveToNext()) {
                PendingMovie item = new PendingMovie();
                item.id = cursor.getLong(cursor.getColumnIndexOrThrow("id"));
                item.title = cursor.getString(cursor.getColumnIndexOrThrow("title"));
                item.description = cursor.getString(cursor.getColumnIndexOrThrow("description"));
                item.status = cursor.getString(cursor.getColumnIndexOrThrow("status"));
                item.duration = cursor.getInt(cursor.getColumnIndexOrThrow("duration"));
                result.add(item);
            }
        } finally {
            cursor.close();
        }
        return result;
    }

    public void deletePendingMovie(long id) {
        getWritableDatabase().delete("pending_movies", "id=?", new String[]{String.valueOf(id)});
    }

    public static class PendingBooking {
        public long id;
        public int sessionId;
        public int row;
        public int seat;
        public double price;
        public int serverBookingId;
    }

    public static class PendingMovie {
        public long id;
        public String title;
        public String description;
        public String status;
        public int duration;
    }
}
