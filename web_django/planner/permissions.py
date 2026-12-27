from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """Anyone may read; only staff may create/update/delete."""

    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS or bool(
            request.user and request.user.is_staff
        )


class IsOwnerOrAdmin(permissions.BasePermission):
    """Bookings and tickets are visible and editable by their owner or staff."""

    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_staff:
            return True
        owner = getattr(obj, "user", None)
        if owner is None:
            booking = getattr(obj, "booking", None)
            owner = booking.user if booking else None
        return owner == request.user
