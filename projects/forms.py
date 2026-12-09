from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Название проекта"}),
            "description": forms.Textarea(
                attrs={"rows": 6, "placeholder": "Описание проекта"}
            ),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/..."}
            ),
        }
