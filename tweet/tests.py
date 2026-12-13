from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Tweet, Comment, Profile, Follow
from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.utils import timezone

class BasicTweetTests(TestCase):


    def test_homepage_landing(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'index.html')
        self.assertContains(response, 'Explore Tweets')
        self.assertContains(
            response,
            f'href="{reverse("tweet_list")}"'
        )

    def test_tweet_list_page(self):
        response = self.client.get(reverse('tweet_list'))
        self.assertEqual(response.status_code, 200)

    def test_tweet_display(self):
        user = get_user_model().objects.create_user(
            username='automated_user',
            password='AutoTest@98765'
        )

        Tweet.objects.create(
            user=user,
            text='Automated test tweet'
        )

        response = self.client.get(reverse('tweet_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Automated test tweet')



# Automated Authentication Tests

class AuthenticationTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='auth_test_user',
            email='auth@example.com',
            password='SecureTest@98765'
        )

    def test_user_registration(self):
        response = self.client.post(reverse('register'), {
            'username': 'new_test_user',
            'email': 'new@example.com',
            'password1': 'BlueCloud@98765',
            'password2': 'BlueCloud@98765'
        })

        self.assertRedirects(response, reverse('tweet_list'))

        self.assertTrue(
            get_user_model().objects.filter(
                username='new_test_user'
            ).exists()
        )

    def test_valid_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'auth_test_user',
            'password': 'SecureTest@98765'
        })

        self.assertEqual(response.status_code, 302)
        self.assertIn('_auth_user_id', self.client.session)

    def test_invalid_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'auth_test_user',
            'password': 'IncorrectPassword'
        })

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_duplicate_registration(self):
        response = self.client.post(reverse('register'), {
            'username': 'auth_test_user',
            'email': 'duplicate@example.com',
            'password1': 'GreenCloud@98765',
            'password2': 'GreenCloud@98765'
        })

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            get_user_model().objects.filter(
                username='auth_test_user'
            ).count(), 1
        )

    def test_user_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('logout'))

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)




# Automated CRUD Tests

class TweetCRUDTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='crud_test_user',
            password='CrudTest@98765'
        )

        self.client.force_login(self.user)

        self.tweet = Tweet.objects.create(
            user=self.user,
            text='Original test tweet'
        )

    def test_create_tweet(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': 'New automated tweet'}
        )

        self.assertRedirects(response, reverse('tweet_list'))

        self.assertTrue(
            Tweet.objects.filter(
                text='New automated tweet',
                user=self.user
            ).exists()
        )

    def test_read_tweet(self):
        response = self.client.get(reverse('tweet_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Original test tweet')

    def test_update_tweet(self):
        response = self.client.post(
            reverse('tweet_edit', args=[self.tweet.id]),
            {'text': 'Updated automated tweet'}
        )

        self.assertRedirects(response, reverse('tweet_list'))

        self.tweet.refresh_from_db()

        self.assertEqual(
            self.tweet.text,
            'Updated automated tweet'
        )

    def test_delete_tweet(self):
        response = self.client.post(
            reverse('tweet_delete', args=[self.tweet.id])
        )

        self.assertRedirects(response, reverse('tweet_list'))

        self.assertFalse(
            Tweet.objects.filter(id=self.tweet.id).exists()
        )





# Automated Backend Security Tests

class TweetSecurityTests(TestCase):

    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            username='tweet_owner',
            password='OwnerTest@98765'
        )

        self.other_user = get_user_model().objects.create_user(
            username='other_user',
            password='OtherTest@98765'
        )

        self.tweet = Tweet.objects.create(
            user=self.owner,
            text='Protected test tweet'
        )

    def test_unauthorized_edit_get(self):
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse('tweet_edit', args=[self.tweet.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_unauthorized_edit_post(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse('tweet_edit', args=[self.tweet.id]),
            {'text': 'Unauthorized modification'}
        )

        self.assertEqual(response.status_code, 404)

        self.tweet.refresh_from_db()

        self.assertEqual(
            self.tweet.text,
            'Protected test tweet'
        )

    def test_unauthorized_delete_get(self):
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse('tweet_delete', args=[self.tweet.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_unauthorized_delete_post(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse('tweet_delete', args=[self.tweet.id])
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Tweet.objects.filter(id=self.tweet.id).exists()
        )

    def test_guest_cannot_create_tweet(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': 'Guest tweet'}
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Tweet.objects.filter(text='Guest tweet').exists()
        )

    def test_guest_cannot_edit_tweet(self):
        response = self.client.post(
            reverse('tweet_edit', args=[self.tweet.id]),
            {'text': 'Guest modification'}
        )

        self.assertEqual(response.status_code, 302)

        self.tweet.refresh_from_db()

        self.assertEqual(
            self.tweet.text,
            'Protected test tweet'
        )

    def test_guest_cannot_delete_tweet(self):
        response = self.client.post(
            reverse('tweet_delete', args=[self.tweet.id])
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Tweet.objects.filter(id=self.tweet.id).exists()
        )



# Automated Search Tests

class TweetSearchTests(TestCase):

    def setUp(self):
        self.user1 = get_user_model().objects.create_user(
            username='Sunny'
        )

        self.user2 = get_user_model().objects.create_user(
            username='Alex'
        )

        Tweet.objects.create(
            user=self.user1,
            text='Learning Django development'
        )

        Tweet.objects.create(
            user=self.user1,
            text='Python programming'
        )

        Tweet.objects.create(
            user=self.user2,
            text='Learning React development'
        )

    def test_search_by_username(self):
        response = self.client.get(
            reverse('tweet_list'), {'q': 'Sunny'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tweets']), 2)

        self.assertContains(response, 'Python programming')
        html = response.content.decode(response.charset)

        self.assertIn('<main class="ocean-content">', html)

        main_content = html.split(
            '<main class="ocean-content">', 1
        )[1].split('</main>', 1)[0]

        self.assertNotIn(
            'Learning React development',
            main_content
        )

    def test_search_by_content(self):
        response = self.client.get(
            reverse('tweet_list'), {'q': 'React'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tweets']), 1)
        self.assertContains(response, 'Learning React development')

    def test_case_insensitive_search(self):
        response = self.client.get(
            reverse('tweet_list'), {'q': 'SUNNY'}
        )

        self.assertEqual(len(response.context['tweets']), 2)

    def test_no_search_results(self):
        response = self.client.get(
            reverse('tweet_list'), {'q': 'xyz987654'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tweets']), 0)
        self.assertContains(response, 'No matching tweets found')

    def test_empty_search(self):
        response = self.client.get(
            reverse('tweet_list'), {'q': ''}
        )

        self.assertEqual(len(response.context['tweets']), 3)

    def test_whitespace_search(self):
        response = self.client.get(
            reverse('tweet_list'), {'q': '   '}
        )

        self.assertEqual(len(response.context['tweets']), 3)



# Automated Backend Form Validation Tests

from django.core.files.uploadedfile import SimpleUploadedFile


class TweetValidationTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='validation_user',
            password='Validation@98765'
        )

        self.client.force_login(self.user)

    def test_empty_tweet(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': ''}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('text', response.context['form'].errors)
        self.assertEqual(Tweet.objects.count(), 0)

    def test_whitespace_only_tweet(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': '     '}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('text', response.context['form'].errors)
        self.assertEqual(Tweet.objects.count(), 0)

    def test_exceed_character_limit(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': 'A' * 501}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('text', response.context['form'].errors)
        self.assertEqual(Tweet.objects.count(), 0)

    def test_valid_character_limit(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': 'A' * 500}
        )

        self.assertRedirects(response, reverse('tweet_list'))

        self.assertTrue(
            Tweet.objects.filter(
                user=self.user,
                text='A' * 500
            ).exists()
        )

    def test_invalid_image_upload(self):
        invalid_file = SimpleUploadedFile(
            'fake_image.jpg',
            b'This is not a valid image.',
            content_type='image/jpeg'
        )

        response = self.client.post(
            reverse('tweet_create'),
            {
                'text': 'Invalid image testing',
                'photo': invalid_file
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('photo', response.context['form'].errors)
        self.assertEqual(Tweet.objects.count(), 0)



# Automated CSRF Protection Tests

from django.test import Client


class CSRFProtectionTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='csrf_test_user',
            password='Security@98765'
        )

        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)

        self.tweet = Tweet.objects.create(
            user=self.user,
            text='CSRF protected tweet'
        )

    def test_create_without_csrf_token(self):
        response = self.client.post(
            reverse('tweet_create'),
            {'text': 'Unauthorized request'}
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Tweet.objects.count(), 1)

    def test_edit_without_csrf_token(self):
        response = self.client.post(
            reverse('tweet_edit', args=[self.tweet.id]),
            {'text': 'Unauthorized update'}
        )

        self.assertEqual(response.status_code, 403)

        self.tweet.refresh_from_db()
        self.assertEqual(self.tweet.text, 'CSRF protected tweet')

    def test_delete_without_csrf_token(self):
        response = self.client.post(
            reverse('tweet_delete', args=[self.tweet.id])
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            Tweet.objects.filter(id=self.tweet.id).exists()
        )

    def test_logout_without_csrf_token(self):
        response = self.client.post(reverse('logout'))

        self.assertEqual(response.status_code, 403)
        self.assertIn('_auth_user_id', self.client.session)



# Automated Like and Unlike Tests

class TweetLikeTests(TestCase):

    def setUp(self):
        self.user1 = get_user_model().objects.create_user(
            username='like_user1',
            password='LikeTest@12345'
        )

        self.user2 = get_user_model().objects.create_user(
            username='like_user2',
            password='LikeTest@67890'
        )

        self.tweet = Tweet.objects.create(
            user=self.user1,
            text='Testing Like and Unlike functionality'
        )

        self.like_url = reverse(
            'tweet_like', args=[self.tweet.id]
        )

    def test_like_tweet(self):
        self.client.force_login(self.user2)

        response = self.client.post(self.like_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['liked'], True)
        self.assertEqual(response.json()['likes_count'], 1)
        self.assertTrue(
            self.tweet.likes.filter(pk=self.user2.pk).exists()
        )

    def test_unlike_tweet(self):
        self.tweet.likes.add(self.user2)
        self.client.force_login(self.user2)

        response = self.client.post(self.like_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['liked'], False)
        self.assertEqual(response.json()['likes_count'], 0)
        self.assertFalse(
            self.tweet.likes.filter(pk=self.user2.pk).exists()
        )

    def test_multiple_users_like_same_tweet(self):
        self.client.force_login(self.user1)
        self.client.post(self.like_url)

        self.client.force_login(self.user2)
        response = self.client.post(self.like_url)

        self.assertEqual(response.json()['likes_count'], 2)
        self.assertEqual(self.tweet.likes.count(), 2)

    def test_duplicate_likes(self):
        self.tweet.likes.add(self.user2)
        self.tweet.likes.add(self.user2)

        self.assertEqual(self.tweet.likes.count(), 1)

    def test_guest_cannot_like(self):
        response = self.client.post(self.like_url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.tweet.likes.count(), 0)

    def test_get_request_not_allowed(self):
        self.client.force_login(self.user2)

        response = self.client.get(self.like_url)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.tweet.likes.count(), 0)

    def test_invalid_tweet_like(self):
        self.client.force_login(self.user2)

        response = self.client.post(
            reverse('tweet_like', args=[999999])
        )

        self.assertEqual(response.status_code, 404)

    def test_like_without_csrf_token(self):
        secure_client = Client(enforce_csrf_checks=True)
        secure_client.force_login(self.user2)

        response = secure_client.post(self.like_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.tweet.likes.count(), 0)



# Automated Comment and Reply Tests

class CommentTests(TestCase):

    def setUp(self):
        self.user1 = get_user_model().objects.create_user(
            username='comment_user1',
            password='CommentTest@12345'
        )

        self.user2 = get_user_model().objects.create_user(
            username='comment_user2',
            password='CommentTest@67890'
        )

        self.tweet = Tweet.objects.create(
            user=self.user1,
            text='Testing comment functionality'
        )

        self.comment = Comment.objects.create(
            tweet=self.tweet,
            user=self.user1,
            text='Original test comment'
        )

        self.create_url = reverse(
            'comment_create', args=[self.tweet.id]
        )

        self.reply_url = reverse(
            'comment_reply',
            args=[self.tweet.id, self.comment.id]
        )

        self.edit_url = reverse(
            'comment_edit', args=[self.comment.id]
        )

        self.delete_url = reverse(
            'comment_delete', args=[self.comment.id]
        )

    def test_create_comment(self):
        self.client.force_login(self.user2)

        response = self.client.post(
            self.create_url,
            {'text': 'New comment'}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['comments_count'], 2)

        self.assertTrue(Comment.objects.filter(
            tweet=self.tweet,
            user=self.user2,
            text='New comment',
            parent__isnull=True
        ).exists())

    def test_create_reply(self):
        self.client.force_login(self.user2)

        response = self.client.post(
            self.reply_url,
            {'text': 'New reply'}
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(Comment.objects.filter(
            tweet=self.tweet,
            user=self.user2,
            parent=self.comment,
            text='New reply'
        ).exists())

    def test_nested_reply(self):
        reply = Comment.objects.create(
            tweet=self.tweet,
            user=self.user2,
            parent=self.comment,
            text='First reply'
        )

        self.client.force_login(self.user1)

        response = self.client.post(
            reverse('comment_reply',
                    args=[self.tweet.id, reply.id]),
            {'text': 'Nested reply'}
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(Comment.objects.filter(
            parent=reply,
            text='Nested reply'
        ).exists())

    def test_edit_own_comment(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            self.edit_url,
            {'text': 'Updated comment'}
        )

        self.assertEqual(response.status_code, 200)

        self.comment.refresh_from_db()
        self.assertEqual(self.comment.text, 'Updated comment')

    def test_delete_own_comment(self):
        reply = Comment.objects.create(
            tweet=self.tweet,
            user=self.user2,
            parent=self.comment,
            text='Test reply'
        )

        self.client.force_login(self.user1)

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['comments_count'], 0)

        self.assertFalse(
            Comment.objects.filter(pk=self.comment.pk).exists()
        )

        self.assertFalse(
            Comment.objects.filter(pk=reply.pk).exists()
        )

    def test_unauthorized_comment_edit(self):
        self.client.force_login(self.user2)

        response = self.client.post(
            self.edit_url,
            {'text': 'Unauthorized modification'}
        )

        self.assertEqual(response.status_code, 404)

        self.comment.refresh_from_db()
        self.assertEqual(
            self.comment.text, 'Original test comment'
        )

    def test_unauthorized_comment_delete(self):
        self.client.force_login(self.user2)

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Comment.objects.filter(pk=self.comment.pk).exists()
        )

    def test_reply_to_wrong_tweet(self):
        another_tweet = Tweet.objects.create(
            user=self.user2,
            text='Another tweet'
        )

        self.client.force_login(self.user2)

        response = self.client.post(
            reverse('comment_reply', args=[
                another_tweet.id, self.comment.id
            ]),
            {'text': 'Invalid reply'}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Comment.objects.count(), 1)

    def test_invalid_comment_content(self):
        self.client.force_login(self.user2)

        for text in ['', '    ', 'A' * 501]:
            with self.subTest(text=text):
                response = self.client.post(
                    self.create_url,
                    {'text': text}
                )

                self.assertEqual(response.status_code, 400)
                self.assertEqual(Comment.objects.count(), 1)

    def test_guest_cannot_modify_comments(self):
        for url in [
            self.create_url,
            self.reply_url,
            self.edit_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                response = self.client.post(
                    url, {'text': 'Guest comment'}
                )

                self.assertEqual(response.status_code, 302)

        self.assertEqual(Comment.objects.count(), 1)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.text, 'Original test comment')

    def test_get_request_not_allowed(self):
        self.client.force_login(self.user1)

        for url in [
            self.create_url,
            self.reply_url,
            self.edit_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 405)

    def test_comment_without_csrf_token(self):
        secure_client = Client(enforce_csrf_checks=True)
        secure_client.force_login(self.user1)

        for url in [
            self.create_url,
            self.reply_url,
            self.edit_url,
            self.delete_url
        ]:
            with self.subTest(url=url):
                response = secure_client.post(
                    url, {'text': 'Invalid request'}
                )

                self.assertEqual(response.status_code, 403)

        self.assertEqual(Comment.objects.count(), 1)

    def test_comment_display(self):
        response = self.client.get(reverse('tweet_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Original test comment')


# Automated User Profile Tests

class ProfileTests(TestCase):

    def setUp(self):

        self.user1 = get_user_model().objects.create_user(
            username='profile_user1',
            password='ProfileTest@12345'
        )

        self.user2 = get_user_model().objects.create_user(
            username='profile_user2',
            password='ProfileTest@67890'
        )

        self.profile = Profile.objects.get(user=self.user1)

        self.profile_url = reverse(
            'user_profile',
            args=[self.user1.username]
        )

        self.edit_url = reverse('edit_profile')


    # 1. Automatic Profile Creation

    def test_automatic_profile_creation(self):

        self.assertTrue(
            Profile.objects.filter(user=self.user1).exists()
        )

        self.assertTrue(
            Profile.objects.filter(user=self.user2).exists()
        )

        self.assertEqual(Profile.objects.count(), 2)


    # 2. Duplicate Profile Prevention

    def test_duplicate_profile_prevention(self):

        profile, created = Profile.objects.get_or_create(
            user=self.user1
        )

        self.assertFalse(created)
        self.assertEqual(profile.id, self.profile.id)


    # 3. Public Profile Access

    def test_public_profile_access(self):

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response, 'user_profile.html'
        )

        self.assertContains(response, self.user1.username)


    # 4. Invalid Username

    def test_invalid_profile_username(self):

        response = self.client.get(
            reverse('user_profile', args=['unknown_user'])
        )

        self.assertEqual(response.status_code, 404)


    # 5. Individual Tweet History

    def test_profile_tweet_history(self):

        Tweet.objects.create(
            user=self.user1,
            text='My personal profile tweet'
        )

        Tweet.objects.create(
            user=self.user2,
            text='Another user private test content'
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(response.context['tweet_count'], 1)

        self.assertContains(
            response, 'My personal profile tweet'
        )

        self.assertNotContains(
            response, 'Another user private test content'
        )


    # 6. Profile Owner Permissions

    def test_profile_owner_permissions(self):

        self.client.force_login(self.user1)

        response = self.client.get(self.profile_url)

        self.assertTrue(response.context['is_owner'])

        self.assertContains(response, 'Edit Profile')


    # 7. Other User Permissions

    def test_other_user_permissions(self):

        self.client.force_login(self.user2)

        response = self.client.get(self.profile_url)

        self.assertFalse(response.context['is_owner'])

        self.assertNotContains(response, 'Edit Profile')


    # 8. Profile Editing

    def test_edit_own_profile(self):

        self.client.force_login(self.user1)

        response = self.client.post(
            self.edit_url,
            {
                'display_name': 'Updated Name',
                'bio': 'Python and Django Developer'
            }
        )

        self.assertRedirects(response, self.profile_url)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.display_name, 'Updated Name'
        )

        self.assertEqual(
            self.profile.bio, 'Python and Django Developer'
        )


    # 9. Unauthorized Profile Modification

    def test_cannot_modify_another_profile(self):

        self.client.force_login(self.user2)

        self.client.post(
            self.edit_url,
            {
                'user': self.user1.id,
                'display_name': 'Unauthorized Change',
                'bio': 'Test modification'
            }
        )

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.display_name, '')
        self.assertEqual(self.profile.bio, '')

        self.user2.profile.refresh_from_db()

        self.assertEqual(
            self.user2.profile.display_name,
            'Unauthorized Change'
        )


    # 10. Profile Input Validation

    def test_profile_input_validation(self):

        self.client.force_login(self.user1)

        response = self.client.post(
            self.edit_url,
            {
                'display_name': 'A' * 51,
                'bio': 'B' * 251
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'display_name',
            response.context['form'].errors
        )

        self.assertIn(
            'bio',
            response.context['form'].errors
        )

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.display_name, '')
        self.assertEqual(self.profile.bio, '')


    # 11. Profile Picture Upload and Removal

    def test_profile_picture_upload_and_removal(self):

        self.client.force_login(self.user1)

        image = BytesIO()

        Image.new(
            'RGB', (100, 100), color='blue'
        ).save(image, format='PNG')

        uploaded_image = SimpleUploadedFile(
            'test_profile.png',
            image.getvalue(),
            content_type='image/png'
        )

        with TemporaryDirectory() as media_root:

            with self.settings(MEDIA_ROOT=media_root):

                response = self.client.post(
                    self.edit_url,
                    {
                        'display_name': 'Test User',
                        'bio': 'Test Bio',
                        'profile_picture': uploaded_image
                    }
                )

                self.assertEqual(response.status_code, 302)

                self.profile.refresh_from_db()

                self.assertTrue(self.profile.profile_picture)

                self.assertTrue(
                    self.profile.profile_picture.storage.exists(
                        self.profile.profile_picture.name
                    )
                )

                response = self.client.post(
                    self.edit_url,
                    {
                        'display_name': 'Test User',
                        'bio': 'Test Bio',
                        'profile_picture-clear': 'on'
                    }
                )

                self.assertEqual(response.status_code, 302)

                self.profile.refresh_from_db()

                self.assertFalse(self.profile.profile_picture)


    # 12. Guest Access and CSRF Protection

    def test_profile_security(self):

        response = self.client.get(self.edit_url)

        self.assertEqual(response.status_code, 302)

        response = self.client.post(
            self.edit_url,
            {'display_name': 'Guest Update'}
        )

        self.assertEqual(response.status_code, 302)

        secure_client = Client(enforce_csrf_checks=True)

        secure_client.force_login(self.user1)

        response = secure_client.post(
            self.edit_url,
            {'display_name': 'Invalid Update'}
        )

        self.assertEqual(response.status_code, 403)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.display_name, '')


# Automated Follow and Unfollow Tests

class FollowTests(TestCase):

    def setUp(self):

        self.user1 = get_user_model().objects.create_user(
            username='follow_user1',
            password='FollowTest@12345'
        )

        self.user2 = get_user_model().objects.create_user(
            username='follow_user2',
            password='FollowTest@67890'
        )

        self.follow_url = reverse(
            'toggle_follow',
            args=[self.user2.id]
        )

        self.client.force_login(self.user1)


    # 1. Follow User

    def test_follow_user(self):

        response = self.client.post(
            self.follow_url,
            {'action': 'follow'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertTrue(response.json()['is_following'])
        self.assertEqual(response.json()['followers_count'], 1)

        self.assertTrue(
            Follow.objects.filter(
                follower=self.user1,
                following=self.user2
            ).exists()
        )


    # 2. Prevent Duplicate Following

    def test_duplicate_follow(self):

        for _ in range(3):

            response = self.client.post(
                self.follow_url,
                {'action': 'follow'}
            )

            self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Follow.objects.filter(
                follower=self.user1,
                following=self.user2
            ).count(), 1
        )


    # 3. Unfollow User

    def test_unfollow_user(self):

        Follow.objects.create(
            follower=self.user1,
            following=self.user2
        )

        response = self.client.post(
            self.follow_url,
            {'action': 'unfollow'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['is_following'])
        self.assertEqual(response.json()['followers_count'], 0)

        self.assertFalse(
            Follow.objects.filter(
                follower=self.user1,
                following=self.user2
            ).exists()
        )


    # 4. Repeated Unfollow Requests

    def test_repeated_unfollow(self):

        for _ in range(3):

            response = self.client.post(
                self.follow_url,
                {'action': 'unfollow'}
            )

            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.json()['is_following'])

        self.assertEqual(Follow.objects.count(), 0)


    # 5. Mutual Following

    def test_mutual_following(self):

        Follow.objects.create(
            follower=self.user2,
            following=self.user1
        )

        self.client.post(
            self.follow_url,
            {'action': 'follow'}
        )

        self.assertEqual(Follow.objects.count(), 2)

        self.client.post(
            self.follow_url,
            {'action': 'unfollow'}
        )

        self.assertEqual(Follow.objects.count(), 1)

        self.assertTrue(
            Follow.objects.filter(
                follower=self.user2,
                following=self.user1
            ).exists()
        )


    # 6. Prevent Self-Following

    def test_self_follow(self):

        response = self.client.post(
            reverse('toggle_follow', args=[self.user1.id]),
            {'action': 'follow'}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Follow.objects.count(), 0)


    # 7. Invalid Follow Action

    def test_invalid_follow_action(self):

        response = self.client.post(
            self.follow_url,
            {'action': 'invalid_action'}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Follow.objects.count(), 0)


    # 8. Guest Access Protection

    def test_guest_cannot_follow(self):

        self.client.logout()

        response = self.client.post(
            self.follow_url,
            {'action': 'follow'}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Follow.objects.count(), 0)


    # 9. HTTP Method Protection

    def test_get_request_not_allowed(self):

        response = self.client.get(self.follow_url)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(Follow.objects.count(), 0)


    # 10. CSRF Protection

    def test_follow_without_csrf(self):

        secure_client = Client(enforce_csrf_checks=True)

        secure_client.force_login(self.user1)

        response = secure_client.post(
            self.follow_url,
            {'action': 'follow'}
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Follow.objects.count(), 0)


    # 11. Nonexistent User

    def test_follow_nonexistent_user(self):

        response = self.client.post(
            reverse('toggle_follow', args=[999999]),
            {'action': 'follow'}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Follow.objects.count(), 0)


    # 12. Profile Followers and Following Counts

    def test_profile_follow_counts(self):

        Follow.objects.create(
            follower=self.user1,
            following=self.user2
        )

        Follow.objects.create(
            follower=self.user2,
            following=self.user1
        )

        response = self.client.get(
            reverse(
                'user_profile',
                args=[self.user2.username]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['followers_count'], 1
        )

        self.assertEqual(
            response.context['following_count'], 1
        )

        self.assertTrue(response.context['is_following'])


    # 13. Followers and Following Lists

    def test_followers_and_following_lists(self):

        Follow.objects.create(
            follower=self.user1,
            following=self.user2
        )

        followers_response = self.client.get(
            reverse(
                'followers_list',
                args=[self.user2.username]
            )
        )

        self.assertEqual(
            followers_response.status_code, 200
        )

        self.assertEqual(
            list(followers_response.context['users']),
            [self.user1]
        )

        following_response = self.client.get(
            reverse(
                'following_list',
                args=[self.user1.username]
            )
        )

        self.assertEqual(
            following_response.status_code, 200
        )

        self.assertEqual(
            list(following_response.context['users']),
            [self.user2]
        )


    # 14. Database-Level Security Constraints

    def test_database_constraints(self):

        Follow.objects.create(
            follower=self.user1,
            following=self.user2
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Follow.objects.create(
                    follower=self.user1,
                    following=self.user2
                )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Follow.objects.create(
                    follower=self.user1,
                    following=self.user1
                )

        self.assertEqual(Follow.objects.count(), 1)


# Automated Timestamp and Edited Indicator Tests

class TimestampTests(TestCase):

    def setUp(self):

        self.user = get_user_model().objects.create_user(
            username='timestamp_user',
            password='Timestamp@12345'
        )

        self.client.force_login(self.user)

        self.tweet = Tweet.objects.create(
            user=self.user,
            text='Original tweet'
        )

        self.comment = Comment.objects.create(
            tweet=self.tweet,
            user=self.user,
            text='Original comment'
        )


    # 1. Tweet Creation Timestamp

    def test_tweet_creation_timestamp(self):

        self.assertIsNotNone(self.tweet.created_at)
        self.assertIsNotNone(self.tweet.updated_at)
        self.assertIsNone(self.tweet.edited_at)

        self.assertLessEqual(
            self.tweet.created_at,
            timezone.now()
        )


    # 2. Comment Creation Timestamp

    def test_comment_creation_timestamp(self):

        self.assertIsNotNone(self.comment.created_at)
        self.assertIsNotNone(self.comment.updated_at)
        self.assertIsNone(self.comment.edited_at)


    # 3. Tweet Edit Timestamp

    def test_tweet_edit_timestamp(self):

        original_time = self.tweet.created_at

        response = self.client.post(
            reverse('tweet_edit', args=[self.tweet.id]),
            {'text': 'Updated tweet'}
        )

        self.assertEqual(response.status_code, 302)

        self.tweet.refresh_from_db()

        self.assertIsNotNone(self.tweet.edited_at)

        self.assertEqual(
            self.tweet.created_at,
            original_time
        )

        self.assertGreaterEqual(
            self.tweet.edited_at,
            original_time
        )


    # 4. Comment Edit Timestamp

    def test_comment_edit_timestamp(self):

        original_time = self.comment.created_at

        response = self.client.post(
            reverse('comment_edit', args=[self.comment.id]),
            {'text': 'Updated comment'}
        )

        self.assertEqual(response.status_code, 200)

        self.comment.refresh_from_db()

        self.assertIsNotNone(self.comment.edited_at)

        self.assertEqual(
            self.comment.created_at,
            original_time
        )


    # 5. Reply Edit Timestamp

    def test_reply_edit_timestamp(self):

        reply = Comment.objects.create(
            tweet=self.tweet,
            user=self.user,
            parent=self.comment,
            text='Original reply'
        )

        response = self.client.post(
            reverse('comment_edit', args=[reply.id]),
            {'text': 'Updated reply'}
        )

        self.assertEqual(response.status_code, 200)

        reply.refresh_from_db()

        self.assertIsNotNone(reply.edited_at)


    # 6. Saving Unchanged Tweet

    def test_unchanged_tweet_not_marked_edited(self):

        response = self.client.post(
            reverse('tweet_edit', args=[self.tweet.id]),
            {'text': self.tweet.text}
        )

        self.assertEqual(response.status_code, 302)

        self.tweet.refresh_from_db()

        self.assertIsNone(self.tweet.edited_at)


    # 7. Saving Unchanged Comment

    def test_unchanged_comment_not_marked_edited(self):

        response = self.client.post(
            reverse('comment_edit', args=[self.comment.id]),
            {'text': self.comment.text}
        )

        self.assertEqual(response.status_code, 200)

        self.comment.refresh_from_db()

        self.assertIsNone(self.comment.edited_at)


    # 8. Like and Unlike Do Not Trigger Editing

    def test_like_unlike_not_marked_edited(self):

        like_url = reverse(
            'tweet_like', args=[self.tweet.id]
        )

        for _ in range(2):

            response = self.client.post(like_url)

            self.assertEqual(response.status_code, 200)

            self.tweet.refresh_from_db()

            self.assertIsNone(self.tweet.edited_at)


    # 9. Dashboard Timestamp and Edited Indicator

    def test_dashboard_timestamp_display(self):

        response = self.client.get(
            reverse('tweet_list')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<time datetime=')
        self.assertNotContains(response, '· Edited')

        self.tweet.edited_at = timezone.now()
        self.tweet.save(update_fields=['edited_at'])

        response = self.client.get(
            reverse('tweet_list')
        )

        self.assertContains(response, '· Edited')


    # 10. Profile Timestamp and Edited Indicator

    def test_profile_timestamp_display(self):

        profile_url = reverse(
            'user_profile',
            args=[self.user.username]
        )

        response = self.client.get(profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertRegex(
            response.content.decode(response.charset),
            r'<time\s+datetime="[^"]+"'
        )
        self.assertNotContains(response, '· Edited')

        self.tweet.edited_at = timezone.now()
        self.tweet.save(update_fields=['edited_at'])

        response = self.client.get(profile_url)

        self.assertContains(response, '· Edited')


# Personalized Feed Tests

class PersonalizedFeedTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='feed_user',
            password='Feed@12345'
        )

        self.followed_user = get_user_model().objects.create_user(
            username='followed_user'
        )

        self.other_user = get_user_model().objects.create_user(
            username='other_user'
        )

        self.followed_tweet = Tweet.objects.create(
            user=self.followed_user,
            text='Python development'
        )

        self.other_tweet = Tweet.objects.create(
            user=self.other_user,
            text='Python programming'
        )

        self.own_tweet = Tweet.objects.create(
            user=self.user,
            text='My personal tweet'
        )

        Follow.objects.create(
            follower=self.user,
            following=self.followed_user
        )

        self.client.force_login(self.user)
        self.url = reverse('tweet_list')


    # 1. All Tweets Feed

    def test_all_tweets_feed(self):
        response = self.client.get(
            self.url, {'feed': 'all'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertCountEqual(
            response.context['tweets'],
            [self.followed_tweet,
             self.other_tweet,
             self.own_tweet]
        )


    # 2. Following Feed

    def test_following_feed(self):
        response = self.client.get(
            self.url, {'feed': 'following'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            list(response.context['tweets']),
            [self.followed_tweet]
        )


    # 3. Search Within Following Feed

    def test_following_feed_search(self):
        response = self.client.get(
            self.url,
            {'feed': 'following', 'q': 'Python'}
        )

        self.assertEqual(
            list(response.context['tweets']),
            [self.followed_tweet]
        )

        self.assertEqual(
            response.context['feed'], 'following'
        )


    # 4. Search Within All Tweets

    def test_all_feed_search(self):
        response = self.client.get(
            self.url,
            {'feed': 'all', 'q': 'Python'}
        )

        self.assertCountEqual(
            response.context['tweets'],
            [self.followed_tweet, self.other_tweet]
        )


    # 5. Empty Following Feed

    def test_empty_following_feed(self):
        Follow.objects.filter(
            follower=self.user
        ).delete()

        response = self.client.get(
            self.url, {'feed': 'following'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            list(response.context['tweets']), []
        )


    # 6. Guest User Following Feed

    def test_guest_following_feed(self):
        self.client.logout()

        response = self.client.get(
            self.url, {'feed': 'following'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['feed'], 'all'
        )

        self.assertCountEqual(
            response.context['tweets'],
            [self.followed_tweet,
             self.other_tweet,
             self.own_tweet]
        )


    # 7. Invalid Feed Parameter

    def test_invalid_feed_parameter(self):
        response = self.client.get(
            self.url, {'feed': 'invalid'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['feed'], 'all'
        )


    # 8. Unfollow Updates Personalized Feed

    def test_unfollow_updates_feed(self):
        response = self.client.post(
            reverse(
                'toggle_follow',
                args=[self.followed_user.id]
            ),
            {'action': 'unfollow'}
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            self.url, {'feed': 'following'}
        )

        self.assertEqual(
            list(response.context['tweets']), []
        )


# Pagination Tests

class PaginationTests(TestCase):

    def setUp(self):

        self.user = get_user_model().objects.create_user(
            username='pagination_user'
        )

        self.followed_user = get_user_model().objects.create_user(
            username='pagination_followed'
        )

        self.other_user = get_user_model().objects.create_user(
            username='pagination_other'
        )

        Follow.objects.create(
            follower=self.user,
            following=self.followed_user
        )

        for i in range(13):
            Tweet.objects.create(
                user=self.followed_user,
                text=f'Python tweet {i}'
            )

        for i in range(12):
            Tweet.objects.create(
                user=self.other_user,
                text=f'Other tweet {i}'
            )

        self.client.force_login(self.user)
        self.url = reverse('tweet_list')


    # 1. Maximum 12 Tweets Per Page

    def test_first_page_limit(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tweets']), 12)
        self.assertEqual(response.context['total_tweets'], 25)


    # 2. Second Page

    def test_second_page(self):

        response = self.client.get(
            self.url, {'page': 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tweets']), 12)
        self.assertEqual(response.context['page_obj'].number, 2)


    # 3. Last Page

    def test_last_page(self):

        response = self.client.get(
            self.url, {'page': 3}
        )

        self.assertEqual(len(response.context['tweets']), 1)
        self.assertFalse(
            response.context['page_obj'].has_next()
        )


    # 4. Invalid Page Number

    def test_invalid_page(self):

        response = self.client.get(
            self.url, {'page': 'invalid'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 1)


    # 5. Out-of-range Page Number

    def test_out_of_range_page(self):

        response = self.client.get(
            self.url, {'page': 999}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 3)


    # 6. Following Feed Pagination

    def test_following_feed_pagination(self):

        response = self.client.get(
            self.url,
            {'feed': 'following', 'page': 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_tweets'], 13)
        self.assertEqual(len(response.context['tweets']), 1)

        for tweet in response.context['tweets']:
            self.assertEqual(tweet.user, self.followed_user)


    # 7. Search Pagination

    def test_search_pagination(self):

        response = self.client.get(
            self.url,
            {'q': 'Python', 'page': 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_tweets'], 13)
        self.assertEqual(len(response.context['tweets']), 1)
        self.assertEqual(response.context['query'], 'Python')


    # 8. No Duplicate Tweets Across Pages

    def test_no_duplicate_tweets(self):

        first = self.client.get(
            self.url, {'page': 1}
        )

        second = self.client.get(
            self.url, {'page': 2}
        )

        first_ids = {
            tweet.id for tweet in first.context['tweets']
        }

        second_ids = {
            tweet.id for tweet in second.context['tweets']
        }

        self.assertTrue(
            first_ids.isdisjoint(second_ids)
        )
