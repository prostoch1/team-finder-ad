from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import User

PAGE_SIZE = 12

USER_FILTERS = (
    "owners-of-favorite-projects",
    "owners-of-participating-projects",
    "interested-in-my-projects",
    "participants-of-my-projects",
)


def register(request):
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:login")

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = LoginForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.cleaned_data["user"])

        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return HttpResponseRedirect(next_url)
        return redirect("projects:list")

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:list")


def user_detail(request, pk):
    profile_user = get_object_or_404(
        User.objects.prefetch_related(
            "owned_projects",
            "owned_projects__participants",
        ),
        pk=pk,
    )
    return render(request, "users/user-details.html", {"user": profile_user})


def participants(request):
    queryset = User.objects.order_by("-date_joined", "-id")
    active_filter = None

    requested_filter = request.GET.get("filter")
    if (
        request.user.is_authenticated
        and requested_filter in USER_FILTERS
    ):
        active_filter = requested_filter

        if active_filter == "owners-of-favorite-projects":
            queryset = queryset.filter(
                owned_projects__in=request.user.favorites.all()
            )
        elif active_filter == "owners-of-participating-projects":
            queryset = queryset.filter(
                owned_projects__participants=request.user
            )
        elif active_filter == "interested-in-my-projects":
            queryset = queryset.filter(
                favorites__in=request.user.owned_projects.all()
            )
        elif active_filter == "participants-of-my-projects":
            queryset = queryset.filter(
                participated_projects__in=request.user.owned_projects.all()
            )

        queryset = queryset.distinct()

    paginator = Paginator(queryset, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "participants": queryset,
        "page_obj": page_obj,
        "active_filter": active_filter,
        "query_prefix": f"filter={active_filter}&" if active_filter else "",
    }
    return render(request, "users/participants.html", context)


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:detail", pk=request.user.pk)

    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        update_session_auth_hash(request, request.user)
        return redirect("users:detail", pk=request.user.pk)

    return render(request, "users/change_password.html", {"form": form})
