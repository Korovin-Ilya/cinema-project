from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from planner.views import (
    BookingViewSet,
    CinemaSessionViewSet,
    CinemaStatsView,
    CinemaViewSet,
    GenreViewSet,
    HallViewSet,
    MovieViewSet,
    RegisterView,
    ReviewViewSet,
    TagViewSet,
    TicketViewSet,
    StatsView,
    UserViewSet,
    movie_detail_view,
    movie_list_view,
    schedule_view,
)

router = DefaultRouter()
router.register(r"genres", GenreViewSet, basename="genre")
router.register(r"tags", TagViewSet, basename="tag")
router.register(r"movies", MovieViewSet, basename="movie")
router.register(r"reviews", ReviewViewSet, basename="review")
router.register(r"cinemas", CinemaViewSet, basename="cinema")
router.register(r"halls", HallViewSet, basename="hall")
router.register(r"sessions", CinemaSessionViewSet, basename="session")
router.register(r"bookings", BookingViewSet, basename="booking")
router.register(r"tickets", TicketViewSet, basename="ticket")
router.register(r"users", UserViewSet, basename="user")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/register/", RegisterView.as_view(), name="register"),
    path("api/stats/", StatsView.as_view(), name="stats"),
    path("api/stats/cinemas/", CinemaStatsView.as_view(), name="stats-cinemas"),
    path("api-auth/", include("rest_framework.urls")),
    path("movies/<int:pk>/", movie_detail_view, name="movie_detail"),
    path("sessions/", schedule_view, name="schedule"),
    path("", movie_list_view, name="home"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]
