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
        from . import support

        support.end(request, why='Support changed to their own yard.')
        choose_yard(request, membership.organisation_id)
        messages.success(request, f"You are now working in {membership.organisation.name}.")
    # The home page of the new yard: a page of the old yard may not exist there.
    return redirect('dashboard')


# ── Support login (organisations/support.py) ─────────────────────────────────

def _support_staff_only(request):
    from django.http import Http404

    from . import support

    if not support.can_give_support(request.user):
        raise Http404  # a yard's people do not learn that the page exists


@login_required
def support_page(request):
    """EquiTab staff: the yards, and a form to open one for support."""
    from django.shortcuts import render

    from . import support
    from .models import Organisation

    _support_staff_only(request)
    # ?yard=<id>: from a yard's page in the Django admin (its overview).
    try:
        chosen = int(request.GET.get('yard') or 0)
    except (TypeError, ValueError):
        chosen = 0
    return render(request, 'organisations/support.html', {
        'yards': Organisation.objects.order_by('name'),
        'chosen': chosen,
        'max_minutes': support.MAX_MINUTES,
        'min_reason': support.MIN_REASON_LENGTH,
        'support': support.active(request),
    })


@login_required
@require_POST
def support_start(request):
    from django.shortcuts import get_object_or_404

    from . import support
    from .models import Organisation

    _support_staff_only(request)
    organisation = get_object_or_404(Organisation, pk=request.POST.get('organisation') or 0)
    try:
        support.start(
            request, organisation, request.POST.get('reason', ''),
            request.POST.get('minutes') or support.MAX_MINUTES,
        )
    except ValueError as error:
        messages.error(request, str(error))
        return redirect('support_page')
    messages.success(request, f"Support login: you are in {organisation.name}. The yard can see this in its audit log.")
    return redirect('dashboard')


@login_required
@require_POST
def support_end(request):
    from . import support

    if support.end(request):
        messages.success(request, "Support login closed.")
    return redirect('support_page' if support.can_give_support(request.user) else 'dashboard')
