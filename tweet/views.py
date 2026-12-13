from django.shortcuts import render
from .models import Tweet, Comment, Profile, Follow
from .forms import TweetForm, UserRegistrationForm, CommentForm, ProfileForm
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.paginator import Paginator

# NEW: Import Q for search filtering
from django.db.models import Q, Prefetch

from django.http import JsonResponse
from django.views.decorators.http import require_POST


def index(request):
    return render(request, 'index.html')


# UPDATED: Tweet list with search functionality


def tweet_list(request):

    query = request.GET.get('q', '').strip()
    feed = request.GET.get('feed', 'all')

    
    tweets = Tweet.objects.select_related(
        'user',
        'user__profile'
    ).prefetch_related(
        'likes',
        Prefetch(
            'comments',
            queryset=Comment.objects.select_related(
                'user',
                'user__profile'
            ).order_by('created_at')
        )
    ).order_by(
        '-created_at', '-id'
    )

    # Personalized Following Feed

    if feed == 'following' and request.user.is_authenticated:

        following_users = Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)

        tweets = tweets.filter(
            user_id__in=following_users
        )

    else:
        feed = 'all'

    # Existing Search Functionality

    if query:

        tweets = tweets.filter(
            Q(user__username__icontains=query) |
            Q(text__icontains=query)
        )

    # Pagination

    paginator = Paginator(tweets, 12)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # Build comment reply hierarchy in memory

    for tweet in page_obj:

        comments = list(tweet.comments.all())

        comment_map = {
            comment.id: comment
            for comment in comments
        }

        for comment in comments:
            comment.thread_replies = []

        for comment in comments:

            if comment.parent_id in comment_map:

                parent = comment_map[comment.parent_id]

                parent.thread_replies.append(comment)

    context = {
        'tweets': page_obj,
        'query': query,
        'feed': feed,
        'page_obj': page_obj,
        'total_tweets': paginator.count
    }

        # Recent community activity
    recent_posts = (
        Tweet.objects.select_related('user')
        .order_by('-created_at', '-id')[:3]
    )

    # Discover real Charcha users
    suggested_users = User.objects.filter(
        is_active=True,
        is_staff=False
    ).select_related('profile')

    if request.user.is_authenticated:
        followed_ids = Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)

        suggested_users = suggested_users.exclude(
            pk=request.user.pk
        ).exclude(
            pk__in=followed_ids
        )

    context['recent_posts'] = recent_posts
    context['suggested_users'] = (
        suggested_users.order_by('-date_joined', '-pk')[:3]
    )

    return render(request, 'tweet_list.html', context)


@login_required
def tweet_create(request):
    if request.method == 'POST':
        form = TweetForm(request.POST, request.FILES)

        if form.is_valid():
            tweet = form.save(commit=False)
            tweet.user = request.user
            tweet.save()

            return redirect('tweet_list')
    else:
        form = TweetForm()

    return render(request, 'tweet_form.html', {'form': form})


@login_required
def tweet_edit(request, tweet_id):
    tweet = get_object_or_404(
        Tweet, pk=tweet_id, user=request.user
    )

    if request.method == 'POST':
        form = TweetForm(
            request.POST, request.FILES, instance=tweet
        )

        if form.is_valid():
            if form.has_changed():
                form.instance.edited_at = timezone.now()
            tweet = form.save(commit=False)
            tweet.user = request.user
            tweet.save()

            return redirect('tweet_list')
    else:
        form = TweetForm(instance=tweet)

    return render(request, 'tweet_form.html', {'form': form})


@login_required
def tweet_delete(request, tweet_id):
    tweet = get_object_or_404(
        Tweet, pk=tweet_id, user=request.user
    )

    if request.method == 'POST':
        tweet.delete()
        return redirect('tweet_list')

    return render(request, 'tweet_confirm_delete.html', {
        'tweet': tweet
    })


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])
            user.save()

            login(request, user)

            return redirect('tweet_list')
    else:
        form = UserRegistrationForm()

    return render(request, 'registration/register.html', {
        'form': form
    })


# Like and Unlike Tweet Functionality

@login_required
@require_POST
def tweet_like(request, tweet_id):

    tweet = get_object_or_404(Tweet, pk=tweet_id)

    if tweet.likes.filter(pk=request.user.pk).exists():

        tweet.likes.remove(request.user)
        liked = False

    else:

        tweet.likes.add(request.user)
        liked = True

    return JsonResponse({
        'liked': liked,
        'likes_count': tweet.likes.count()
    })


# Comment and Reply Functionality

