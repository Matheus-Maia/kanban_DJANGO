from django import forms
from django.contrib.auth import get_user_model

from .models import Task

User = get_user_model()


class TaskCreateForm(forms.ModelForm):
    assign_to = forms.ModelChoiceField(
        queryset=User.objects.all(), required=False, empty_label="-- Nenhum --"
    )

    class Meta:
        model = Task
        fields = ["title", "description", "priority"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "w-full p-2 rounded bg-[#0b0b0b] border border-[#333] text-white"}),
            "description": forms.Textarea(attrs={"class": "w-full p-2 rounded bg-[#0b0b0b] border border-[#333] text-white", "rows": 4}),
            "priority": forms.NumberInput(attrs={"class": "w-24 p-2 rounded bg-[#0b0b0b] border border-[#333] text-white", "min": 1, "max": 5}),
        }

    def save(self, commit=True):
        task = super().save(commit=False)
        assign = self.cleaned_data.get("assign_to")
        if assign:
            task.assigned_to = assign
            task.status = Task.STATUS_IN_PROGRESS
        if commit:
            task.save()
        return task
