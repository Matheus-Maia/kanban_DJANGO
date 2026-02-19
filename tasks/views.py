from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import authenticate, login, logout, get_user_model
from .serializers import RegisterSerializer
from .serializers import TaskSerializer
from django.db.models import Q

User = get_user_model()

from .models import Task
from .models import TaskAudit
from django.db import transaction
from django.utils import timezone
from .forms import TaskCreateForm
from .serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    @action(detail=True, methods=["post"] )
    def take(self, request, pk=None):
        """Usuário pega (assign) a tarefa — usa lock de concorrência."""
        task = get_object_or_404(Task, pk=pk)
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        ok = task.pick(user)
        if not ok:
            return Response({"detail": "Task already assigned."}, status=status.HTTP_409_CONFLICT)

        task.refresh_from_db()
        serialized = TaskSerializer(task).data
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)("tasks", {"type": "task.changed", "event": "taken", "task_id": task.pk, "payload": serialized})
        return Response(serialized)

    @action(detail=True, methods=["post"] )
    def complete(self, request, pk=None):
        """Usuário marca tarefa como concluída — apenas assignee pode completar."""
        task = get_object_or_404(Task, pk=pk)
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        if task.assigned_to_id != getattr(user, "id", None):
            return Response({"detail": "Only assignee can complete this task."}, status=status.HTTP_403_FORBIDDEN)

        ok = task.complete(user)
        if not ok:
            return Response({"detail": "Cannot complete task."}, status=status.HTTP_400_BAD_REQUEST)

        task.refresh_from_db()
        serialized = TaskSerializer(task).data
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)("tasks", {"type": "task.changed", "event": "completed", "task_id": task.pk, "payload": serialized})
        return Response(serialized)

    @action(detail=False, methods=["get"])
    def my(self, request):
        """Retorna tarefas atribuídas ao usuário e tarefas relacionadas ao seu histórico (audits)."""
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        qs = Task.objects.filter(Q(assigned_to=user) | Q(audits__user=user)).distinct()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        """Excluir tarefa: apenas staff ou o usuário atribuído podem excluir."""
        instance = self.get_object()
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)
        if not (user.is_staff or instance.assigned_to_id == getattr(user, "id", None)):
            return Response({"detail": "Not allowed to delete this task."}, status=status.HTTP_403_FORBIDDEN)

        # capture payload before deletion
        payload = TaskSerializer(instance).data
        pk = instance.pk
        response = super().destroy(request, *args, **kwargs)

        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)("tasks", {"type": "task.changed", "event": "deleted", "task_id": pk, "payload": payload})
        return response


class RegisterView(APIView):
    """Simple user registration endpoint."""

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({"id": user.id, "username": user.username}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return Response({"detail": "ok", "username": user.username})
        return Response({"detail": "invalid_credentials"}, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"detail": "logged_out"})

    @action(detail=True, methods=["post"] )
    def complete(self, request, pk=None):
        task = get_object_or_404(Task, pk=pk)
        user = request.user
        if not user or not user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        ok = task.complete(user)
        if not ok:
            return Response({"detail": "Only assignee can complete this task."}, status=status.HTTP_403_FORBIDDEN)

        serialized = TaskSerializer(task).data
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)("tasks", {"type": "task.changed", "event": "completed", "task_id": task.pk, "payload": serialized})

        return Response(serialized)
# HTML views


def login_page(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        return render(request, "login.html", {"form": {}, "errors": True})
    return render(request, "login.html", {})


def register_page(request):
    if request.method == "POST":
        serializer = RegisterSerializer(data=request.POST)
        if serializer.is_valid():
            user = serializer.save()
            login(request, user)
            return redirect("dashboard")
        return render(request, "register.html", {"errors": serializer.errors})
    return render(request, "register.html", {})


@login_required
def dashboard(request):
    create_form = TaskCreateForm()
    if request.method == "POST":
        # creating a new task via modal
        if request.POST.get("create_task") is not None:
            form = TaskCreateForm(request.POST)
            if form.is_valid():
                task = form.save()
                serialized = TaskSerializer(task).data
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.group_send)("tasks", {"type": "task.changed", "event": "created", "task_id": task.pk, "payload": serialized})
                return redirect("dashboard")
            else:
                create_form = form

        # assign an existing task to a specific user (assign to other)
        elif request.POST.get("assign_to_user_id"):
            task_id = request.POST.get("task_id")
            assign_id = request.POST.get("assign_to_user_id")
            task = get_object_or_404(Task, pk=task_id)
            assignee = get_object_or_404(User, pk=assign_id)
            # transaction-safe assign
            with transaction.atomic():
                t = Task.objects.select_for_update().get(pk=task.pk)
                if t.assigned_to is None:
                    t.assigned_to = assignee
                    t.status = Task.STATUS_IN_PROGRESS
                    t.updated_at = timezone.now()
                    t.save(update_fields=["assigned_to", "status", "updated_at"])
                    TaskAudit.record(t, request.user, action="assigned")
                    serialized = TaskSerializer(t).data
                    channel_layer = get_channel_layer()
                    async_to_sync(channel_layer.group_send)("tasks", {"type": "task.changed", "event": "assigned", "task_id": t.pk, "payload": serialized})
            return redirect("dashboard")

        # legacy: pick/complete by status shortcuts
        else:
            task_id = request.POST.get("task_id")
            new_status = request.POST.get("new_status")
            task = get_object_or_404(Task, pk=task_id)
            if new_status == Task.STATUS_IN_PROGRESS:
                task.pick(request.user)
            elif new_status == Task.STATUS_DONE:
                task.complete(request.user)
            return redirect("dashboard")

    tasks_backlog = Task.objects.filter(status=Task.STATUS_BACKLOG)
    tasks_progress = Task.objects.filter(status=Task.STATUS_IN_PROGRESS)
    tasks_done = Task.objects.filter(status=Task.STATUS_DONE)
    users = User.objects.all()
    context = {"tasks_backlog": tasks_backlog, "tasks_progress": tasks_progress, "tasks_done": tasks_done, "create_form": create_form, "users": users}
    return render(request, "dashboard.html", context)


def logout_page(request):
    logout(request)
    return redirect("login")

