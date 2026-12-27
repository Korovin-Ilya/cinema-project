package com.example.taskmanagermobile;

import java.util.List;

import retrofit2.Call;
import retrofit2.http.Body;
import retrofit2.http.GET;
import retrofit2.http.POST;
import retrofit2.http.Query;

public interface ApiService {
    @POST("api/register/")
    Call<AuthResponse> register(@Body Credentials credentials);

    @POST("api/token/")
    Call<AuthResponse> login(@Body Credentials credentials);

    @GET("api/movies/")
    Call<List<MovieModel>> getMovies();

    @GET("api/movies/")
    Call<List<MovieModel>> searchMovies(@Query("q") String query);

    @GET("api/movies/{id}/")
    Call<MovieModel> getMovie(@retrofit2.http.Path("id") int id);

    @POST("api/movies/")
    Call<MovieModel> createMovie(@Body MovieCreateRequest request);

    @GET("api/sessions/")
    Call<List<SessionModel>> getSessions(@Query("date") String date);

    @POST("api/bookings/")
    Call<BookingModel> createBooking(@Body BookingRequest request);

    @POST("api/tickets/")
    Call<TicketModel> createTicket(@Body TicketRequest request);
}
