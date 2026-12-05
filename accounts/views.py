from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden

from .forms import RegistrationForm, ProfileForm
from .models import Profile, User
from levels.models import Level
from django.db.models import Count


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()

            Profile.objects.create(
                user=user,
                display_name=user.username
            )

            messages.success(
                request,
                "Your account has been created successfully!"
            )

            return redirect("login")

    else:
        form = RegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form}
    )


@login_required
def dashboard(request):
    if request.user.role == "CREATOR":
        return redirect("creator_dashboard")

    elif request.user.role == "TESTER":
        return redirect("tester_dashboard")

    elif request.user.role == "ADMIN":
        return redirect("admin_dashboard")

    return HttpResponseForbidden("Invalid account role.")


@login_required
def creator_dashboard(request):
    if request.user.role != "CREATOR":
        return HttpResponseForbidden("Access denied.")

    return render(request, "accounts/creator_dashboard.html")


@login_required
def tester_dashboard(request):
    if request.user.role != "TESTER":
        return HttpResponseForbidden("Access denied.")

    return render(request, "accounts/tester_dashboard.html")


@login_required
def admin_dashboard(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Access denied.")

    context = {
        "total_users": User.objects.count(),
        "total_levels": Level.objects.count(),
        "draft_levels": Level.objects.filter(
            status=Level.Status.DRAFT
        ).count(),
        "published_levels": Level.objects.filter(
            status=Level.Status.PUBLISHED
        ).count(),
    }

    return render(
        request,
        "accounts/admin_dashboard.html",
        context
    )

@login_required
def admin_user_list(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Access denied.")

    users = User.objects.all().order_by("-date_joined")

    return render(
        request,
        "accounts/admin_user_list.html",
        {
            "users": users,
            "current_user_id": request.user.pk,
        }
    )

@login_required
def admin_level_list(request):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Access denied.")

    levels = Level.objects.select_related("creator").order_by("-created_at")

    return render(
        request,
        "accounts/admin_level_list.html",
        {
            "levels": levels,
        }
    )

@login_required
@require_POST
def admin_unpublish_level(request, level_id):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Access denied.")

    level = get_object_or_404(Level, pk=level_id)

    if level.status == Level.Status.DRAFT:
        messages.info(request, f"{level.title} is already a draft.")
        return redirect("admin_level_list")

    level.status = Level.Status.DRAFT
    level.published_at = None
    level.save(update_fields=["status", "published_at"])

    messages.success(
        request,
        f'"{level.title}" has been unpublished successfully.'
    )

    return redirect("admin_level_list")

@login_required
@require_POST
def admin_toggle_user_status(request, user_id):
    if request.user.role != "ADMIN":
        return HttpResponseForbidden("Access denied.")

    target_user = get_object_or_404(User, pk=user_id)

    if target_user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("admin_user_list")

    if target_user.is_superuser or target_user.role == "ADMIN":
        messages.error(request, "Administrator accounts cannot be deactivated here.")
        return redirect("admin_user_list")

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])

    if target_user.is_active:
        messages.success(request, f"{target_user.username} has been reactivated.")
    else:
        messages.success(request, f"{target_user.username} has been deactivated.")

    return redirect("admin_user_list")

@login_required
def profile(request):
    user_profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={"display_name": request.user.username}
    )

    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            instance=user_profile
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Profile updated successfully!"
            )
            return redirect("profile")

    else:
        form = ProfileForm(instance=user_profile)

    return render(
        request,
        "accounts/profile.html",
        {"form": form, "profile": user_profile}
    )