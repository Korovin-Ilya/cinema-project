from django.contrib.auth.models import User
from rest_framework import serializers

from .models import (
    Booking,
    BookingStatus,
    Cinema,
    CinemaSession,
    Genre,
    Hall,
    Movie,
    MovieStatus,
    Review,
    SessionStatus,
    Tag,
    Ticket,
)


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ("id", "username", "email", "password")
        extra_kwargs = {"email": {"required": False}}

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email")


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = "__all__"


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = "__all__"


class ReviewSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = "__all__"


class MovieBriefSerializer(serializers.ModelSerializer):
    status = serializers.SlugRelatedField(
        slug_field="code", queryset=MovieStatus.objects.all(), required=False
    )

    class Meta:
        model = Movie
        fields = ("id", "title", "status", "duration", "premiere_date")


class MovieSerializer(serializers.ModelSerializer):
    status = serializers.SlugRelatedField(
        slug_field="code", queryset=MovieStatus.objects.all(), required=False
    )
    genre_details = GenreSerializer(source="genre", read_only=True)
    tags_details = TagSerializer(source="tags", many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    author_details = UserSerializer(source="author", read_only=True)

    class Meta:
        model = Movie
        fields = "__all__"
        read_only_fields = ("author",)


class CinemaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cinema
        fields = "__all__"


class HallBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hall
        fields = ("id", "name", "rows_count", "seats_per_row", "is_active", "capacity")


class HallSerializer(serializers.ModelSerializer):
    cinema_name = serializers.CharField(source="cinema.name", read_only=True)
    capacity = serializers.IntegerField(read_only=True)

    class Meta:
        model = Hall
        fields = "__all__"
        read_only_fields = ("cinema_name", "capacity")
        validators = []  # duplicate hall names are reported by validate()

    def validate(self, attrs):
        cinema = attrs.get("cinema") or getattr(self.instance, "cinema", None)
        name = attrs.get("name", getattr(self.instance, "name", None))
        duplicates = Hall.objects.filter(cinema=cinema, name=name)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if cinema and name and duplicates.exists():
            raise serializers.ValidationError({"name": "Зал с таким названием уже есть в этом кинотеатре."})
        return attrs


class CinemaSessionSerializer(serializers.ModelSerializer):
    status = serializers.SlugRelatedField(
        slug_field="code", queryset=SessionStatus.objects.all(), required=False
    )
    movie_details = MovieBriefSerializer(source="movie", read_only=True)
    hall_details = HallBriefSerializer(source="hall", read_only=True)

    class Meta:
        model = CinemaSession
        fields = "__all__"
        validators = []  # hall/time clashes are reported by validate()

    def validate(self, attrs):
        hall = attrs.get("hall") or getattr(self.instance, "hall", None)
        movie = attrs.get("movie") or getattr(self.instance, "movie", None)
        starts_at = attrs.get("starts_at", getattr(self.instance, "starts_at", None))

        if hall and not hall.is_active:
            raise serializers.ValidationError({"hall": "Нельзя назначить сеанс в неактивный зал."})
        if movie and movie.status_id == "archive":
            raise serializers.ValidationError({"movie": "Нельзя назначить сеанс для архивного фильма."})

        if hall and starts_at:
            clashes = CinemaSession.objects.filter(hall=hall, starts_at=starts_at)
            if self.instance:
                clashes = clashes.exclude(pk=self.instance.pk)
            if clashes.exists():
                raise serializers.ValidationError({"starts_at": "Это время уже занято в выбранном зале."})
        return attrs


class TicketSerializer(serializers.ModelSerializer):
    # Price is always assigned by the server from the selected session.
    price = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = Ticket
        fields = "__all__"
        read_only_fields = ("created_at",)
        validators = []  # seat conflicts are reported by validate()

    def validate(self, attrs):
        booking = attrs.get("booking") or getattr(self.instance, "booking", None)
        session = attrs.get("session") or getattr(self.instance, "session", None)
        row = attrs.get("row", getattr(self.instance, "row", None))
        seat = attrs.get("seat_number", getattr(self.instance, "seat_number", None))

        if booking and session and booking.session_id != session.pk:
            raise serializers.ValidationError({"session": "Сеанс билета должен совпадать с сеансом бронирования."})

        if session:
            # Ignore any client-supplied price; it must match the session price.
            attrs["price"] = session.price

        if session and row and seat:
            hall = session.hall
            if row > hall.rows_count:
                raise serializers.ValidationError({"row": "Такого ряда нет в выбранном зале."})
            if seat > hall.seats_per_row:
                raise serializers.ValidationError({"seat_number": "Такого места нет в выбранном ряду."})

            taken = Ticket.objects.filter(session=session, row=row, seat_number=seat)
            if self.instance:
                taken = taken.exclude(pk=self.instance.pk)
            if taken.exists():
                raise serializers.ValidationError({"seat_number": "Это место уже продано на данный сеанс."})
        return attrs


class BookingSerializer(serializers.ModelSerializer):
    status = serializers.SlugRelatedField(
        slug_field="code", queryset=BookingStatus.objects.all(), required=False
    )
    user = UserSerializer(read_only=True)
    session_details = CinemaSessionSerializer(source="session", read_only=True)
    tickets = TicketSerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = "__all__"
