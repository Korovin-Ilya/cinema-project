from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Genre(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название жанра")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        verbose_name="Владелец",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name"], name="unique_genre_name_per_owner"
            ),
            models.CheckConstraint(
                condition=~Q(name=""), name="genre_name_not_empty"
            ),
        ]
        verbose_name = "Жанр"
        verbose_name_plural = "Жанры"

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name="Тег")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(name=""), name="tag_name_not_empty"
            )
        ]

    def __str__(self):
        return self.name


class MovieStatus(models.Model):
    code = models.CharField(max_length=20, unique=True, verbose_name="Код статуса")
    name = models.CharField(max_length=60, verbose_name="Название статуса")
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="Порядок")

    class Meta:
        ordering = ["sort_order", "code"]
        verbose_name = "Статус фильма"
        verbose_name_plural = "Статусы фильмов"

    def __str__(self):
        return self.name


class Movie(models.Model):
    title = models.CharField(max_length=200, verbose_name="Название фильма")
    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    status = models.ForeignKey(
        MovieStatus,
        to_field="code",
        db_column="status",
        on_delete=models.PROTECT,
        default="soon",
        related_name="movies",
        verbose_name="Статус",
    )
    duration = models.IntegerField(
        default=90,
        validators=[MinValueValidator(1)],
        verbose_name="Длительность (мин)",
    )
    premiere_date = models.DateTimeField(
        null=True, blank=True, verbose_name="Дата премьеры"
    )
    genre = models.ForeignKey(
        Genre,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="movies",
        verbose_name="Жанр",
    )
    tags = models.ManyToManyField(
        Tag, blank=True, related_name="movies", verbose_name="Теги"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="movies",
        verbose_name="Добавил",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(title=""), name="movie_title_not_empty"
            ),
            models.CheckConstraint(
                condition=Q(duration__gte=1), name="movie_duration_positive"
            ),
        ]
        indexes = [
            models.Index(fields=["title"], name="movie_title_idx"),
            models.Index(fields=["status", "title"], name="movie_status_title_idx"),
            models.Index(fields=["premiere_date"], name="movie_premiere_idx"),
        ]
        verbose_name = "Фильм"
        verbose_name_plural = "Фильмы"

    def __str__(self):
        return self.title


class Review(models.Model):
    movie = models.ForeignKey(
        Movie, on_delete=models.CASCADE, related_name="reviews", verbose_name="Фильм"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        verbose_name="Автор отзыва",
    )
    text = models.TextField(verbose_name="Текст отзыва")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(text=""), name="review_text_not_empty"
            )
        ]
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"

    def __str__(self):
        return f"Отзыв от {self.author.username} к {self.movie.title}"


class Cinema(models.Model):
    name = models.CharField(max_length=150, verbose_name="Название кинотеатра")
    address = models.CharField(max_length=255, verbose_name="Адрес")
    phone = models.CharField(max_length=30, blank=True, verbose_name="Телефон")
    is_active = models.BooleanField(default=True, verbose_name="Работает")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(name="") & ~Q(address=""),
                name="cinema_name_address_not_empty",
            )
        ]
        verbose_name = "Кинотеатр"
        verbose_name_plural = "Кинотеатры"

    def __str__(self):
        return self.name


class Hall(models.Model):
    cinema = models.ForeignKey(
        Cinema,
        on_delete=models.CASCADE,
        related_name="halls",
        verbose_name="Кинотеатр",
    )
    name = models.CharField(max_length=100, verbose_name="Название зала")
    rows_count = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], verbose_name="Количество рядов"
    )
    seats_per_row = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], verbose_name="Мест в ряду"
    )
    is_active = models.BooleanField(default=True, verbose_name="Доступен")

    class Meta:
        ordering = ["cinema__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["cinema", "name"], name="unique_hall_name_per_cinema"
            ),
            models.CheckConstraint(
                condition=Q(rows_count__gte=1) & Q(seats_per_row__gte=1),
                name="hall_dimensions_positive",
            ),
            models.CheckConstraint(
                condition=~Q(name=""), name="hall_name_not_empty"
            ),
        ]
        verbose_name = "Кинозал"
        verbose_name_plural = "Кинозалы"

    @property
    def capacity(self):
        return self.rows_count * self.seats_per_row

    def __str__(self):
        return f"{self.cinema.name} — {self.name}"


class SessionStatus(models.Model):
    code = models.CharField(max_length=20, unique=True, verbose_name="Код статуса")
    name = models.CharField(max_length=60, verbose_name="Название статуса")
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="Порядок")

    class Meta:
        ordering = ["sort_order", "code"]
        verbose_name = "Статус сеанса"
        verbose_name_plural = "Статусы сеансов"

    def __str__(self):
        return self.name


