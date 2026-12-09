from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from projects import views as project_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", RedirectView.as_view(url="/project/list/", permanent=False)),
    path("project/list/", project_views.project_list, name="project_list_alias"),
    path("projects/", include("projects.urls")),
    path("users/", include("users.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
