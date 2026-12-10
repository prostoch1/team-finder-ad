from django.core.management.base import BaseCommand

from projects.models import Project
from users.models import User

ADMIN_EMAIL = "admin@teamfinder.local"
ADMIN_PASSWORD = "admin12345"
DEMO_PASSWORD = "password"

DEMO_USERS = [
    ("maria@yandex.ru", "Мария", "Иванова", "+79990000001"),
    ("ivan@example.com", "Иван", "Петров", "+79990000002"),
    ("petr@example.com", "Пётр", "Сидоров", "+79990000003"),
]

DEMO_PROJECTS = [
    {
        "name": "Платформа для поиска команды",
        "owner_email": "maria@yandex.ru",
        "description": (
            "Сервис, где разработчики и дизайнеры "
            "находят единомышленников."
        ),
        "github_url": "https://github.com/example/teamfinder",
        "status": Project.STATUS_OPEN,
    },
    {
        "name": "Дизайн-система для стартапа",
        "owner_email": "ivan@example.com",
        "description": "Собираем UI-kit и библиотеку компонентов.",
        "github_url": "",
        "status": Project.STATUS_OPEN,
    },
    {
        "name": "Мобильное приложение для pet-проектов",
        "owner_email": "petr@example.com",
        "description": "iOS/Android приложение для публикации идей.",
        "github_url": "",
        "status": Project.STATUS_OPEN,
    },
]


class Command(BaseCommand):
    help = (
        "Создаёт администратора, демонстрационных пользователей "
        "и проекты. Команду можно запускать повторно."
    )

    def handle(self, *args, **options):
        self._create_admin()
        users = self._create_users()
        projects = self._create_projects(users)
        self._create_relations(users, projects)
        if options["verbosity"] > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    "Готово: администратор, 3 пользователя "
                    "и 3 проекта добавлены."
                )
            )

    def _create_admin(self):
        admin, created = User.objects.get_or_create(
            email=ADMIN_EMAIL,
            defaults={
                "name": "Admin",
                "surname": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password(ADMIN_PASSWORD)
            admin.save()
        elif not (admin.is_staff and admin.is_superuser):
            admin.is_staff = True
            admin.is_superuser = True
            admin.save(update_fields=["is_staff", "is_superuser"])

    def _create_users(self):
        users = {}
        for email, name, surname, phone in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "name": name,
                    "surname": surname,
                    "phone": phone,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            users[email] = user
        return users

    def _create_projects(self, users):
        projects = {}
        for data in DEMO_PROJECTS:
            project, _ = Project.objects.get_or_create(
                name=data["name"],
                owner=users[data["owner_email"]],
                defaults={
                    "description": data["description"],
                    "github_url": data["github_url"],
                    "status": data["status"],
                },
            )
            project.participants.add(project.owner)
            projects[data["name"]] = project
        return projects

    def _create_relations(self, users, projects):
        maria = users["maria@yandex.ru"]
        ivan = users["ivan@example.com"]
        petr = users["petr@example.com"]

        teamfinder = projects["Платформа для поиска команды"]
        design_system = projects["Дизайн-система для стартапа"]
        mobile_app = projects["Мобильное приложение для pet-проектов"]

        maria.favorites.add(design_system, mobile_app)
        ivan.favorites.add(teamfinder)
        teamfinder.participants.add(ivan, petr)
        design_system.participants.add(petr)
