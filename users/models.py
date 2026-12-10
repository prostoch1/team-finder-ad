import colorsys
import random
import re
import uuid
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageDraw, ImageFont

from team_finder.validators import validate_github_url


def _load_avatar_font(size):
    candidates = [
        settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf",
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_avatar_file(letter, size=200):
    """Рисует первую букву имени на однотонном фоне.

    Возвращает PNG-байты готового аватара.
    """
    hue = random.random()
    red, green, blue = colorsys.hsv_to_rgb(hue, 0.45, 0.62)
    background = (int(red * 255), int(green * 255), int(blue * 255))

    image = Image.new("RGB", (size, size), background)
    draw = ImageDraw.Draw(image)
    font = _load_avatar_font(int(size * 0.55))
    draw.text(
        (size / 2, size / 2),
        letter or "?",
        font=font,
        fill=(255, 255, 255),
        anchor="mm",
    )

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email обязателен")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("name", "Admin")
        extra_fields.setdefault("surname", "Admin")

        if extra_fields.get("is_staff") is not True:
            raise ValueError(
                "Суперпользователь должен иметь is_staff=True"
            )
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(
                "Суперпользователь должен иметь is_superuser=True"
            )

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None

    email = models.EmailField("адрес электронной почты", unique=True)
    name = models.CharField("имя", max_length=124)
    surname = models.CharField("фамилия", max_length=124)
    avatar = models.ImageField("аватар", upload_to="avatars/", blank=True)
    phone = models.CharField(
        "телефон",
        max_length=12,
        blank=True,
        null=True,
        unique=True,
    )
    github_url = models.URLField(
        "ссылка на Github",
        blank=True,
        validators=[validate_github_url],
    )
    about = models.TextField("описание профиля", max_length=256, blank=True)
    favorites = models.ManyToManyField(
        "projects.Project",
        verbose_name="избранные проекты",
        related_name="interested_users",
        blank=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    objects = UserManager()

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        if self.phone:
            digits = re.sub(r"\D", "", self.phone)
            if len(digits) == 11 and digits[0] in "78":
                self.phone = "+7" + digits[1:]
        else:
            self.phone = None

        if not self.avatar:
            letter = (self.name or self.email or "?")[0].upper()
            file_name = f"avatar_{uuid.uuid4().hex}.png"
            self.avatar.save(
                file_name,
                ContentFile(generate_avatar_file(letter)),
                save=False,
            )
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"avatar"}

        super().save(*args, **kwargs)
