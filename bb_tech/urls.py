"""
URL configuration for bb_tech project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from biblioteka import views as biblioteka_views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Built-in auth (login / logout / password change / password reset)
    path('accounts/', include('django.contrib.auth.urls')),

    # Local registration view
    path('accounts/register/', biblioteka_views.RegisterView.as_view(), name='register'),

    # Library application
    path('', include(('biblioteka.urls', 'biblioteka'), namespace='biblioteka')),

    # Convenience redirect
    path('home/', RedirectView.as_view(pattern_name='biblioteka:catalog', permanent=False)),
]

# Serve user-uploaded media (covers etc.) during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
