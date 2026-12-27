package com.example.taskmanagermobile;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class Repository {
    /** All SQLite work runs on this background thread; callbacks return to the main thread. */
    private static final ExecutorService DB_EXECUTOR = Executors.newSingleThreadExecutor();
    private static final Handler MAIN_HANDLER = new Handler(Looper.getMainLooper());

    private final ApiService api;
    private final DatabaseHelper db;

    public Repository(Context context) {
        this.api = ApiClient.getService();
        this.db = new DatabaseHelper(context.getApplicationContext());
    }

    public interface ListCallback<T> {
        void onLoaded(List<T> items, boolean fromCache);
        void onError(String message);
    }

    public interface ItemCallback<T> {
        void onLoaded(T item, boolean fromCache);
        void onError(String message);
    }

    public interface BookingCallback {
        void onSuccess(boolean queuedOffline);
        void onError(String message);
    }

    public interface CountCallback {
        void onCount(int count);
    }

    private static void dbWork(Runnable work, Runnable onDone) {
        DB_EXECUTOR.execute(() -> {
            try {
                work.run();
            } finally {
                MAIN_HANDLER.post(onDone);
            }
        });
    }

    public void loadMovies(String query, ListCallback<MovieModel> callback) {
        Call<List<MovieModel>> call = (query == null || query.trim().isEmpty())
                ? api.getMovies() : api.searchMovies(query.trim());
        call.enqueue(new Callback<List<MovieModel>>() {
            @Override
            public void onResponse(Call<List<MovieModel>> call, Response<List<MovieModel>> response) {
                if (response.isSuccessful() && response.body() != null) {
                    final List<MovieModel> fresh = response.body();
                    dbWork(() -> db.cacheMovies(fresh), () -> callback.onLoaded(fresh, false));
                } else {
                    readCachedMovies(query, callback);
                }
            }

            @Override
            public void onFailure(Call<List<MovieModel>> call, Throwable t) {
                readCachedMovies(query, callback);
            }
        });
    }

    private void readCachedMovies(String query, ListCallback<MovieModel> callback) {
        final List<MovieModel>[] holder = new List[]{Collections.emptyList()};
        dbWork(() -> {
            List<MovieModel> cached = db.getMovies();
            if (query != null && !query.trim().isEmpty()) {
                String needle = query.trim().toLowerCase(Locale.US);
                List<MovieModel> filtered = new ArrayList<>();
                for (MovieModel movie : cached) {
                    if (movie.title != null && movie.title.toLowerCase(Locale.US).contains(needle)) {
                        filtered.add(movie);
                    }
                }
                cached = filtered;
            }
            holder[0] = cached;
        }, () -> callback.onLoaded(holder[0], true));
    }

    public void loadSessions(String date, ListCallback<SessionModel> callback) {
        api.getSessions(date).enqueue(new Callback<List<SessionModel>>() {
            @Override
            public void onResponse(Call<List<SessionModel>> call, Response<List<SessionModel>> response) {
                if (response.isSuccessful() && response.body() != null) {
                    final List<SessionModel> fresh = response.body();
                    dbWork(() -> db.cacheSessions(fresh), () -> callback.onLoaded(fresh, false));
                } else {
                    readCachedSessions(callback);
                }
            }

            @Override
            public void onFailure(Call<List<SessionModel>> call, Throwable t) {
                readCachedSessions(callback);
            }
        });
    }

    private void readCachedSessions(ListCallback<SessionModel> callback) {
        final List<SessionModel>[] holder = new List[]{Collections.emptyList()};
        dbWork(() -> holder[0] = db.getSessions(), () -> callback.onLoaded(holder[0], true));
    }

    public void loadMovie(int id, ItemCallback<MovieModel> callback) {
        api.getMovie(id).enqueue(new Callback<MovieModel>() {
            @Override
            public void onResponse(Call<MovieModel> call, Response<MovieModel> response) {
                if (response.isSuccessful() && response.body() != null) {
                    final MovieModel fresh = response.body();
                    dbWork(() -> db.cacheMovies(Collections.singletonList(fresh)),
                            () -> callback.onLoaded(fresh, false));
                } else {
                    readCachedMovie(id, callback);
                }
            }

            @Override
            public void onFailure(Call<MovieModel> call, Throwable t) {
                readCachedMovie(id, callback);
            }
        });
    }

    private void readCachedMovie(int id, ItemCallback<MovieModel> callback) {
        final MovieModel[] holder = new MovieModel[1];
        dbWork(() -> holder[0] = db.getMovie(id), () -> {
            if (holder[0] != null) callback.onLoaded(holder[0], true);
            else callback.onError("Нет связи с сервером");
        });
    }

    public void createMovie(String title, String description, String status, int duration,
                            BookingCallback callback) {
        api.createMovie(new MovieCreateRequest(title, description, status, duration))
                .enqueue(new Callback<MovieModel>() {
                    @Override
                    public void onResponse(Call<MovieModel> call, Response<MovieModel> response) {
                        if (response.isSuccessful() && response.body() != null) {
                            final MovieModel created = response.body();
                            dbWork(() -> db.cacheMovies(Collections.singletonList(created)),
                                    () -> callback.onSuccess(false));
                        } else {
                            queueMovie(title, description, status, duration, callback);
                        }
                    }

                    @Override
                    public void onFailure(Call<MovieModel> call, Throwable t) {
                        queueMovie(title, description, status, duration, callback);
                    }
                });
    }

    private void queueMovie(String title, String description, String status, int duration,
                            BookingCallback callback) {
        dbWork(() -> db.queueMovie(title, description, status, duration),
                () -> callback.onSuccess(true));
    }

    public void bookSeats(SessionModel session, int row, int seat, double price, BookingCallback callback) {
        api.createBooking(new BookingRequest(session.id)).enqueue(new Callback<BookingModel>() {
            @Override
            public void onResponse(Call<BookingModel> call, Response<BookingModel> response) {
                if (!response.isSuccessful() || response.body() == null) {
                    queueBooking(session, row, seat, price, callback);
                    return;
                }
                api.createTicket(new TicketRequest(response.body().id, session.id, row, seat, price))
                        .enqueue(new Callback<TicketModel>() {
                            @Override
                            public void onResponse(Call<TicketModel> call, Response<TicketModel> ticketResponse) {
                                if (ticketResponse.isSuccessful()) callback.onSuccess(false);
                                else queueBooking(session, row, seat, price, callback);
                            }

                            @Override
                            public void onFailure(Call<TicketModel> call, Throwable t) {
                                queueBooking(session, row, seat, price, callback);
                            }
                        });
            }

            @Override
            public void onFailure(Call<BookingModel> call, Throwable t) {
                queueBooking(session, row, seat, price, callback);
            }
        });
    }

    private void queueBooking(SessionModel session, int row, int seat, double price, BookingCallback callback) {
        dbWork(() -> db.queueBooking(session.id, row, seat, price),
                () -> callback.onSuccess(true));
    }

    public void syncPending(BookingCallback callback) {
        final List<DatabaseHelper.PendingMovie>[] movies = new List[]{Collections.emptyList()};
        final List<DatabaseHelper.PendingBooking>[] bookings = new List[]{Collections.emptyList()};
        dbWork(
                () -> {
                    movies[0] = db.getPendingMovies();
                    bookings[0] = db.getPendingBookings();
                },
                () -> {
                    if (!movies[0].isEmpty()) syncNextMovie(movies[0], 0, bookings[0], callback);
                    else syncNextBooking(bookings[0], 0, callback);
                });
    }

    private void syncNextMovie(final List<DatabaseHelper.PendingMovie> movies, final int index,
                               final List<DatabaseHelper.PendingBooking> bookings,
                               BookingCallback callback) {
        if (index >= movies.size()) {
            syncNextBooking(bookings, 0, callback);
            return;
        }
        final DatabaseHelper.PendingMovie item = movies.get(index);
        api.createMovie(new MovieCreateRequest(item.title, item.description, item.status, item.duration))
                .enqueue(new Callback<MovieModel>() {
                    @Override
                    public void onResponse(Call<MovieModel> call, Response<MovieModel> response) {
                        if (!response.isSuccessful()) {
                            callback.onError("Не удалось синхронизировать фильм #" + item.id);
                            return;
                        }
                        dbWork(() -> db.deletePendingMovie(item.id),
                                () -> syncNextMovie(movies, index + 1, bookings, callback));
                    }

                    @Override
                    public void onFailure(Call<MovieModel> call, Throwable t) {
                        callback.onError("Нет связи при синхронизации");
                    }
                });
    }

    private void syncNextBooking(final List<DatabaseHelper.PendingBooking> bookings, final int index,
                                 BookingCallback callback) {
        if (index >= bookings.size()) {
            callback.onSuccess(false);
            return;
        }
        final DatabaseHelper.PendingBooking item = bookings.get(index);
        api.createBooking(new BookingRequest(item.sessionId)).enqueue(new Callback<BookingModel>() {
            @Override
            public void onResponse(Call<BookingModel> call, Response<BookingModel> response) {
                if (!response.isSuccessful() || response.body() == null) {
                    callback.onError("Не удалось синхронизировать бронирование #" + item.id);
                    return;
                }
                api.createTicket(new TicketRequest(response.body().id, item.sessionId,
                        item.row, item.seat, item.price)).enqueue(new Callback<TicketModel>() {
                    @Override
                    public void onResponse(Call<TicketModel> call, Response<TicketModel> ticketResponse) {
                        if (!ticketResponse.isSuccessful()) {
                            callback.onError("Не удалось синхронизировать билет #" + item.id);
                            return;
                        }
                        dbWork(() -> db.deletePending(item.id),
                                () -> syncNextBooking(bookings, index + 1, callback));
                    }

                    @Override
                    public void onFailure(Call<TicketModel> call, Throwable t) {
                        callback.onError("Нет связи при синхронизации");
                    }
                });
            }

            @Override
            public void onFailure(Call<BookingModel> call, Throwable t) {
                callback.onError("Нет связи при синхронизации");
            }
        });
    }

    public void pendingCountAsync(CountCallback callback) {
        final int[] holder = new int[1];
        dbWork(() -> holder[0] = db.getPendingMovies().size() + db.getPendingBookings().size(),
                () -> callback.onCount(holder[0]));
    }
}
