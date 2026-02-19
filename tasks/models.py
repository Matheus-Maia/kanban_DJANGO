from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class Task(models.Model):
	STATUS_BACKLOG = "BACKLOG"
	STATUS_IN_PROGRESS = "IN_PROGRESS"
	STATUS_DONE = "DONE"

	STATUS_CHOICES = [
		(STATUS_BACKLOG, "Backlog"),
		(STATUS_IN_PROGRESS, "In Progress"),
		(STATUS_DONE, "Done"),
	]

	title = models.CharField(max_length=255)
	description = models.TextField(blank=True)
	status = models.CharField(max_length=32, choices=STATUS_CHOICES, default=STATUS_BACKLOG)
	assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
	priority = models.PositiveSmallIntegerField(default=3)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ["-created_at"]

	def __str__(self) -> str:
		return f"[{self.pk}] {self.title}"

	def pick(self, user):
		"""
		Try to pick (assign) this task to `user` in a transaction-safe way.
		Returns True if assignment succeeded, False if already assigned.
		"""
		with transaction.atomic():
			# refetch row with select_for_update
			task = Task.objects.select_for_update().get(pk=self.pk)
			if task.assigned_to is not None:
				return False
			task.assigned_to = user
			task.status = Task.STATUS_IN_PROGRESS
			task.updated_at = timezone.now()
			task.save(update_fields=["assigned_to", "status", "updated_at"])
			TaskAudit.record(task, user, action="picked")
			return True

	def complete(self, user):
		"""
		Mark this task as completed. Only the assigned user should complete.
		Returns True on success, False otherwise.
		"""
		if self.assigned_to_id != getattr(user, "id", None):
			return False
		self.status = Task.STATUS_DONE
		self.updated_at = timezone.now()
		self.save(update_fields=["status", "updated_at"])
		TaskAudit.record(self, user, action="completed")
		return True


class TaskAudit(models.Model):
	task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="audits")
	user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
	action = models.CharField(max_length=64)
	timestamp = models.DateTimeField(auto_now_add=True)
	meta = models.JSONField(blank=True, null=True)

	@classmethod
	def record(cls, task, user, action: str, meta: dict | None = None):
		cls.objects.create(task=task, user=user, action=action, meta=meta or {})

	def __str__(self) -> str:
		return f"{self.timestamp.isoformat()} - {self.action} on {self.task_id} by {self.user_id}"