class CinemaSession(models.Model):
    movie = models.ForeignKey(
        Movie,
        on_delete=models.PROTECT,
        related_name="cinema_sessions",
        verbose_name="Фильм",
    )
    hall = models.ForeignKey(
        Hall,
        on_delete=models.PROTECT,
        related_name="cinema_sessions",
        verbose_name="Зал",
    )
    starts_at = models.DateTimeField(verbose_name="Начало сеанса")
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Цена билета",
    )
    status = models.ForeignKey(
        SessionStatus,
        to_field="code",
        db_column="status",
        on_delete=models.PROTECT,
        default="scheduled",
        related_name="cinema_sessions",
        verbose_name="Статус",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создан")

    class Meta:
        ordering = ["starts_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["hall", "starts_at"], name="unique_session_start_in_hall"
            ),
            models.CheckConstraint(
                condition=Q(price__gte=0), name="cinema_session_price_nonnegative"
            ),
        ]
        indexes = [
            models.Index(fields=["starts_at"], name="session_starts_idx"),
            models.Index(
                fields=["movie", "starts_at"], name="session_movie_start_idx"
            ),
        ]
        verbose_name = "Киносеанс"
        verbose_name_plural = "Киносеансы"

    def clean(self):
        super().clean()
        if self.hall_id and not self.hall.is_active:
            raise ValidationError({"hall": "Нельзя назначить сеанс в неактивный зал."})
        if self.movie_id and self.movie.status_id == "archive":
            raise ValidationError({"movie": "Нельзя назначить сеанс для архивного фильма."})

    def __str__(self):
        return f"{self.movie.title} — {self.starts_at:%d.%m.%Y %H:%M}"


class BookingStatus(models.Model):
    code = models.CharField(max_length=20, unique=True, verbose_name="Код статуса")
    name = models.CharField(max_length=60, verbose_name="Название статуса")
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="Порядок")

    class Meta:
        ordering = ["sort_order", "code"]
        verbose_name = "Статус бронирования"
        verbose_name_plural = "Статусы бронирования"

    def __str__(self):
        return self.name


class Booking(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cinema_bookings",
        verbose_name="Пользователь",
    )
    session = models.ForeignKey(
        CinemaSession,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="Сеанс",
    )
    status = models.ForeignKey(
        BookingStatus,
        to_field="code",
        db_column="status",
        on_delete=models.PROTECT,
        default="pending",
        related_name="bookings",
        verbose_name="Статус бронирования",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата бронирования")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["status", "created_at"], name="booking_status_created_idx"
            ),
            models.Index(
                fields=["user", "created_at"], name="booking_user_created_idx"
            ),
        ]
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"

    def __str__(self):
        return f"Бронирование №{self.pk} — {self.user}"


class Ticket(models.Model):
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name="tickets",
        verbose_name="Бронирование",
    )
    session = models.ForeignKey(
        CinemaSession,
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Сеанс",
    )
    row = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], verbose_name="Ряд"
    )
    seat_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], verbose_name="Место"
    )
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Цена билета",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата оформления")

    class Meta:
        ordering = ["session__starts_at", "row", "seat_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "row", "seat_number"],
                name="unique_seat_per_cinema_session",
            ),
            models.CheckConstraint(
                condition=Q(row__gte=1) & Q(seat_number__gte=1) & Q(price__gte=0),
                name="ticket_seat_and_price_valid",
            ),
        ]
        verbose_name = "Билет"
        verbose_name_plural = "Билеты"

    def clean(self):
        super().clean()
        errors = {}
        if self.booking_id and self.session_id:
            if self.booking.session_id != self.session_id:
                errors["session"] = "Сеанс билета должен совпадать с сеансом бронирования."
        if self.session_id and self.row and self.seat_number:
            hall = self.session.hall
            if self.row > hall.rows_count:
                errors["row"] = "Такого ряда нет в выбранном зале."
            if self.seat_number > hall.seats_per_row:
                errors["seat_number"] = "Такого места нет в выбранном ряду."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"Билет: сеанс {self.session_id}, ряд {self.row}, место {self.seat_number}"


class CustomerProfile(models.Model):
    """Дополнительные данные зрителя (связь один-к-одному с пользователем)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cinema_profile",
        verbose_name="Пользователь",
    )
    phone = models.CharField(max_length=30, blank=True, verbose_name="Телефон")
    bonus_points = models.PositiveIntegerField(default=0, verbose_name="Бонусные баллы")

    class Meta:
        verbose_name = "Профиль зрителя"
        verbose_name_plural = "Профили зрителей"

    def __str__(self):
        return f"Профиль: {self.user.username}"


class AuditLog(models.Model):
    """Журнал событий базы данных, заполняемый триггерами."""

    event_type = models.CharField(max_length=40, verbose_name="Тип события")
    entity = models.CharField(max_length=40, verbose_name="Сущность")
    entity_id = models.BigIntegerField(
        null=True, blank=True, verbose_name="Идентификатор записи"
    )
    movie_title = models.CharField(
        max_length=200, blank=True, verbose_name="Фильм"
    )
    session_starts_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Начало сеанса"
    )
    seat_label = models.CharField(
        max_length=40, blank=True, verbose_name="Место"
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Сумма",
    )
    message = models.TextField(blank=True, verbose_name="Сообщение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата события")

    class Meta:
        db_table = "audit_log"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["event_type", "created_at"],
                name="audit_event_created_idx",
            )
        ]
        verbose_name = "Запись журнала"
        verbose_name_plural = "Журнал событий"

    def __str__(self):
        return f"{self.event_type}: {self.message}"