def save_comment(request, tweet, parent=None):

    form = CommentForm(request.POST)

    if form.is_valid():

        comment = form.save(commit=False)

        comment.user = request.user
        comment.tweet = tweet
        comment.parent = parent

        comment.save()

        return JsonResponse({
            'success': True,
            'comment_id': comment.id,
            'username': comment.user.username,
            'text': comment.text,
            'parent_id': comment.parent_id,
            'created_at': comment.created_at.isoformat(),
            'comments_count': tweet.comments.count()
        }, status=201)

    return JsonResponse({
        'success': False,
        'errors': form.errors.get_json_data()
    }, status=400)


# Create Comment

@login_required
@require_POST
def comment_create(request, tweet_id):

    tweet = get_object_or_404(Tweet, pk=tweet_id)

    return save_comment(request, tweet)


# Reply to Comment

@login_required
@require_POST
def comment_reply(request, tweet_id, comment_id):

    tweet = get_object_or_404(Tweet, pk=tweet_id)

    parent = get_object_or_404(
        Comment,
        pk=comment_id,
        tweet=tweet
    )

    return save_comment(request, tweet, parent)


# Edit Comment

@login_required
@require_POST
def comment_edit(request, comment_id):

    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        user=request.user
    )

    form = CommentForm(request.POST, instance=comment)

    if form.is_valid():
        if form.has_changed():
            form.instance.edited_at = timezone.now()

        comment = form.save()

        return JsonResponse({
            'success': True,
            'comment_id': comment.id,
            'text': comment.text
        })

    return JsonResponse({
        'success': False,
        'errors': form.errors.get_json_data()
    }, status=400)


# Delete Comment

@login_required
@require_POST
def comment_delete(request, comment_id):

    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        user=request.user
    )

    tweet = comment.tweet

    comment.delete()

    return JsonResponse({
        'success': True,
        'comments_count': tweet.comments.count()
    })


# User Profile View


def user_profile(request, username):

    profile_user = get_object_or_404(User, username=username)

    profile, _ = Profile.objects.get_or_create(
        user=profile_user
    )

    tweets = Tweet.objects.filter(
        user=profile_user
    ).prefetch_related(
        'likes',
        'comments'
    ).order_by('-created_at')

    followers_count = Follow.objects.filter(
        following=profile_user
    ).count()

    following_count = Follow.objects.filter(
        follower=profile_user
    ).count()

    is_following = False

    if request.user.is_authenticated:
        is_following = Follow.objects.filter(
            follower=request.user,
            following=profile_user
        ).exists()

    context = {
        'profile_user': profile_user,
        'profile': profile,
        'tweets': tweets,
        'tweet_count': tweets.count(),
        'is_owner': request.user == profile_user,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_following': is_following
    }

    return render(request, 'user_profile.html', context)



# Edit User Profile

@login_required
def edit_profile(request):

    profile, _ = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':

        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():

            form.save()

            return redirect(
                'user_profile',
                username=request.user.username
            )

    else:

        form = ProfileForm(instance=profile)

    return render(
        request,
        'edit_profile.html',
        {
            'form': form,
            'profile': profile
        }
    )


# Follow and Unfollow Backend Logic

@login_required
@require_POST
def toggle_follow(request, user_id):

    target_user = get_object_or_404(User, pk=user_id)

    if request.user == target_user:

        return JsonResponse({
            'success': False,
            'error': 'You cannot follow yourself.'
        }, status=400)

    action = request.POST.get('action')

    if action == 'follow':

        Follow.objects.get_or_create(
            follower=request.user,
            following=target_user
        )

    elif action == 'unfollow':

        Follow.objects.filter(
            follower=request.user,
            following=target_user
        ).delete()

    else:

        return JsonResponse({
            'success': False,
            'error': 'Invalid follow action.'
        }, status=400)

    is_following = Follow.objects.filter(
        follower=request.user,
        following=target_user
    ).exists()

    return JsonResponse({
        'success': True,
        'is_following': is_following,

        'followers_count': Follow.objects.filter(
            following=target_user
        ).count(),

        'following_count': Follow.objects.filter(
            follower=target_user
        ).count()
    })


# Followers List

def followers_list(request, username):

    profile_user = get_object_or_404(
    User.objects.select_related('profile'),
    username=username
    )

    users = User.objects.filter(
        following_relationships__following=profile_user
    ).select_related('profile').order_by('username')

    context = {
        'profile_user': profile_user,
        'users': users,
        'list_type': 'followers'
    }

    return render(request, 'follow_list.html', context)


# Following List

def following_list(request, username):

    profile_user = get_object_or_404(
        User, username=username
    )

    users = User.objects.filter(
        follower_relationships__follower=profile_user
    ).select_related('profile').order_by('username')

    context = {
        'profile_user': profile_user,
        'users': users,
        'list_type': 'following'
    }

    return render(request, 'follow_list.html', context)
