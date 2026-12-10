import shutil
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from users.models import User

from .forms import ProjectForm
from .models import Project

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="password123",
            name="Владелец",
            surname="Проекта",
        )
        self.stranger = User.objects.create_user(
            email="stranger@example.com",
            password="password123",
            name="Посторонний",
            surname="Пользователь",
        )
        self.project = Project.objects.create(
            name="Тестовый проект",
            description="Описание",
            owner=self.owner,
            status=Project.STATUS_OPEN,
        )

    def test_project_list_page(self):
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тестовый проект")
        self.assertIn("page_obj", response.context)

    def test_project_detail_page(self):
        response = self.client.get(
            reverse("projects:detail", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["project"], self.project)

    def test_create_project_sets_current_user_as_owner(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Новый проект",
                "description": "Описание",
                "github_url": "",
                "status": Project.STATUS_OPEN,
            },
        )
        project = Project.objects.get(name="Новый проект")
        self.assertRedirects(
            response,
            reverse("projects:detail", args=[project.pk]),
        )
        self.assertEqual(project.owner, self.owner)
        self.assertIn(self.owner, project.participants.all())

    def test_create_project_rejects_non_github_url(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Проект с GitLab",
                "description": "Описание",
                "github_url": "https://gitlab.com/example/project",
                "status": Project.STATUS_OPEN,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("github_url", response.context["form"].errors)
        self.assertFalse(
            Project.objects.filter(name="Проект с GitLab").exists()
        )

    def test_status_field_uses_russian_labels(self):
        form = ProjectForm()
        labels = dict(form.fields["status"].choices)
        self.assertEqual(labels[Project.STATUS_OPEN], "Открыт")
        self.assertEqual(labels[Project.STATUS_CLOSED], "Закрыт")

    def test_edit_project_forbidden_for_non_owner(self):
        self.client.force_login(self.stranger)
        response = self.client.get(
            reverse("projects:edit", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_complete_project_by_owner(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:complete", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "project_status": "closed"},
        )
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.STATUS_CLOSED)

    def test_complete_project_forbidden_for_non_owner(self):
        self.client.force_login(self.stranger)
        response = self.client.post(
            reverse("projects:complete", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.STATUS_OPEN)

    def test_complete_already_closed_project_returns_error(self):
        self.project.status = Project.STATUS_CLOSED
        self.project.save(update_fields=["status"])
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:complete", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 400)

    def test_toggle_participate(self):
        self.client.force_login(self.stranger)

        response = self.client.post(
            reverse("projects:toggle_participate", args=[self.project.pk])
        )
        self.assertEqual(response.json(), {"status": "ok", "participant": True})
        self.assertIn(self.stranger, self.project.participants.all())

        response = self.client.post(
            reverse("projects:toggle_participate", args=[self.project.pk])
        )
        self.assertEqual(response.json(), {"status": "ok", "participant": False})
        self.assertNotIn(self.stranger, self.project.participants.all())

    def test_toggle_participate_requires_login(self):
        response = self.client.post(
            reverse("projects:toggle_participate", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 401)

    def test_toggle_favorite(self):
        self.client.force_login(self.stranger)

        response = self.client.post(
            reverse("projects:toggle_favorite", args=[self.project.pk])
        )
        self.assertEqual(response.json(), {"status": "ok", "favorited": True})
        self.assertIn(self.project, self.stranger.favorites.all())

        response = self.client.post(
            reverse("projects:toggle_favorite", args=[self.project.pk])
        )
        self.assertEqual(response.json(), {"status": "ok", "favorited": False})
        self.assertNotIn(self.project, self.stranger.favorites.all())

    def test_toggle_favorite_requires_login(self):
        response = self.client.post(
            reverse("projects:toggle_favorite", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 401)

    def test_favorites_page_shows_only_own_projects(self):
        other_project = Project.objects.create(
            name="Чужой избранный",
            owner=self.stranger,
        )
        self.stranger.favorites.add(other_project, self.project)
        self.client.force_login(self.stranger)

        response = self.client.get(reverse("projects:favorites"))
        projects = list(response.context["projects"])
        self.assertIn(self.project, projects)
        self.assertIn(other_project, projects)

        self.client.force_login(self.owner)
        response = self.client.get(reverse("projects:favorites"))
        self.assertEqual(list(response.context["projects"]), [])

    def test_favorites_page_always_renders_empty_template(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("projects:favorites"))
        self.assertContains(response, 'id="empty-favorite-template"')

        self.owner.favorites.add(self.project)
        response = self.client.get(reverse("projects:favorites"))
        self.assertContains(
            response,
            'id="empty-favorite-template" style="display:none"',
        )

    def test_favorites_page_requires_login(self):
        response = self.client.get(reverse("projects:favorites"))
        self.assertEqual(response.status_code, 302)

    def test_project_list_pagination(self):
        for number in range(13):
            Project.objects.create(
                name=f"Проект {number}",
                owner=self.owner,
            )

        response = self.client.get(reverse("projects:list"))
        self.assertEqual(len(response.context["page_obj"].object_list), 12)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)
