"""
SOC Dashboard — Custom permission: only is_soc_admin users.
"""
from rest_framework.permissions import BasePermission


class IsSOCAdmin(BasePermission):
    """
    Grants access only to authenticated users with is_soc_admin=True.
    Every SOC endpoint must use this permission class.
    """
    message = 'SOC Dashboard access requires administrator privileges.'

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'is_soc_admin', False)
        )
