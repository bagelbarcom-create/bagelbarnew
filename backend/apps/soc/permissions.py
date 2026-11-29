from rest_framework.permissions import BasePermission


class IsSOCAdmin(BasePermission):
    """Allow authenticated SOC admins and Django superusers."""

    message = "SOC Dashboard access requires administrator privileges."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated
            and (user.is_superuser or getattr(user, "is_soc_admin", False))
        )
