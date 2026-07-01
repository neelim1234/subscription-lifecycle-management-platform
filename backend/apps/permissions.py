"""
Shared permission classes for the Subscription Lifecycle Management Platform.

All permission classes extend DRF's BasePermission.

Design:
- Role-level permissions (IsBusinessAdmin, IsCustomer) check `user.role` from the DB user object.
- Object-level permissions (IsOwnerBusiness, IsOwnerCustomer) read business_id from the
  JWT payload via `request.auth` to avoid an extra DB query per request.

Usage:
    class MyView(APIView):
        permission_classes = [IsAuthenticated, IsBusinessAdmin]  # class-level
        # or
        self.check_object_permissions(request, obj)              # object-level
"""

from rest_framework.permissions import BasePermission


class IsBusinessAdmin(BasePermission):
    """
    Grants access only to authenticated users with role == 'business'.

    Used on all business-facing views (profile, plans, dashboard, etc.).
    """

    message = 'Access restricted to registered business administrators.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'business'
        )


class IsCustomer(BasePermission):
    """
    Grants access only to authenticated users with role == 'customer'.

    Used on all customer-facing views (profile, subscriptions, etc.).
    """

    message = 'Access restricted to registered customers.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'customer'
        )


class IsOwnerBusiness(BasePermission):
    """
    Object-level permission — verifies that the requested object belongs to the
    authenticated business admin.

    Reads `business_id` from the JWT payload (request.auth) to avoid an extra
    DB lookup. Falls back gracefully if the claim is missing.

    The object must expose a `business_id` attribute (FK to BusinessProfile).
    """

    message = 'You do not have permission to access this resource.'

    def has_object_permission(self, request, view, obj):
        jwt_business_id = request.auth.get('business_id') if request.auth else None
        if not jwt_business_id:
            return False
        return str(getattr(obj, 'business_id', None)) == jwt_business_id


class IsOwnerCustomer(BasePermission):
    """
    Object-level permission — verifies that the requested object belongs to the
    authenticated customer.

    The object must expose a `customer_id` attribute (FK to CustomerProfile).
    """

    message = 'You do not have permission to access this resource.'

    def has_object_permission(self, request, view, obj):
        try:
            customer_profile = request.user.customer_profile
        except Exception:
            return False
        return str(getattr(obj, 'customer_id', None)) == str(customer_profile.id)
