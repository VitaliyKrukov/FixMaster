from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from requests.models import Request
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Заполняет базу тестовыми данными'

    def handle(self, *args, **options):
        self.stdout.write('Создание тестовых данных...')

        # Создаем диспетчера
        dispatcher, created = User.objects.get_or_create(
            username='dispatcher',
            defaults={
                'role': 'dispatcher',
                'email': 'dispatcher@fixmaster.local',
                'first_name': 'Иван',
                'last_name': 'Диспетчеров'
            }
        )
        if created:
            dispatcher.set_password('dispatcher123')
            dispatcher.save()
            self.stdout.write('  Создан диспетчер: dispatcher / dispatcher123')

        # Создаем мастеров
        masters = []
        for i in range(1, 3):
            master, created = User.objects.get_or_create(
                username=f'master{i}',
                defaults={
                    'role': 'master',
                    'email': f'master{i}@fixmaster.local',
                    'first_name': f'Мастер{i}',
                    'last_name': 'Петров'
                }
            )
            if created:
                master.set_password('master123')
                master.save()
                self.stdout.write(f'  Создан мастер: master{i} / master123')
            masters.append(master)

        # Создаем заявки
        clients = [
            {'name': 'ООО "Ромашка"', 'phone': '+7 (495) 123-45-67', 'address': 'ул. Ленина, 10'},
            {'name': 'ИП Петров', 'phone': '+7 (495) 234-56-78', 'address': 'пр. Мира, 25'},
            {'name': 'Кафе "Уют"', 'phone': '+7 (495) 345-67-89', 'address': 'ул. Гагарина, 15'},
            {'name': 'Магазин "Продукты"', 'phone': '+7 (495) 456-78-90', 'address': 'ул. Советская, 7'},
        ]

        problems = [
            'Не включается оборудование',
            'Странный шум при работе',
            'Требуется профилактика',
            'Сломался кондиционер',
        ]

        for i, client in enumerate(clients):
            status = random.choice([
                Request.Status.NEW,
                Request.Status.ASSIGNED,
                Request.Status.IN_PROGRESS,
                Request.Status.DONE,
                Request.Status.CANCELED,
            ])

            assigned_to = None
            if status in [Request.Status.ASSIGNED, Request.Status.IN_PROGRESS, Request.Status.DONE]:
                assigned_to = random.choice(masters)

            Request.objects.create(
                client_name=client['name'],
                phone=client['phone'],
                address=client['address'],
                problem_text=f"{problems[i % len(problems)]}. Нужна помощь.",
                status=status,
                assigned_to=assigned_to
            )

        self.stdout.write(self.style.SUCCESS(f'Создано {len(clients)} заявок'))