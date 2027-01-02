"""Settings → Recently Deleted: soft-deleted rows, with Restore.

Each section shows only to users with full access to its area, the same
access the delete needed (core/softdelete.py).
"""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from ..permissions import LEVEL_FULL, documents_for, has_feature_access
from core.templatetags.ui_extras import gbp


@login_required
def recently_deleted(request):
    from billing.models import ExtraCharge, YardCost

    from ..models import Document, HorsePhoto

    sections = []
    if has_feature_access(request.user, 'charges', LEVEL_FULL):
        sections.append({
            'title': 'Charges',
            'restore_url': 'charge_restore',
            'rows': [
                (c, f"{c.horse.name}: {c.description or c.get_charge_type_display()}, {gbp(c.amount)} ({c.date:%d %b %Y})")
                for c in ExtraCharge.all_objects.deleted().select_related('horse', 'deleted_by').order_by('-deleted_at')
            ],
        })
    if has_feature_access(request.user, 'costs', LEVEL_FULL):
        sections.append({
            'title': 'Yard costs',
            'restore_url': 'yard_cost_restore',
            'rows': [
                (c, f"{c.description}, {gbp(c.amount)} ({c.date:%d %b %Y})")
                for c in YardCost.all_objects.deleted().select_related('deleted_by').order_by('-deleted_at')
            ],
        })
    if has_feature_access(request.user, 'horses', LEVEL_FULL):
        sections.append({
            'title': 'Documents',
            'restore_url': 'document_restore',
            'rows': [
                (d, f"{d.title} ({d.get_doc_type_display()}, {d.horse or d.owner})")
                for d in documents_for(request.user, Document.all_objects.deleted(), LEVEL_FULL)
                .select_related('horse', 'owner', 'deleted_by').order_by('-deleted_at')
            ],
        })
        sections.append({
            'title': 'Photos',
            'restore_url': 'horse_photo_restore',
            'rows': [
                (p, f"{p.get_category_display()} photo of {p.horse.name} ({p.uploaded_at:%d %b %Y})")
                for p in HorsePhoto.all_objects.deleted().select_related('horse', 'deleted_by').order_by('-deleted_at')
            ],
        })
    return render(request, 'settings/recently_deleted.html', {
        'sections': sections,
        'retention_days': settings.SOFT_DELETE_RETENTION_DAYS,
    })
