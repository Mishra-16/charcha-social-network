from django.views.generic import RedirectView
from django.urls import path
from .import views

urlpatterns = [
    path(
    '',
    RedirectView.as_view(
        pattern_name='tweet_list',
        permanent=False,
        query_string=True
    ),
    name='legacy_tweet_list'
),
    path('create/', views.tweet_create, name='tweet_create'),

    path('<int:tweet_id>/edit/', views.tweet_edit, name='tweet_edit'),

    path('<int:tweet_id>/delete/', views.tweet_delete, name='tweet_delete'),

    path('<int:tweet_id>/like/', views.tweet_like, name='tweet_like'),

    # Comment and Reply URLs

    path('<int:tweet_id>/comment/',
         views.comment_create, name='comment_create'),

    path('<int:tweet_id>/comment/<int:comment_id>/reply/',
         views.comment_reply, name='comment_reply'),

    path('comment/<int:comment_id>/edit/',
         views.comment_edit, name='comment_edit'),

    path('comment/<int:comment_id>/delete/',
         views.comment_delete, name='comment_delete'),


    path('register/', views.register, name='register'),

    # User Profile URLs

    path('profile/edit/',
         views.edit_profile, name='edit_profile'),

    path('profile/<str:username>/',
         views.user_profile, name='user_profile'),

    # Follow and Unfollow URL

path('follow/<int:user_id>/',
     views.toggle_follow, name='toggle_follow'),

    # Followers and Following List URLs

    path('profile/<str:username>/followers/',
         views.followers_list, name='followers_list'),

    path('profile/<str:username>/following/',
         views.following_list, name='following_list'),


]