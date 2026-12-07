from django import forms
from .models import Tweet, Comment, Profile
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class TweetForm(forms.ModelForm):

    class Meta:
        model = Tweet
        fields = ['text', 'photo']

        # Responsive form widgets
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': "What's on your mind?",
                'style': 'resize: vertical;'
            }),

            'photo': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }


class UserRegistrationForm(UserCreationForm):

    email = forms.EmailField()

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'password1',
            'password2'
        )


# Comment and Reply Form

class CommentForm(forms.ModelForm):

    class Meta:
        model = Comment
        fields = ['text']

        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Write a comment...',
                'style': 'resize: vertical;'
            })
        }

        labels = {
            'text': ''
        }

# User Profile Editing Form

class ProfileForm(forms.ModelForm):

    class Meta:
        model = Profile

        fields = [
            'display_name',
            'bio',
            'profile_picture'
        ]

        widgets = {
            'display_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your display name',
                'maxlength': 50
            }),

            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Tell us about yourself...',
                'rows': 4,
                'maxlength': 250,
                'style': 'resize: vertical;'
            }),

            'profile_picture': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }

    def clean_profile_picture(self):
        picture = self.cleaned_data.get('profile_picture')

        if picture and hasattr(picture, 'size'):
            if picture.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    'Profile picture must not exceed 5 MB.'
                )

        return picture
