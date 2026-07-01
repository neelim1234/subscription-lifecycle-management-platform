"""
Auth views for the Subscription Lifecycle Management Platform.

SignupView              POST /api/v1/auth/signup/         Public
LoginView               POST /api/v1/auth/login/          Public
TokenRefreshCookieView  POST /api/v1/auth/token/refresh/  Cookie-based
LogoutView              POST /api/v1/auth/logout/         Authenticated

JWT Strategy:
- Access token  → returned in response body (stored in frontend memory/localStorage)
- Refresh token → delivered as HttpOnly cookie (never accessible to JavaScript)

Refresh token rotation is handled by simplejwt's TokenRefreshSerializer
(which respects ROTATE_REFRESH_TOKENS and BLACKLIST_AFTER_ROTATION settings).
"""

from django.conf import settings

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken

from drf_spectacular.utils import extend_schema
from .serializers import (
    SignupSerializer, 
    LoginSerializer, 
    CustomTokenObtainPairSerializer,
    AuthResponseSerializer,
    TokenRefreshResponseSerializer,
)



# ─── Cookie Helper ────────────────────────────────────────────────────────────

def _set_refresh_cookie(response, refresh_token_str):
    """
    Attaches the refresh token as an HttpOnly cookie to the response.

    Cookie settings are read from Django settings (REFRESH_COOKIE_*) so
    they can be configured per environment without changing view code.

    Args:
        response: DRF Response object to attach the cookie to.
        refresh_token_str: Serialized refresh token string.
    """
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token_str,
        httponly=settings.REFRESH_COOKIE_HTTPONLY,
        secure=settings.REFRESH_COOKIE_SECURE,
        samesite=settings.REFRESH_COOKIE_SAMESITE,
        max_age=settings.REFRESH_COOKIE_MAX_AGE,
        path='/',
    )


# ─── Views ────────────────────────────────────────────────────────────────────

@extend_schema(
    request=SignupSerializer,
    responses={201: AuthResponseSerializer},
    tags=['Auth']
)
class SignupView(APIView):
    """
    POST /api/v1/auth/signup/

    Unified signup endpoint for business admins and customers.
    Role is specified via the `role` field in the request body.

    Request body (business):
        { "email", "password", "role": "business", "business_name", "business_type"? }

    Request body (customer):
        { "email", "password", "role": "customer", "full_name", "phone"? }

    Response:
        201 Created
        {
            "access": "<access_token>",
            "user": { "id", "email", "role" }
        }
        + HttpOnly cookie: refresh_token

    Errors:
        400 — Validation failure (email taken, missing required fields)
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SignupSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate JWT pair with custom claims
        refresh = CustomTokenObtainPairSerializer.get_token(user)
        access = refresh.access_token

        response = Response(
            {
                'access': str(access),
                'user': {
                    'id': str(user.id),
                    'email': user.email,
                    'role': user.role,
                },
            },
            status=status.HTTP_201_CREATED,
        )
        _set_refresh_cookie(response, str(refresh))
        return response


@extend_schema(
    request=LoginSerializer,
    responses={200: AuthResponseSerializer},
    tags=['Auth']
)
class LoginView(APIView):
    """
    POST /api/v1/auth/login/

    Unified login endpoint. Validates credentials and role match.

    Request body:
        { "email", "password", "role": "business"|"customer" }

    Response:
        200 OK
        {
            "access": "<access_token>",
            "user": { "id", "email", "role" }
        }
        + HttpOnly cookie: refresh_token

    Errors:
        400 — Invalid credentials, inactive account, or role mismatch
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        refresh = CustomTokenObtainPairSerializer.get_token(user)
        access = refresh.access_token

        response = Response({
            'access': str(access),
            'user': {
                'id': str(user.id),
                'email': user.email,
                'role': user.role,
            },
        })
        _set_refresh_cookie(response, str(refresh))
        return response


@extend_schema(
    request=None,
    responses={200: TokenRefreshResponseSerializer},
    tags=['Auth']
)
class TokenRefreshCookieView(APIView):
    """
    POST /api/v1/auth/token/refresh/

    Reads the refresh token from the HttpOnly cookie and issues a new access token.
    If ROTATE_REFRESH_TOKENS is True (it is), a new refresh token is also issued
    and the old one is blacklisted by simplejwt internally.

    Request body: empty  (token comes from cookie, not body)

    Response:
        200 OK  { "access": "<new_access_token>" }
        + HttpOnly cookie: new refresh_token (if rotation is enabled)

    Errors:
        400 — No cookie found
        401 — Invalid, expired, or blacklisted refresh token
    """

    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)

        if not refresh_token:
            return Response(
                {'detail': 'Refresh token not found. Please log in again.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Delegate to simplejwt's TokenRefreshSerializer — handles rotation + blacklisting
        serializer = TokenRefreshSerializer(
            data={'refresh': refresh_token},
            context={'request': request},
        )

        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0])

        validated = serializer.validated_data
        response = Response({'access': validated['access']})

        # Rotation: new refresh token returned in validated_data['refresh']
        if 'refresh' in validated:
            _set_refresh_cookie(response, validated['refresh'])

        return response


@extend_schema(
    request=None,
    responses={200: dict},
    tags=['Auth']
)
class LogoutView(APIView):
    """
    POST /api/v1/auth/logout/

    Blacklists the refresh token from the HttpOnly cookie and clears it.
    The access token will expire naturally (15 minutes). The frontend
    should discard it immediately upon logout.

    Request body: empty

    Response:
        200 OK  { "detail": "Successfully logged out." }

    Errors:
        401 — Not authenticated (access token missing/expired)

    Note: Token blacklisting failure is silently ignored — the cookie is
    always deleted regardless of token state, ensuring clean logout.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)

        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                # Already expired or blacklisted — proceed with cookie deletion
                pass

        response = Response({'detail': 'Successfully logged out.'})
        response.delete_cookie(settings.REFRESH_COOKIE_NAME, path='/')
        return response

