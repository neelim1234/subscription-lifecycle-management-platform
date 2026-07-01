"""
Customer-facing views.

GET  /api/v1/customer/profile/   → Retrieve own customer profile
PATCH /api/v1/customer/profile/  → Update own customer profile (partial)
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.permissions import IsCustomer
from .serializers import CustomerProfileSerializer, CustomerProfileUpdateSerializer


class CustomerProfileView(APIView):
    """
    GET  /api/v1/customer/profile/
    PATCH /api/v1/customer/profile/

    Customers manage their own profile. No access to other customer profiles.
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request):
        profile = request.user.customer_profile
        return Response(CustomerProfileSerializer(profile).data)

    def patch(self, request):
        profile = request.user.customer_profile
        serializer = CustomerProfileUpdateSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CustomerProfileSerializer(profile).data)
