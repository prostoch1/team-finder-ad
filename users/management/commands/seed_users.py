from django.core.management.base import BaseCommand

from projects.models import Project
from users.models import User

DEMO_PASSWORD = "password"

PEOPLE = [
    ("Алексей", "Смирнов"),
    ("Дарья", "Кузнецова"),
    ("Максим", "Попов"),
    ("Анна", "Васильева"),
    ("Игорь", "Соколов"),
    ("Елена", "Михайлова"),
    ("Никита", "Новиков"),
    ("Ольга", "Фёдорова"),
    ("Павел", "Морозов"),
    ("Татьяна", "Волкова"),
    ("Сергей", "Алексеев"),
    ("Юлия", "Лебедева"),
    ("Дмитрий", "Семёнов"),
    ("Ксения", "Егорова"),
    ("Артём", "Павлов"),
    ("Виктория", "Козлова"),
    ("Роман", "Степанов"),
    ("Полина", "Николаева"),
    ("Кирилл", "Орлов"),
    ("София", "Андреева"),
    ("Егор", "Макаров"),
    ("Алиса", "Никитина"),
    ("Владимир", "Захаров"),
    ("Марина", "Зайцева"),
    ("Тимур", "Соловьёв"),
]

ABOUT = [
    "Frontend-разработчик: React, TypeScript, вёрстка.",
    "Backend-разработчик на Python и Django.",
    "Дизайнер интерфейсов и UX-исследователь.",
    "Мобильный разработчик: Kotlin и Swift.",
    "DevOps-инженер: Docker, CI/CD, Linux.",
    "Аналитик данных и Python-разработчик.",
    "QA-инженер, автоматизация тестирования.",
    "Продакт-менеджер, люблю pet-проекты.",
    "Fullstack-разработчик: Django и Vue.",
    "Технический писатель и редактор.",
]


class Command(BaseCommand):
    help = (
        "Создаёт 25 демонстрационных пользователей "
        "и по одному проекту у каждого."
    )

    def handle(self, *args, **options):
        users = []
        projects = []

        for index, (name, surname) in enumerate(PEOPLE, start=1):
            user = self._create_user(index, name, surname)
            project = self._create_project(index, user, surname)
            users.append(user)
            projects.append(project)

        self._create_relations(users, projects)

        if options["verbosity"] > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Готово: {len(users)} пользователей "
                    f"и {len(projects)} проектов добавлены."
                )
            )

    def _create_user(self, index, name, surname):
        email = f"user{index:02d}@example.com"
        phone = f"+7999000{100 + index:04d}"
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "name": name,
                "surname": surname,
                "phone": phone,
                "about": ABOUT[(index - 1) % len(ABOUT)],
                "github_url": (
                    f"https://github.com/teamfinder-user{index:02d}"
                ),
            },
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
        return user

    def _create_project(self, index, owner, surname):
        status = (
            Project.STATUS_CLOSED
            if index % 5 == 0
            else Project.STATUS_OPEN
        )
        project, _ = Project.objects.get_or_create(
            name=f"Проект {surname}",
            owner=owner,
            defaults={
                "description": (
                    "Демонстрационный pet-проект пользователя "
                    f"{owner.name} {owner.surname}."
                ),
                "github_url": (
                    f"https://github.com/teamfinder-user{index:02d}/project"
                ),
                "status": status,
            },
        )
        return project

    def _create_relations(self, users, projects):
        total = len(projects)
        for index, user in enumerate(users):
            project = projects[index]
            next_user = users[(index + 1) % total]
            project.participants.add(user, next_user)
            user.favorites.add(projects[(index + 3) % total])
