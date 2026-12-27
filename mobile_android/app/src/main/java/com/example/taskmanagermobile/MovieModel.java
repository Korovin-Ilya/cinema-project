package com.example.taskmanagermobile;

import java.io.Serializable;

public class MovieModel implements Serializable {
    public int id;
    public String title;
    public String description;
    public String status;
    public int duration;
    public String premiere_date;
    public int genre;

    public int getId() { return id; }
    public String getTitle() { return title; }
    public String getDescription() { return description; }
    public String getStatus() { return status; }
    public int getDuration() { return duration; }
    public String getPremiereDate() { return premiere_date; }
}
