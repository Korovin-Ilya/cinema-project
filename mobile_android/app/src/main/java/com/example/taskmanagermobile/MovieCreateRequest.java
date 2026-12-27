package com.example.taskmanagermobile;

public class MovieCreateRequest {
    public String title;
    public String description;
    public String status;
    public int duration;

    public MovieCreateRequest(String title, String description, String status, int duration) {
        this.title = title;
        this.description = description;
        this.status = status;
        this.duration = duration;
    }
}
