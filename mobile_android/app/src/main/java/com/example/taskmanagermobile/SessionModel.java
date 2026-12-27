package com.example.taskmanagermobile;

import java.io.Serializable;

public class SessionModel implements Serializable {
    public int id;
    public int movie;
    public int hall;
    public String starts_at;
    public String price;
    public String status;
    public MovieBrief movie_details;
    public HallBrief hall_details;

    public static class MovieBrief implements Serializable {
        public int id;
        public String title;
    }

    public static class HallBrief implements Serializable {
        public int id;
        public String name;
        public int rows_count;
        public int seats_per_row;
    }

    public String getMovieTitle() {
        return movie_details != null && movie_details.title != null
                ? movie_details.title : "Фильм #" + movie;
    }

    public String getHallLabel() {
        if (hall_details == null) return "Зал #" + hall;
        return hall_details.name + " (" + hall_details.rows_count + "×" + hall_details.seats_per_row + ")";
    }
}
