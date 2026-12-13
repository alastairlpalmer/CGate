"""The yard switcher (wave 2, step 5): a person in two yards chooses one."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .middleware import choose_yard
from .models import Membership


@login_required
@require_POST
def switch_yard(request):
    """Work in another yard of the person's: the next pages are that yard's."""
    try:
        organisation_id = int(request.POST.get('organisation') or 0)
    except (TypeError, ValueError):
        organisation_id = 0
    membership = (
        Membership.objects.select_related('organisation')
        .filter(user_id=request.user.pk, organisation_id=organisation_id)
        .first()
    )
    if membership is None:
        messages.error(request, "You are not a member of that yard.")
    else:
        choose_yard(request, membership.organisation_id)
        messages.success(request, f"You are now working in {membership.organisation.name}.")
    # The home page of the new yard: a page of the old yard may not exist there.
    return redirect('dashboard')
