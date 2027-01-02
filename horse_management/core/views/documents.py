"""
Document upload/management views (passport scans, insurance certs, etc.).
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from django.contrib.auth.decorators import login_required

from core.permissions import LEVEL_FULL, LEVEL_VIEW, deny, has_feature_access

from ..forms import DocumentForm
from ._popup import is_popup_request, popup_saved_response
from ._undo import undo_tag
from ..models import Document, Horse, Owner


def _attachment_target(request):
    """Resolve the horse/owner a document is being attached to from GET/POST.

    One of the two: with a horse, the owner is not read. The access check
    (``_document_feature``) is then for the record that gets the document.
    """
    horse_id = request.POST.get('horse') or request.GET.get('horse', '')
    owner_id = request.POST.get('owner') or request.GET.get('owner', '')
    horse = get_object_or_404(Horse, pk=horse_id) if str(horse_id).isdigit() else None
    owner = get_object_or_404(Owner, pk=owner_id) if not horse and str(owner_id).isdigit() else None
    return horse, owner


def _document_feature(horse, owner):
    """A horse's documents follow Horses access; an owner's, Owners access."""
    return 'horses' if horse else 'owners'


def _may_change(request, horse, owner):
    return has_feature_access(request.user, _document_feature(horse, owner), LEVEL_FULL)


def _back_to(horse, owner):
    if horse:
        return redirect('horse_detail', pk=horse.pk)
    return redirect('owner_detail', pk=owner.pk)


@login_required
def document_create(request):
    """Upload a document against a horse or an owner (?horse= / ?owner=)."""
    horse, owner = _attachment_target(request)
    if not horse and not owner:
        if not has_feature_access(request.user, 'horses', LEVEL_FULL):
            return deny(request)
        messages.error(request, "Choose a horse or an owner to attach the document to.")
        return redirect('horse_list')
    if not _may_change(request, horse, owner):
        return deny(request)

    in_popup = is_popup_request(request)

    if request.method == 'POST':
        # Seed the instance so the model's horse-or-owner clean() passes.
        document = Document(horse=horse, owner=owner, uploaded_by=request.user)
        form = DocumentForm(request.POST, request.FILES, instance=document)
        if form.is_valid():
            document = form.save()
            note = (f" {horse.name} now shows as having a passport."
                    if getattr(document, 'horse_passport_marked', False) else "")
            messages.success(
                request,
                f"{document.get_doc_type_display()} “{document.title}” uploaded.{note}"
            )
            if in_popup:
                return popup_saved_response()
            return _back_to(horse, owner)
    else:
        form = DocumentForm()

    template = 'includes/popup_form.html' if in_popup else 'documents/document_form.html'
    return render(request, template, {
        'form': form,
        'horse': horse,
        'owner': owner,
        'in_popup': in_popup,
        'popup_submit_label': 'Upload',
    })


@login_required
def document_delete(request, pk):
    """Delete a document (POST only). A soft delete with Undo, so no confirm."""
    document = get_object_or_404(Document, pk=pk)
    horse, owner = document.horse, document.owner
    if not _may_change(request, horse, owner):
        return deny(request)

    if request.method != 'POST':
        return _back_to(horse, owner)

    # Soft delete: the file stays in storage until the nightly purge, so a
    # passport scan deleted by mistake can be restored (core/softdelete.py).
    document.soft_delete(request.user)
    messages.success(
        request, f"Document “{document.title}” deleted.",
        extra_tags=undo_tag(reverse('document_restore', args=[document.pk])),
    )
    if is_popup_request(request):
        # From the owner's Documents pop-out: the sheet closes, so the
        # message with Undo shows.
        return popup_saved_response()
    return _back_to(horse, owner)


@login_required
@require_POST
def document_restore(request, pk):
    document = get_object_or_404(Document.all_objects.deleted(), pk=pk)
    if not _may_change(request, document.horse, document.owner):
        return deny(request)
    document.restore()
    messages.success(request, f"Document “{document.title}” restored.")
    return _back_to(document.horse, document.owner)


@login_required
def document_open(request, pk):
    """Open a document's file: a fresh link, made at the click.

    The pages used to hold the file's signed bucket link, which lasts
    MEDIA_S3_SIGNED_URL_TTL (15 minutes). On a page left open longer, a
    click opened an "expired" error (pre-launch review). This address
    checks access, then sends the browser to a link signed now.
    """
    document = get_object_or_404(Document, pk=pk)
    if not has_feature_access(request.user, _document_feature(document.horse, document.owner), LEVEL_VIEW):
        return deny(request)
    if not document.file:
        from django.http import Http404
        raise Http404
    response = redirect(document.file.url)
    response['Cache-Control'] = 'no-store'
    return response
