from django.test import TestCase, Client, TransactionTestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from requests.models import Request
import threading
import time

User = get_user_model()


class BaseTestMixin:
    """Базовый миксин с общими методами"""

    def create_user(self, username, role, password='pass123', **kwargs):
        """Создание пользователя"""
        return User.objects.create_user(
            username=username,
            password=password,
            role=role,
            **kwargs
        )

    def create_request(self, **kwargs):
        """Создание заявки"""
        defaults = {
            'client_name': 'Тест',
            'phone': '123',
            'address': 'Адрес',
            'problem_text': 'Проблема',
            'status': Request.Status.NEW
        }
        defaults.update(kwargs)
        return Request.objects.create(**defaults)


class UserModelTests(TestCase, BaseTestMixin):
    """Тесты модели пользователя - оптимизировано"""

    def setUp(self):
        self.dispatcher = self.create_user('dispatcher', 'dispatcher',
                                           first_name='Иван', last_name='Диспетчеров')
        self.master = self.create_user('master', 'master',
                                       first_name='Петр', last_name='Мастеров')

    def test_user_roles(self):
        """Тест ролей - 1 тест вместо 3"""
        self.assertTrue(self.dispatcher.is_dispatcher())
        self.assertFalse(self.dispatcher.is_master())
        self.assertTrue(self.master.is_master())
        self.assertFalse(self.master.is_dispatcher())

    def test_user_str_and_names(self):
        """Тест строк и имен - 1 тест вместо 2"""
        self.assertIn('dispatcher', str(self.dispatcher))
        self.assertIn('Диспетчер', str(self.dispatcher))
        self.assertEqual(self.master.get_full_name(), 'Петр Мастеров')


class RequestModelTests(TestCase, BaseTestMixin):
    """Тесты модели Request - оптимизировано"""

    def setUp(self):
        self.dispatcher = self.create_user('disp', 'dispatcher')
        self.master = self.create_user('mast', 'master')
        self.request = self.create_request(
            client_name='Клиент',
            status=Request.Status.NEW
        )

    def test_request_creation(self):
        """Тест создания заявки"""
        self.assertEqual(self.request.client_name, 'Клиент')
        self.assertEqual(self.request.status, 'new')
        self.assertIsNone(self.request.assigned_to)
        self.assertIn(f"Заявка #{self.request.id}", str(self.request))

    def test_status_methods(self):
        """Тест всех статусов в одном цикле"""
        test_cases = [
            (Request.Status.NEW, {'assign': True, 'take': False, 'complete': False, 'cancel': True}),
            (Request.Status.ASSIGNED, {'assign': False, 'take': True, 'complete': False, 'cancel': True}),
            (Request.Status.IN_PROGRESS, {'assign': False, 'take': False, 'complete': True, 'cancel': True}),
            (Request.Status.DONE, {'assign': False, 'take': False, 'complete': False, 'cancel': False}),
            (Request.Status.CANCELED, {'assign': False, 'take': False, 'complete': False, 'cancel': False}),
        ]

        self.request.assigned_to = self.master

        for status, expected in test_cases:
            with self.subTest(status=status):
                self.request.status = status
                self.assertEqual(self.request.can_be_assigned(), expected['assign'])
                self.assertEqual(self.request.can_be_taken_by(self.master), expected['take'])
                self.assertEqual(self.request.can_be_completed_by(self.master), expected['complete'])
                self.assertEqual(self.request.can_be_canceled_by(self.dispatcher), expected['cancel'])

    def test_ordering(self):
        """Тест сортировки"""
        time.sleep(0.01)  # Минимальная задержка
        request2 = self.create_request(client_name='Второй')
        requests = Request.objects.all()
        self.assertEqual(requests[0].id, request2.id)


