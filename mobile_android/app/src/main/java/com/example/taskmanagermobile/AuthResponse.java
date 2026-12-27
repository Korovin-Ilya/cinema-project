package com.example.taskmanagermobile;

public class AuthResponse {
    public String access;
    public String refresh;
    public User user;

    public static class User {
        public int id;
        public String username;
        public String email;
    }
}
