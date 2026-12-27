from django.contrib import admin

from .models import (
    AuditLog,
    Booking,
    BookingStatus,
    Cinema,
    CinemaSession,
    CustomerProfile,
    Genre,
    Hall,
    Movie,
    MovieStatus,
    Review,
    SessionStatus,
    Tag,
    Ticket,
)


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "genre", "author", "premiere_date")
    list_filter = ("status", "genre")
    search_fields = ("title", "description")
    filter_horizontal = ("tags",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name", "owner")
    search_fields = ("name",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(MovieStatus)
class MovieStatusAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "sort_order")
    ordering = ("sort_order", "code")


@admin.register(SessionStatus)
class SessionStatusAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "sort_order")
    ordering = ("sort_order", "code")


@admin.register(BookingStatus)
class BookingStatusAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "sort_order")
    ordering = ("sort_order", "code")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("movie", "author", "created_at")
    list_filter = ("created_at",)
    search_fields = ("movie__title", "author__username", "text")


class HallInline(admin.TabularInline):
    model = Hall
    extra = 1


@admin.register(Cinema)
class CinemaAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "address")
    inlines = (HallInline,)


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("name", "cinema", "rows_count", "seats_per_row", "capacity", "is_active")
    list_filter = ("cinema", "is_active")
    search_fields = ("name", "cinema__name")
    readonly_fields = ("capacity",)


class TicketInline(admin.TabularInline):
    model = Ticket
    extra = 0


@admin.register(CinemaSession)
class CinemaSessionAdmin(admin.ModelAdmin):
    list_display = ("movie", "hall", "starts_at", "price", "status")
    list_filter = ("status", "hall__cinema", "starts_at")
    search_fields = ("movie__title", "hall__name", "hall__cinema__name")
    date_hierarchy = "starts_at"


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("user__username", "session__movie__title")
    inlines = (TicketInline,)
    readonly_fields = ("created_at",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "session", "row", "seat_number", "price")
    list_filter = ("session__hall__cinema", "session__starts_at")
    search_fields = ("booking__user__username", "session__movie__title")


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "bonus_points")
    search_fields = ("user__username", "phone")
    raw_id_fields = ("user",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "event_type", "movie_title", "seat_label", "amount")
    list_filter = ("event_type",)
    search_fields = ("movie_title", "message")
    readonly_fields = (
        "event_type",
        "entity",
        "entity_id",
        "movie_title",
        "session_starts_at",
        "seat_label",
        "amount",
        "message",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
