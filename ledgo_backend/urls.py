"""
URL configuration for ledgo_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import views
from rest_framework.authentication import BasicAuthentication

from apps.common.utils import IsSuperUser


class HomeAPI(views.APIView):
    def get(self, request):
        return JsonResponse({"message": "Welcome to the Ledgo API!"})


SchemaView = get_schema_view(
    openapi.Info(
        title="Ledgo API",
        default_version="v1",
        description="API documentation for Ledgo project",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="contact@snippets.local"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(IsSuperUser,),
    authentication_classes=(BasicAuthentication,),
)


urlpatterns = [
    path("", HomeAPI.as_view(), name="home"),
    path("admin/", admin.site.urls),
    path("", include("apps.users.urls")),
    path("", include("apps.clients.urls")),
    path("redoc/", SchemaView.with_ui("redoc", cache_timeout=0), name="schema-redoc"),
    path(
        "swagger/",
        SchemaView.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    path(
        "swagger.json/",
        SchemaView.without_ui(cache_timeout=0),
        name="schema-json",
    ),
]
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
