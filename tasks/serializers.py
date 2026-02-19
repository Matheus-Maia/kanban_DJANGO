from rest_framework import serializers

from .models import Task, TaskAudit
from django.contrib.auth import get_user_model

User = get_user_model()


class TaskAuditSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField()

    class Meta:
        model = TaskAudit
        fields = ("id", "action", "user", "timestamp", "meta")


class TaskSerializer(serializers.ModelSerializer):
    assigned_to = serializers.StringRelatedField(read_only=True)
    assigned_to_id = serializers.IntegerField(read_only=True)
    audits = TaskAuditSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = ("id", "title", "description", "status", "assigned_to", "assigned_to_id", "priority", "created_at", "updated_at", "audits")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password")

    def create(self, validated_data):
        user = User.objects.create_user(username=validated_data.get("username"), email=validated_data.get("email"), password=validated_data.get("password"))
        return user