class RequestViewTests(TestCase, BaseTestMixin):
    """Тесты представлений - оптимизировано"""

    @classmethod
    def setUpTestData(cls):
        """Создаем данные один раз для всех тестов"""
        cls.dispatcher = cls().create_user('dispatcher', 'dispatcher', password='disp123')
        cls.master = cls().create_user('master', 'master', password='mast123')
        cls.other_master = cls().create_user('other_master', 'master', password='other123')

        # Создаем заявки разных статусов
        cls.requests = {}
        statuses = ['new', 'assigned', 'in_progress', 'done', 'canceled']
        for status in statuses:
            cls.requests[status] = cls().create_request(
                client_name=f'Client_{status}',
                status=getattr(Request.Status, status.upper()),
                assigned_to=cls.master if status in ['assigned', 'in_progress', 'done'] else None
            )

    def setUp(self):
        self.client = Client()

    def test_access_controls(self):
        """Тест контроля доступа - 1 тест вместо 3"""
        # Неавторизованный
        response = self.client.get(reverse('requests:dispatcher_panel'))
        self.assertEqual(response.status_code, 302)

        # Диспетчер
        self.client.login(username='dispatcher', password='disp123')
        response = self.client.get(reverse('requests:dispatcher_panel'))
        self.assertEqual(response.status_code, 200)

        # Мастер
        self.client.login(username='master', password='mast123')
        response = self.client.get(reverse('requests:master_panel'))
        self.assertEqual(response.status_code, 200)

        # Мастер не имеет доступа к панели диспетчера
        response = self.client.get(reverse('requests:dispatcher_panel'))
        self.assertEqual(response.status_code, 302)

    def test_dispatcher_panel_filter(self):
        """Тест фильтрации в панели диспетчера"""
        self.client.login(username='dispatcher', password='disp123')

        for status in ['new', 'assigned', 'in_progress']:
            with self.subTest(status=status):
                response = self.client.get(
                    reverse('requests:dispatcher_panel'),
                    {'status': status}
                )
                self.assertEqual(response.status_code, 200)
                if response.context['requests']:
                    self.assertEqual(response.context['requests'][0].status, status)

    def test_create_request(self):
        """Тест создания заявки - GET и POST вместе"""
        self.client.login(username='dispatcher', password='disp123')

        # GET
        response = self.client.get(reverse('requests:create_request'))
        self.assertEqual(response.status_code, 200)

        # POST валидный
        data = {
            'client_name': 'Новый клиент',
            'phone': '+7 (999) 999-99-99',
            'address': 'ул. Тестовая',
            'problem_text': 'Тест',
        }
        response = self.client.post(reverse('requests:create_request'), data)
        self.assertRedirects(response, reverse('requests:dashboard'))
        self.assertTrue(Request.objects.filter(client_name='Новый клиент').exists())

        # POST невалидный
        response = self.client.post(reverse('requests:create_request'), {})
        self.assertEqual(response.status_code, 200)

    def test_assign_master(self):
        """Тест назначения мастера"""
        self.client.login(username='dispatcher', password='disp123')
        new_request = self.requests['new']

        # Успешное назначение
        response = self.client.post(
            reverse('requests:assign_master', args=[new_request.id]),
            {'master_id': self.master.id}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])

        new_request.refresh_from_db()
        self.assertEqual(new_request.status, Request.Status.ASSIGNED)

        # Назначение без мастера
        response = self.client.post(
            reverse('requests:assign_master', args=[new_request.id]),
            {}
        )
        self.assertEqual(response.status_code, 400)

    def test_take_request(self):
        """Тест взятия заявки"""
        self.client.login(username='master', password='mast123')
        assigned = self.requests['assigned']

        # Успешное взятие
        response = self.client.post(
            reverse('requests:take_request', args=[assigned.id])
        )
        self.assertEqual(response.status_code, 200)

        assigned.refresh_from_db()
        self.assertEqual(assigned.status, Request.Status.IN_PROGRESS)

        # Взятие чужой заявки
        self.client.login(username='other_master', password='other123')
        response = self.client.post(
            reverse('requests:take_request', args=[assigned.id])
        )
        self.assertEqual(response.status_code, 400)

    def test_complete_request(self):
        """Тест завершения заявки"""
        self.client.login(username='master', password='mast123')
        in_progress = self.requests['in_progress']

        response = self.client.post(
            reverse('requests:complete_request', args=[in_progress.id])
        )
        self.assertEqual(response.status_code, 200)

        in_progress.refresh_from_db()
        self.assertEqual(in_progress.status, Request.Status.DONE)

    def test_cancel_request(self):
        """Тест отмены заявки"""
        self.client.login(username='dispatcher', password='disp123')
        new_request = self.requests['new']

        response = self.client.post(
            reverse('requests:cancel_request', args=[new_request.id])
        )
        self.assertEqual(response.status_code, 200)

        new_request.refresh_from_db()
        self.assertEqual(new_request.status, Request.Status.CANCELED)

    def test_get_request_status(self):
        """Тест получения статуса"""
        self.client.login(username='dispatcher', password='disp123')

        response = self.client.get(
            reverse('requests:get_request_status', args=[self.requests['new'].id])
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'new')

    def test_dashboard_redirect(self):
        """Тест редиректов дашборда"""
        self.client.login(username='dispatcher', password='disp123')
        response = self.client.get(reverse('requests:dashboard'))
        self.assertRedirects(response, reverse('requests:dispatcher_panel'))

        self.client.login(username='master', password='mast123')
        response = self.client.get(reverse('requests:dashboard'))
        self.assertRedirects(response, reverse('requests:master_panel'))


class RaceConditionTest(TransactionTestCase, BaseTestMixin):
    """Тест защиты от гонок - используем TransactionTestCase для изоляции"""

    def setUp(self):
        self.master = self.create_user('master', 'master', password='123')
        self.request = self.create_request(
            client_name='Гонка',
            status=Request.Status.ASSIGNED,
            assigned_to=self.master
        )

    def take_request(self, results):
        """Функция для потока"""
        client = Client()
        if client.login(username='master', password='123'):
            response = client.post(
                reverse('requests:take_request', args=[self.request.id])
            )
            results.append(response.status_code)

    def test_concurrent_take_request(self):
        """Тест конкурентного взятия заявки"""
        results = []
        threads = []

        # Запускаем 3 потока
        for _ in range(3):
            t = threading.Thread(target=self.take_request, args=(results,))
            t.start()
            threads.append(t)
            time.sleep(0.05)

        for t in threads:
            t.join()

        # Проверяем что только один успешен
        success_count = sum(1 for r in results if r == 200)
        self.assertEqual(success_count, 1)

        # Остальные должны быть ошибками
        error_count = sum(1 for r in results if r != 200)
        self.assertEqual(error_count, 2)

        # Проверяем финальный статус
        self.request.refresh_from_db()
        self.assertEqual(self.request.status, Request.Status.IN_PROGRESS)


class SeedDataTest(TestCase):
    """Тест команды seed_data"""

    def test_seed_command(self):
        """Тест заполнения тестовыми данными"""
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(Request.objects.count(), 0)

        call_command('seed_data')

        self.assertEqual(User.objects.filter(role='dispatcher').count(), 1)
        self.assertEqual(User.objects.filter(role='master').count(), 2)
        self.assertGreater(Request.objects.count(), 0)

        # Проверка паролей
        dispatcher = User.objects.get(username='dispatcher')
        self.assertTrue(dispatcher.check_password('dispatcher123'))