package com.example.taskmanagermobile;

public class TicketRequest {
    public int booking;
    public int session;
    public int row;
    public int seat_number;
    public double price;

    public TicketRequest(int booking, int session, int row, int seatNumber, double price) {
        this.booking = booking;
        this.session = session;
        this.row = row;
        this.seat_number = seatNumber;
        this.price = price;
    }
}
