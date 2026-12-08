from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

# KaziFlex backend = a JSON API. The React app (a separate project) is the website people use.
urlpatterns = [
    path("api/", include("api.urls")),         # everything React talks to
    path("django-admin/", admin.site.urls),    # the site owner's admin: verify users, moderate jobs, plans, complaints...
]

# Uploaded photos (job images, profile photos) are served by Django while developing.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
