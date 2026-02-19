from django.test import TestCase
from django.contrib.auth import get_user_model

from .models import Task


class TaskModelTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='tester', password='pass')
        self.task = Task.objects.create(title='Test task')

    def test_pick_task(self):
        ok = self.task.pick(self.user)
        self.assertTrue(ok)
        t = Task.objects.get(pk=self.task.pk)
        self.assertEqual(t.assigned_to, self.user)
        self.assertEqual(t.status, Task.STATUS_IN_PROGRESS)

    def test_cannot_pick_when_assigned(self):
        ok = self.task.pick(self.user)
        self.assertTrue(ok)
        other = get_user_model().objects.create_user(username='other', password='x')
        ok2 = self.task.pick(other)
        self.assertFalse(ok2)

    def test_complete_only_by_assignee(self):
        ok = self.task.pick(self.user)
        self.assertTrue(ok)
        wrong = get_user_model().objects.create_user(username='wrong', password='x')
        got = self.task.complete(wrong)
        self.assertFalse(got)
        got2 = self.task.complete(self.user)
        self.assertTrue(got2)
        t = Task.objects.get(pk=self.task.pk)
        self.assertEqual(t.status, Task.STATUS_DONE)
from django.test import TestCase

# Create your tests here.
