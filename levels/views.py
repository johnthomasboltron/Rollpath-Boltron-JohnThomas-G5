from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import Level, LevelElement
from .forms import (
    LevelForm,
    LevelElementForm,
    LevelElementMoveForm,
    LevelElementResizeForm,
)


def creator_required(user):
    return getattr(user, "role", None) == "CREATOR" or user.is_superuser


@login_required
def level_list(request):
    if not creator_required(request.user):
        raise PermissionDenied

    levels = Level.objects.filter(
        creator=request.user
    ).order_by("-created_at")

    return render(request, "levels/level_list.html", {
        "levels": levels
    })


@login_required
def published_level_list(request):
    if getattr(request.user, "role", None) != "TESTER":
        raise PermissionDenied

    levels = Level.objects.filter(
        status=Level.Status.PUBLISHED
    ).select_related("creator").order_by("-published_at")

    return render(request, "levels/published_level_list.html", {
        "levels": levels
    })

@login_required
def published_level_detail(request, pk):
    if getattr(request.user, "role", None) != "TESTER":
        raise PermissionDenied

    level = get_object_or_404(
        Level,
        pk=pk,
        status=Level.Status.PUBLISHED
    )

    return render(
        request,
        "levels/published_level_detail.html",
        {"level": level}
    )

@login_required
def play_level(request, pk):
    if getattr(request.user, "role", None) != "TESTER":
        raise PermissionDenied

    level = get_object_or_404(
        Level,
        pk=pk,
        status=Level.Status.PUBLISHED
    )

    elements = list(
        level.elements.select_related(
            "element_type"
        ).order_by("pos_y", "pos_x")
    )
    element_counts = {}

    for element in elements:
        element_type = element.element_type.name.title()

        element_counts[element_type] = (
            element_counts.get(element_type, 0) + 1
        )

        element.display_name = (
            f"{element_type} {element_counts[element_type]}"
        )

    board_rows = []

    for y in range(level.grid_height):
        row = []

        for x in range(level.grid_width):
            placed_element = next(
                (
                    element for element in elements
                    if element.pos_x <= x < element.pos_x + element.width
                    and element.pos_y <= y < element.pos_y + element.height
                ),
                None
            )

            row.append(placed_element)

        board_rows.append(row)

    return render(
        request,
        "levels/play_level.html",
        {
            "level": level,
            "elements": elements,
            "board_rows": board_rows,
        }
    )
    
@login_required
def level_create(request):
    if not creator_required(request.user):
        raise PermissionDenied

    if request.method == "POST":
        form = LevelForm(request.POST, creator=request.user)

        if form.is_valid():
            level = form.save(commit=False)
            level.creator = request.user
            level.save()

            messages.success(request, "Level created successfully!")
            return redirect("level_detail", pk=level.pk)

    else:
        form = LevelForm(creator=request.user)

    return render(request, "levels/level_form.html", {
        "form": form,
        "page_title": "Create Level"
    })

@login_required
def level_update(request, pk):
    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    if request.method == "POST":
        form = LevelForm(
            request.POST,
            instance=level,
            creator=request.user
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Level updated successfully!")
            return redirect("level_detail", pk=level.pk)

    else:
        form = LevelForm(instance=level, creator=request.user)

    return render(request, "levels/level_form.html", {
        "form": form,
        "page_title": "Edit Level"
    })


@login_required
def level_delete(request, pk):
    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    if request.method == "POST":
        level.delete()
        messages.success(request, "Level deleted successfully!")
        return redirect("level_list")

    return render(request, "levels/level_confirm_delete.html", {
        "level": level
    })


@login_required
def level_publish(request, pk):
    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    if request.method == "POST":

        has_start = level.elements.filter(
            element_type__name="START"
        ).exists()

        has_goal = level.elements.filter(
            element_type__name="GOAL"
        ).exists()

        if not has_start:
            messages.error(
                request,
                "Your level must have a START element before publishing."
            )
            return redirect("level_detail", pk=level.pk)

        if not has_goal:
            messages.error(
                request,
                "Your level must have a GOAL element before publishing."
            )
            return redirect("level_detail", pk=level.pk)

        level.status = Level.Status.PUBLISHED
        level.published_at = timezone.now()
        level.save(update_fields=["status", "published_at"])

        messages.success(request, "Level published successfully!")

    return redirect("level_detail", pk=level.pk)

@login_required
def level_detail(request, pk):
    if not creator_required(request.user):
        raise PermissionDenied

    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    return render(request, "levels/level_detail.html", {
        "level": level
    })

@login_required
def level_editor(request, pk):
    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    if request.method == "POST":
        form = LevelElementForm(request.POST, level=level)

        if form.is_valid():
            element = form.save(commit=False)
            element.level = level
            element.save()

            messages.success(request, "Element added successfully!")
            return redirect("level_editor", pk=level.pk)

    else:
        form = LevelElementForm(level=level)

    elements = list(
        level.elements.select_related(
            "element_type"
        ).order_by("pos_y", "pos_x")
    )

    element_counts = {}

    for element in elements:
        element_type = element.element_type.name.title()

        element_counts[element_type] = (
            element_counts.get(element_type, 0) + 1
        )

        element.display_name = (
            f"{element_type} {element_counts[element_type]}"
        )

    board_rows = []

    for y in range(level.grid_height):
        row = []

        for x in range(level.grid_width):
            placed_element = next(
                (
                    element for element in elements
                    if element.pos_x <= x < element.pos_x + element.width
                    and element.pos_y <= y < element.pos_y + element.height
                ),
                None
            )

            row.append(placed_element)

        board_rows.append(row)

    return render(request, "levels/level_editor.html", {
        "level": level,
        "form": form,
        "elements": elements,
        "board_rows": board_rows,
    })

@login_required
def level_element_delete(request, pk, element_pk):
    if request.method != "POST":
        raise PermissionDenied

    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    element = get_object_or_404(
        LevelElement,
        pk=element_pk,
        level=level
    )

    element.delete()

    messages.success(request, "Element removed successfully!")
    return redirect("level_editor", pk=level.pk)

@login_required
def level_element_move(request, pk, element_pk):
    if request.method != "POST":
        raise PermissionDenied

    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    element = get_object_or_404(
        LevelElement,
        pk=element_pk,
        level=level
    )

    form = LevelElementMoveForm(
        request.POST,
        instance=element,
        level=level
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Element moved successfully!")
    else:
        messages.error(request, "Could not move element. Check its coordinates.")
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, error)

    return redirect("level_editor", pk=level.pk)

@login_required
def level_element_resize(request, pk, element_pk):
    if request.method != "POST":
        raise PermissionDenied

    level = get_object_or_404(Level, pk=pk)

    if level.creator != request.user and not request.user.is_superuser:
        raise PermissionDenied

    if not creator_required(request.user):
        raise PermissionDenied

    element = get_object_or_404(
        LevelElement,
        pk=element_pk,
        level=level
    )

    form = LevelElementResizeForm(
        request.POST,
        instance=element,
        level=level
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Element resized successfully!")
    else:
        messages.error(request, "Could not resize element.")
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, error)

    return redirect("level_editor", pk=level.pk)