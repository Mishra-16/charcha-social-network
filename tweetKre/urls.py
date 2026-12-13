from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from tweet import views

urlpatterns = [

    # Landing page
    path(
        '',
        TemplateView.as_view(template_name='index.html'),
        name='landing'
    ),

    # Main tweet feed
    path('home/', views.tweet_list, name='tweet_list'),

    # Existing functionality
    path('admin/', admin.site.urls),
    path('tweet/', include('tweet.urls')),
    path('accounts/', include('django.contrib.auth.urls')),

] + static(
    settings.MEDIA_URL,
    document_root=settings.MEDIA_ROOT
)