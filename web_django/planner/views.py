from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Avg, Count, DecimalField, F, Sum
from django.db.models.functions import Coalesce, Round
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .filters import filter_movies, filter_sessions
from .forms import MovieForm
from .models import (
    Booking,
    Cinema,
    CinemaSession,
    Genre,
    Hall,
    Movie,
    MovieStatus,
    Review,
    Tag,
    Ticket,
)
from .permissions import IsAdminOrReadOnly, IsOwnerOrAdmin
from .serializers import (
    BookingSerializer,
    CinemaSerializer,
    CinemaSessionSerializer,
    GenreSerializer,
    HallSerializer,
    MovieSerializer,
    RegisterSerializer,
    ReviewSerializer,
    TagSerializer,
    TicketSerializer,
    UserSerializer,
)


# --- Auth ---
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


# --- API: admin helpers for the desktop panel ---
class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    queryset = User.objects.all().order_by("id")


class StatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(
            {
                "movies": Movie.objects.count(),
                "sessions": CinemaSession.objects.count(),
                "halls": Hall.objects.count(),
                "bookings": Booking.objects.count(),
                "tickets": Ticket.objects.count(),
                "users": User.objects.count(),
            }
        )


class CinemaStatsView(APIView):
    """Сводная статистика по кинотеатрам: JOIN, GROUP BY и агрегатные функции."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        sessions = CinemaSession.objects.filter(status_id="scheduled")
        cinema_id = request.query_params.get("cinema")
        if cinema_id:
            sessions = sessions.filter(hall__cinema_id=cinema_id)

        revenue = Coalesce(
            Sum("tickets__price"),
            0,
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
        rows = (
            sessions.values(cinema=F("hall__cinema__name"))
            .annotate(
                sessions_count=Count("id", distinct=True),
                tickets_count=Count("tickets"),
                revenue=revenue,
                avg_ticket=Coalesce(
                    Round(Avg("tickets__price"), 2),
                    0,
                    output_field=DecimalField(max_digits=10, decimal_places=2),
                ),
            )
            .filter(tickets_count__gt=0)
            .order_by("-revenue")
        )
        return Response(list(rows))


# --- API: movies and dictionaries ---
class GenreViewSet(viewsets.ModelViewSet):
    serializer_class = GenreSerializer

    def get_queryset(self):
        queryset = Genre.objects.all()
        search = self.request.query_params.get("search")
        return queryset.filter(name__icontains=search) if search else queryset


class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer

    def get_queryset(self):
        queryset = Tag.objects.all()
        search = self.request.query_params.get("search")
        return queryset.filter(name__icontains=search) if search else queryset


class MovieViewSet(viewsets.ModelViewSet):
    serializer_class = MovieSerializer

    def get_queryset(self):
        queryset = (
            Movie.objects.select_related("genre", "author")
            .prefetch_related("tags", "reviews")
            .order_by("-premiere_date", "title")
        )
        return filter_movies(queryset, self.request.query_params)

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer

    def get_queryset(self):
        queryset = Review.objects.select_related("author", "movie").all()
        movie = self.request.query_params.get("movie")
        return queryset.filter(movie_id=movie) if movie else queryset

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


# --- API: cinema infrastructure (admin writes, public reads) ---
class CinemaViewSet(viewsets.ModelViewSet):
    serializer_class = CinemaSerializer
    permission_classes = [IsAdminOrReadOnly]
    queryset = Cinema.objects.all()


class HallViewSet(viewsets.ModelViewSet):
    serializer_class = HallSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        queryset = Hall.objects.select_related("cinema").all()
        cinema = self.request.query_params.get("cinema")
        return queryset.filter(cinema_id=cinema) if cinema else queryset


class CinemaSessionViewSet(viewsets.ModelViewSet):
    serializer_class = CinemaSessionSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        queryset = CinemaSession.objects.select_related("movie", "hall__cinema").all()
        return filter_sessions(queryset, self.request.query_params)


# --- API: bookings and tickets (owner or admin) ---
class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        queryset = Booking.objects.select_related(
            "user", "session__movie", "session__hall"
        ).prefetch_related("tickets")
        return queryset if self.request.user.is_staff else queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        session = serializer.validated_data.get("session")
        if session and session.status_id == "cancelled":
            raise ValidationError({"session": "Нельзя бронировать отменённый сеанс."})
        serializer.save(user=self.request.user, status_id="pending")


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        queryset = Ticket.objects.select_related(
            "booking__user", "session__movie", "session__hall"
        )
        return (
            queryset
            if self.request.user.is_staff
            else queryset.filter(booking__user=self.request.user)
        )

    def perform_create(self, serializer):
        booking = serializer.validated_data["booking"]
        if not self.request.user.is_staff and booking.user_id != self.request.user.pk:
            raise PermissionDenied("Нельзя добавлять билеты к чужому бронированию.")
        serializer.save()


# --- Site ---
def movie_list_view(request):
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        form = MovieForm(request.POST)
        if form.is_valid():
            movie = form.save(commit=False)
            movie.author = request.user
            movie.save()
            messages.success(request, "Фильм успешно сохранён и добавлен в афишу.")
            return redirect("home")
    else:
        form = MovieForm()

    queryset = (
        Movie.objects.select_related("genre")
        .prefetch_related("tags")
        .order_by("-premiere_date", "title")
    )
    movies = filter_movies(queryset, request.GET)
    paginator = Paginator(movies, 6)
    page = paginator.get_page(request.GET.get("page"))

    query = request.GET.copy()
    query.pop("page", None)

    return render(
        request,
        "planner/movie_list.html",
        {
            "movies": page,
            "form": form,
            "genres": Genre.objects.all(),
            "tags": Tag.objects.all(),
            "status_choices": [
                (item.code, item.name) for item in MovieStatus.objects.all()
            ],
            "querystring": query.urlencode(),
        },
    )


def movie_detail_view(request, pk):
    movie = get_object_or_404(
        Movie.objects.select_related("genre", "author").prefetch_related(
            "tags", "reviews__author"
        ),
        pk=pk,
    )
    sessions = movie.cinema_sessions.select_related("hall__cinema").order_by("starts_at")
    return render(
        request,
        "planner/movie_detail.html",
        {"movie": movie, "sessions": sessions},
    )


def schedule_view(request):
    queryset = CinemaSession.objects.select_related("movie", "hall__cinema").order_by(
        "starts_at"
    )
    return render(
        request,
        "planner/schedule.html",
        {
            "sessions": filter_sessions(queryset, request.GET),
            "cinemas": Cinema.objects.all(),
            "movies": Movie.objects.all(),
        },
    )
