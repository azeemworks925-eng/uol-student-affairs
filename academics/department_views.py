"""
Departments for the Super Admin (DEC-348): staff sign in as <name>@<code>.uol.edu.pk for an
active department. A 404 for other roles. Changes are POST-only and go through
academics.services; nothing is deleted and a code never changes.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.people_views import apply_service_error
from accounts.permissions import super_admin_or_404

from . import services
from .forms import DepartmentForm
from .models import Department


def _page(request, *, bound=None, status=200):
    """`bound` is (department pk or "new", form): that dialog reopens with its errors."""
    rows = []
    for department in Department.objects.all():
        form = DepartmentForm(editing=True, prefix=f"dept-{department.pk}", initial={"name": department.name})
        is_open = bool(bound and bound[0] == department.pk)
        if is_open:
            form = bound[1]
        rows.append({"department": department, "staff": services.active_staff_count(department),
                     "form": form, "open": is_open})
    add_open = bool(bound and bound[0] == "new")
    return render(request, "academics/departments.html", {
        "rows": rows,
        "active_total": sum(1 for row in rows if row["department"].is_active),
        "add_form": bound[1] if add_open else DepartmentForm(prefix="new"),
        "add_open": add_open,
    }, status=status)


@super_admin_or_404
def departments(request):
    return _page(request)


@super_admin_or_404
@require_POST
def department_add(request):
    form = DepartmentForm(request.POST, prefix="new")
    if form.is_valid():
        try:
            department = services.create_department(form.cleaned_data["code"], form.cleaned_data["name"])
        except ValidationError as error:
            apply_service_error(form, error)
        else:
            messages.success(request, f"{department.name} was added. Staff sign in as name@{department.email_domain}.")
            return redirect("super_admin_departments")
    return _page(request, bound=("new", form), status=400)


@super_admin_or_404
@require_POST
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentForm(request.POST, editing=True, prefix=f"dept-{pk}")
    if form.is_valid():
        try:
            services.rename_department(department, form.cleaned_data["name"])
        except ValidationError as error:
            apply_service_error(form, error)
        else:
            messages.success(request, f"{department.name} was saved.")
            return redirect("super_admin_departments")
    return _page(request, bound=(pk, form), status=400)


@super_admin_or_404
@require_POST
def department_active(request, pk):
    department = get_object_or_404(Department, pk=pk)
    wanted = request.POST.get("active") == "1"
    if wanted == department.is_active:
        messages.info(request, f"{department.name} is already {'active' if wanted else 'inactive'}.")
        return redirect("super_admin_departments")
    try:
        services.set_department_active(department, wanted)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, f"{department.name} was {'activated' if wanted else 'deactivated'}.")
    return redirect("super_admin_departments")
