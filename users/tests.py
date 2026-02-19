from django.test import TestCase
from django.contrib.auth import get_user_model

User = get_user_model()


class UserTests(TestCase):
    """Тесты для модели пользователя"""

    @classmethod
    def setUpTestData(cls):
        """Создаем данные один раз для всех тестов"""
        cls.dispatcher = User.objects.create_user(
            username='test_disp',
            password='test123',
            role='dispatcher',
            email='disp@test.com',
            first_name='Иван',
            last_name='Петров'
        )
        cls.master = User.objects.create_user(
            username='test_master',
            password='test123',
            role='master',
            first_name='Петр',
            last_name='Иванов'
        )

    def test_user_roles(self):
        """Тест ролей пользователей"""
        self.assertTrue(self.dispatcher.is_dispatcher())
        self.assertFalse(self.dispatcher.is_master())
        self.assertTrue(self.master.is_master())
        self.assertFalse(self.master.is_dispatcher())

    def test_user_representations(self):
        """Тест представлений пользователя (str, full_name, short_name)"""
        self.assertIn('test_disp', str(self.dispatcher))
        self.assertIn('Диспетчер', str(self.dispatcher))
        self.assertEqual(self.dispatcher.get_full_name(), 'Иван Петров')
        self.assertEqual(self.dispatcher.get_short_name(), 'Иван')
        self.assertEqual(self.master.get_full_name(), 'Петр Иванов')