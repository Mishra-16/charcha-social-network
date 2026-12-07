from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Tweet(models.Model):

    user = models.ForeignKey(
        User, on_delete=models.CASCADE
    )

    text = models.TextField(max_length=500)

    photo = models.ImageField(
        upload_to='photos/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    edited_at = models.DateTimeField(null=True, blank=True)

    # NEW: Like and Unlike relationship
    likes = models.ManyToManyField(
        User,
        related_name='liked_tweets',
        blank=True
    )

    def __str__(self):
        return f'{self.user.username} - {self.text[:10]}'



# Comment and Reply Model

class Comment(models.Model):

    tweet = models.ForeignKey(
        Tweet,
        on_delete=models.CASCADE,
        related_name='comments'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='comments'
    )

    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        related_name='replies',
        null=True,
        blank=True
    )

    text = models.TextField(max_length=500)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    edited_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.user.username} - {self.text[:30]}'



# User Profile Model

class Profile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    display_name = models.CharField(
        max_length=50,
        blank=True
    )

    bio = models.TextField(
        max_length=250,
        blank=True
    )

    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.username


# Automatically create a profile for new users

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created and not kwargs.get('raw', False):
        Profile.objects.get_or_create(user=instance)


# Follow and Unfollow Model

class Follow(models.Model):

    follower = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='following_relationships'
    )

    following = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='follower_relationships'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['follower', 'following'],
                name='unique_follow_relationship'
            ),

            models.CheckConstraint(
                condition=~models.Q(
                    follower=models.F('following')
                ),
                name='prevent_self_follow'
            )
        ]

    def __str__(self):
        return f'{self.follower.username} follows {self.following.username}'
