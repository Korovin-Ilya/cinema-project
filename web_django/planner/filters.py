from django.db.models import Q
from django.utils.dateparse import parse_date


def filter_movies(queryset, params):
    """Shared filtering for the movies API and the HTML catalog."""
    genre = params.get("genre")
    tag = params.get("tag")
    movie_status = params.get("status")
    search = params.get("search") or params.get("q")

    if genre:
        queryset = queryset.filter(genre_id=genre)
    if tag:
        queryset = queryset.filter(tags__id=tag)
    if movie_status:
        queryset = queryset.filter(status_id=movie_status)
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )
    return queryset.distinct()


def filter_sessions(queryset, params):
    """Shared filtering for the sessions API and the HTML schedule."""
    movie = params.get("movie")
    hall = params.get("hall")
    cinema = params.get("cinema")
    day = params.get("date")

    if movie:
        queryset = queryset.filter(movie_id=movie)
    if hall:
        queryset = queryset.filter(hall_id=hall)
    if cinema:
        queryset = queryset.filter(hall__cinema_id=cinema)
    if day:
        parsed = parse_date(day)
        queryset = queryset.filter(starts_at__date=parsed) if parsed else queryset.none()
    return queryset
