from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        DISPATCHER = 'dispatcher', 'Диспетчер'
        MASTER = 'master', 'Мастер'

    role = models.CharField(
        'Роль',
        max_length=20,
        choices=Role.choices,
        default=Role.MASTER
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def is_dispatcher(self):
        return self.role == self.Role.DISPATCHER

    def is_master(self):
        return self.role == self.Role.MASTER