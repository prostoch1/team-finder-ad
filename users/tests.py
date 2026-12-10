import shutil
import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import ProfileForm
from .models import User

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserModelTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_avatar_is_generated_on_create(self):
        user = User.objects.create_user(
            email="ivan@example.com",
            password="password123",
            name="Иван",
            surname="Петров",
        )
        self.assertTrue(user.avatar.name)
        self.assertTrue(user.avatar.storage.exists(user.avatar.name))

    def test_phone_is_normalized_on_save(self):
        user = User.objects.create_user(
            email="phone@example.com",
            password="password123",
            name="Пётр",
            surname="Сидоров",
            phone="89991234567",
        )
        user.refresh_from_db()
        self.assertEqual(user.phone, "+79991234567")

    def test_empty_phone_is_stored_as_null(self):
        user = User.objects.create_user(
            email="nophone@example.com",
            password="password123",
            name="Без",
            surname="Телефона",
        )
        user.refresh_from_db()
        self.assertIsNone(user.phone)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class AuthViewTests(TestCase):
    def test_register_creates_user_and_redirects_to_login(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Мария",
                "surname": "Иванова",
                "email": "maria@example.com",
                "password": "password123",
            },
        )
        self.assertRedirects(response, reverse("users:login"))
        self.assertTrue(User.objects.filter(email="maria@example.com").exists())

    def test_login_redirects_to_projects(self):
        User.objects.create_user(
            email="maria@example.com",
            password="password123",
            name="Мария",
            surname="Иванова",
        )
        response = self.client.post(
            reverse("users:login"),
            {"email": "maria@example.com", "password": "password123"},
        )
        self.assertRedirects(response, reverse("projects:list"))

    def test_login_with_wrong_password_shows_error(self):
        User.objects.create_user(
            email="maria@example.com",
            password="password123",
            name="Мария",
            surname="Иванова",
        )
        response = self.client.post(
            reverse("users:login"),
            {"email": "maria@example.com", "password": "wrong"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_edit_profile_requires_login(self):
        response = self.client.get(reverse("users:edit_profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response.url)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProfileFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password="password123",
            name="Иван",
            surname="Петров",
        )

    def test_phone_eight_is_normalized_to_plus_seven(self):
        form = ProfileForm(
            {
                "name": "Иван",
                "surname": "Петров",
                "phone": "89991234567",
                "about": "",
                "github_url": "",
            },
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone, "+79991234567")

    def test_invalid_phone_is_rejected(self):
        form = ProfileForm(
            {
                "name": "Иван",
                "surname": "Петров",
                "phone": "12345",
                "about": "",
                "github_url": "",
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_phone_must_be_unique(self):
        User.objects.create_user(
            email="other-phone@example.com",
            password="password123",
            name="Другой",
            surname="Телефон",
            phone="+79991234567",
        )
        form = ProfileForm(
            {
                "name": "Иван",
                "surname": "Петров",
                "phone": "89991234567",
                "about": "",
                "github_url": "",
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_github_url_must_point_to_github(self):
        form = ProfileForm(
            {
                "name": "Иван",
                "surname": "Петров",
                "phone": "+79991234567",
                "about": "",
                "github_url": "https://gitlab.com/example",
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("github_url", form.errors)

    def test_github_url_accepts_github(self):
        form = ProfileForm(
            {
                "name": "Иван",
                "surname": "Петров",
                "phone": "+79991234567",
                "about": "",
                "github_url": "https://github.com/example",
            },
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserFilterTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            email="author@example.com",
            password="password123",
            name="Автор",
            surname="Проектов",
        )
        self.viewer = User.objects.create_user(
            email="viewer@example.com",
            password="password123",
            name="Зритель",
            surname="Фильтров",
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="password123",
            name="Другой",
            surname="Пользователь",
        )

    def test_users_are_sorted_newest_first(self):
        response = self.client.get(reverse("users:list"))
        participants = list(response.context["participants"])
        self.assertEqual(participants[0], self.other)

    def test_filter_by_favorite_project_authors(self):
        from projects.models import Project

        project = Project.objects.create(name="Проект", owner=self.author)
        self.viewer.favorites.add(project)
        self.client.force_login(self.viewer)

        response = self.client.get(
            reverse("users:list"),
            {"filter": "owners-of-favorite-projects"},
        )
        participants = list(response.context["participants"])
        self.assertIn(self.author, participants)
        self.assertNotIn(self.other, participants)

    def test_filter_by_participants_of_my_projects(self):
        from projects.models import Project

        project = Project.objects.create(name="Мой проект", owner=self.viewer)
        project.participants.add(self.other)
        self.client.force_login(self.viewer)

        response = self.client.get(
            reverse("users:list"),
            {"filter": "participants-of-my-projects"},
        )
        participants = list(response.context["participants"])
        self.assertIn(self.other, participants)

    def test_filter_by_authors_of_projects_i_participate_in(self):
        from projects.models import Project

        project = Project.objects.create(name="Чужой проект", owner=self.other)
        project.participants.add(self.viewer)
        self.client.force_login(self.viewer)

        response = self.client.get(
            reverse("users:list"),
            {"filter": "owners-of-participating-projects"},
        )
        participants = list(response.context["participants"])
        self.assertIn(self.other, participants)
        self.assertNotIn(self.author, participants)

    def test_filter_by_users_interested_in_my_projects(self):
        from projects.models import Project

        project = Project.objects.create(name="Мой проект", owner=self.viewer)
        self.other.favorites.add(project)
        self.client.force_login(self.viewer)

        response = self.client.get(
            reverse("users:list"),
            {"filter": "interested-in-my-projects"},
        )
        participants = list(response.context["participants"])
        self.assertIn(self.other, participants)

    def test_filter_is_ignored_for_anonymous_user(self):
        response = self.client.get(
            reverse("users:list"),
            {"filter": "owners-of-favorite-projects"},
        )
        self.assertIsNone(response.context["active_filter"])
        self.assertEqual(len(list(response.context["participants"])), 3)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class SeedDemoCommandTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_seed_demo_is_idempotent(self):
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)

        self.assertEqual(User.objects.count(), 4)
        self.assertTrue(
            User.objects.get(email="admin@teamfinder.local").is_superuser
        )
        for email in (
            "maria@yandex.ru",
            "ivan@example.com",
            "petr@example.com",
        ):
            user = User.objects.get(email=email)
            self.assertTrue(user.owned_projects.exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class SeedUsersCommandTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_seed_users_is_idempotent(self):
        from projects.models import Project

        call_command("seed_users", verbosity=0)
        call_command("seed_users", verbosity=0)

        self.assertEqual(User.objects.count(), 25)
        self.assertEqual(Project.objects.count(), 25)
        self.assertEqual(
            User.objects.values("phone").distinct().count(),
            25,
        )
        for user in User.objects.all():
            self.assertTrue(user.owned_projects.exists())
        for project in Project.objects.all():
            self.assertTrue(
                project.participants.filter(pk=project.owner_id).exists()
            )
