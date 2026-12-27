using System.ComponentModel;
using System.ComponentModel.DataAnnotations;

namespace TaskManagerDesktop;

public class MovieDto
{
    public int Id { get; set; }
    [Display(Name = "Название")] public string Title { get; set; } = "";
    [Display(Name = "Описание")] public string? Description { get; set; }
    [Browsable(false)] public string Status { get; set; } = "";
    [Display(Name = "Длительность")] public int Duration { get; set; }
    [Display(Name = "Премьера")] public string? PremiereDate { get; set; }
    [Display(Name = "Жанр ID")] public int? Genre { get; set; }
    [Display(Name = "Автор ID")] public int Author { get; set; }
    [Display(Name = "Статус")] public string StatusLabel => StatusLabels.Movie(Status);
}

public class CinemaDto
{
    public int Id { get; set; }
    [Display(Name = "Название")] public string Name { get; set; } = "";
    [Display(Name = "Адрес")] public string Address { get; set; } = "";
    [Display(Name = "Телефон")] public string? Phone { get; set; }
    [Display(Name = "Работает")] public bool IsActive { get; set; }
}

public class HallDto
{
    public int Id { get; set; }
    [Browsable(false)] public int Cinema { get; set; }
    [Display(Name = "Кинотеатр ID")] public int CinemaId => Cinema;
    [Display(Name = "Название")] public string Name { get; set; } = "";
    [Display(Name = "Ряды")] public int RowsCount { get; set; }
    [Display(Name = "Мест в ряду")] public int SeatsPerRow { get; set; }
    [Display(Name = "Вместимость")] public int Capacity => RowsCount * SeatsPerRow;
    [Display(Name = "Доступен")] public bool IsActive { get; set; }
}

public class MovieBriefDto
{
    public int Id { get; set; }
    public string Title { get; set; } = "";
}

public class HallBriefDto
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
}

public class SessionDto
{
    public int Id { get; set; }
    [Browsable(false)] public int Movie { get; set; }
    [Browsable(false)] public int Hall { get; set; }
    [Browsable(false)] public MovieBriefDto? MovieDetails { get; set; }
    [Browsable(false)] public HallBriefDto? HallDetails { get; set; }
    [Display(Name = "Фильм")] public string MovieTitle => MovieDetails?.Title ?? $"#{Movie}";
    [Display(Name = "Зал")] public string HallLabel => HallDetails?.Name ?? $"#{Hall}";
    [Display(Name = "Начало")] public string StartsAt { get; set; } = "";
    [Display(Name = "Цена")] public decimal Price { get; set; }
    [Browsable(false)] public string Status { get; set; } = "";
    [Display(Name = "Статус")] public string StatusLabel => StatusLabels.Session(Status);
}

public class BookingDto
{
    public int Id { get; set; }
    [Display(Name = "Сеанс ID")] public int Session { get; set; }
    [Browsable(false)] public string Status { get; set; } = "";
    [Display(Name = "Статус")] public string StatusLabel => StatusLabels.Booking(Status);
    [Display(Name = "Создано")] public string? CreatedAt { get; set; }
}

public class TicketDto
{
    public int Id { get; set; }
    [Display(Name = "Бронирование ID")] public int Booking { get; set; }
    [Display(Name = "Сеанс ID")] public int Session { get; set; }
    [Display(Name = "Ряд")] public int Row { get; set; }
    [Display(Name = "Место")] public int SeatNumber { get; set; }
    [Display(Name = "Цена")] public decimal Price { get; set; }
}

public class UserDto
{
    public int Id { get; set; }
    [Display(Name = "Имя пользователя")] public string Username { get; set; } = "";
    [Display(Name = "Email")] public string? Email { get; set; }
}

public class StatsDto
{
    [Display(Name = "Фильмы")] public int Movies { get; set; }
    [Display(Name = "Сеансы")] public int Sessions { get; set; }
    [Display(Name = "Залы")] public int Halls { get; set; }
    [Display(Name = "Бронирования")] public int Bookings { get; set; }
    [Display(Name = "Билеты")] public int Tickets { get; set; }
    [Display(Name = "Пользователи")] public int Users { get; set; }
}

public class CinemaStatsDto
{
    [Display(Name = "Кинотеатр")] public string Cinema { get; set; } = "";
    [Display(Name = "Сеансов")] public int SessionsCount { get; set; }
    [Display(Name = "Билетов")] public int TicketsCount { get; set; }
    [Display(Name = "Выручка, ₽")] public decimal Revenue { get; set; }
    [Display(Name = "Средний чек, ₽")] public decimal AvgTicket { get; set; }
}

internal static class StatusLabels
{
    public static string Movie(string code) => code switch
    {
        "soon" => "Скоро в прокате",
        "now" => "В прокате",
        "archive" => "Архив",
        _ => code
    };

    public static string Session(string code) => code switch
    {
        "scheduled" => "Запланирован",
        "cancelled" => "Отменён",
        "completed" => "Завершён",
        _ => code
    };

    public static string Booking(string code) => code switch
    {
        "pending" => "Ожидает подтверждения",
        "confirmed" => "Подтверждено",
        "cancelled" => "Отменено",
        _ => code
    };
}
