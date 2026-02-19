from django.db import models
from django.conf import settings


class Request(models.Model):
    class Status(models.TextChoices):
        NEW = 'new', 'Новая'
        ASSIGNED = 'assigned', 'Назначена'
        IN_PROGRESS = 'in_progress', 'В работе'
        DONE = 'done', 'Выполнена'
        CANCELED = 'canceled', 'Отменена'

    client_name = models.CharField('Имя клиента', max_length=200)
    phone = models.CharField('Телефон', max_length=20)
    address = models.TextField('Адрес')
    problem_text = models.TextField('Описание проблемы')

    status = models.CharField(
        'Статус',
        max_length=20,
        choices=Status.choices,
        default=Status.NEW
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_requests',
        verbose_name='Назначено мастеру',
        limit_choices_to={'role': 'master'}
    )

    created_at = models.DateTimeField('Создана', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлена', auto_now=True)
    version = models.IntegerField('Версия', default=1)

    class Meta:
        verbose_name = 'Заявка'
        verbose_name_plural = 'Заявки'
        ordering = ['-created_at']

    def __str__(self):
        return f"Заявка #{self.id} - {self.client_name}"

    def can_be_assigned(self):
        return self.status == self.Status.NEW

    def can_be_taken_by(self, user):
        return (user.is_master() and
                self.status == self.Status.ASSIGNED and
                self.assigned_to == user)

    def can_be_completed_by(self, user):
        return (user.is_master() and
                self.status == self.Status.IN_PROGRESS and
                self.assigned_to == user)

    def can_be_canceled_by(self, user):
        return (user.is_dispatcher() and
                self.status in [self.Status.NEW, self.Status.ASSIGNED, self.Status.IN_PROGRESS])