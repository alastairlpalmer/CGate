"""The Staff pages (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1).

Feature ``staff``: View shows names, jobs, phones and certificate state.
Full also shows the emergency contacts, the notes and the certificate
copies, and can add and change staff.
"""

from django.contrib import messages
from django.db import transaction
from django.db.models import Max, Prefetch
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.functional import cached_property
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.permissions import LEVEL_FULL, LEVEL_VIEW, FeatureAccessMixin, feature_required, has_feature_access
from core.views._popup import PopupFormMixin, is_popup_request, popup_saved_response

from . import certificates as certs
from . import gdpr
from .forms import CertificateForm, StaffMemberForm
from .models import Certificate, StaffMember


def _can_add_rider(user):
    from training.access import training_on

    return training_on() and has_feature_access(user, 'training', LEVEL_FULL)


class StaffListView(FeatureAccessMixin, ListView):
    feature = 'staff'
    access_level = LEVEL_VIEW
    template_name = 'staff/staff_list.html'
    context_object_name = 'people'

    @property
    def showing_leavers(self):
        return self.request.GET.get('left') == '1'

    @property
    def certificates_due(self):
        return self.request.GET.get('certificates') == 'due'

    def get_queryset(self):
        people = StaffMember.objects.leavers() if self.showing_leavers else StaffMember.objects.current()
        people = people.select_related('user').prefetch_related(
            Prefetch('certificates', queryset=Certificate.objects.order_by('pk')),
        )
        today = timezone.localdate()
        rows = []
        for person in people.order_by('name'):
            person.certificate_state = certs.worst_state(person.certificates.all(), today)
            person.certificates_to_renew = []
            for cert in certs.latest(list(person.certificates.all())):
                cert.current_state = cert.state(today)
                if cert.current_state in ('expired', 'due'):
                    person.certificates_to_renew.append(cert)
            if self.certificates_due and not person.certificates_to_renew:
                continue
            rows.append(person)
        return rows

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['showing_leavers'] = self.showing_leavers
        context['certificates_due'] = self.certificates_due
        context['leaver_count'] = 0 if self.showing_leavers else StaffMember.objects.leavers().count()
        context['any_sites'] = any(person.sites for person in context['people'])
        return context


class StaffDetailView(FeatureAccessMixin, DetailView):
    feature = 'staff'
    access_level = LEVEL_VIEW
    model = StaffMember
    template_name = 'staff/staff_detail.html'
    context_object_name = 'person'

    def get_queryset(self):
        return StaffMember.objects.select_related('user')

    def get_context_data(self, **kwargs):
        from training.access import training_on

        context = super().get_context_data(**kwargs)
        person = self.object
        today = timezone.localdate()
        all_certificates = list(person.certificates.order_by('kind', 'title', '-expiry_date', '-pk'))
        newest = set(id(cert) for cert in certs.latest(all_certificates))
        for cert in all_certificates:
            cert.current_state = cert.state(today)
            cert.is_replaced = id(cert) not in newest
        context['certificates'] = all_certificates
        context['can_edit'] = has_feature_access(self.request.user, 'staff', LEVEL_FULL)
        rider = None
        if training_on() and has_feature_access(self.request.user, 'training', LEVEL_VIEW):
            rider = getattr(person, 'rider', None)
        context['rider'] = rider
        if person.user_id:
            from organisations.roles import role_in_yard
            role = role_in_yard(person.user)
            context['login_role'] = role.name if role else 'No role'
        # Hours and pay (S2): only with Staff hours and pay.
        context['show_hours'] = has_feature_access(self.request.user, 'staff_hours', LEVEL_VIEW)
        if context['show_hours']:
            from .hours_views import person_hours_context
            context.update(person_hours_context(self.request.user, person))
        return context


class _StaffFormMixin(PopupFormMixin, FeatureAccessMixin):
    feature = 'staff'
    model = StaffMember
    form_class = StaffMemberForm
    template_name = 'staff/staff_form.html'
    popup_add_another = False
    popup_main_fields = ('name', 'job_title', 'phone', 'emergency_name', 'emergency_phone', 'also_rider')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['can_add_rider'] = _can_add_rider(self.request.user)
        return kwargs

    def get_success_url(self):
        return reverse('staff_detail', args=[self.object.pk])


class StaffCreateView(_StaffFormMixin, CreateView):
    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            if form.cleaned_data.get('also_rider'):
                from training.models import Rider

                position = (Rider.objects.aggregate(top=Max('position'))['top'] or 0) + 1
                Rider.objects.create(
                    name=self.object.name, user=self.object.user, staff=self.object, position=position,
                )
        messages.success(self.request, f"{self.object.name} added to Staff.")
        return response


class StaffUpdateView(_StaffFormMixin, UpdateView):
    def form_valid(self, form):
        response = super().form_valid(form)
        if self.object.is_active:
            messages.success(self.request, f"{self.object.name}: saved.")
        else:
            messages.success(
                self.request,
                f"{self.object.name} is now a leaver. The emergency contact was deleted.",
            )
        return response


@feature_required('staff', LEVEL_FULL)
def staff_delete(request, pk):
    """Delete a person, their certificates and the copies of them, and
    their history (staff/gdpr.py). Asks first."""
    person = get_object_or_404(StaffMember, pk=pk)
    if request.method == 'POST':
        name = person.name
        gdpr.delete_staff_member(person)
        messages.success(request, f"{name} deleted, with their certificates.")
        return redirect('staff_list')
    return render(request, 'staff/staff_confirm_delete.html', {'person': person})


@feature_required('staff', LEVEL_FULL)
def staff_export(request, pk):
    """Everything held about one person, as a ZIP (a subject access request).

    The ZIP holds their hours, days off and payments. It must be complete,
    so a user who may not see those gets no ZIP rather than one with parts
    left out (the same rule as ``owner_data_export``).
    """
    person = get_object_or_404(StaffMember, pk=pk)
    if not has_feature_access(request.user, 'staff_hours', LEVEL_VIEW):
        messages.error(
            request,
            "The data download includes hours, days off and payments, so it needs "
            "access to Staff hours and pay. Ask an Administrator to download it.",
        )
        return redirect('staff_detail', pk=person.pk)
    response = HttpResponse(gdpr.export_staff_member(person), content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="staff-{person.pk}.zip"'
    response['Cache-Control'] = 'no-store'
    return response


class _CertificateFormMixin(PopupFormMixin, FeatureAccessMixin):
    feature = 'staff'
    model = Certificate
    form_class = CertificateForm
    template_name = 'staff/certificate_form.html'
    popup_add_another = False

    def get_success_url(self):
        return reverse('staff_detail', args=[self.object.staff_id])


class CertificateCreateView(_CertificateFormMixin, CreateView):
    @cached_property
    def person(self):
        return get_object_or_404(StaffMember, pk=self.kwargs['staff_pk'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['person'] = self.person
        return context

    def form_valid(self, form):
        form.instance.staff = self.person
        response = super().form_valid(form)
        messages.success(self.request, f"{self.object.label} added for {self.person.name}.")
        return response


class CertificateUpdateView(_CertificateFormMixin, UpdateView):
    def get_queryset(self):
        return Certificate.objects.select_related('staff')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['person'] = self.object.staff
        return context

    def form_valid(self, form):
        old_file = None
        if 'file' in form.changed_data and form.initial.get('file'):
            old_file = form.initial['file']
        response = super().form_valid(form)
        if old_file and old_file.name != (self.object.file.name if self.object.file else None):
            old_file.storage.delete(old_file.name)
        messages.success(self.request, f"{self.object.label}: saved.")
        return response


@require_POST
@feature_required('staff', LEVEL_FULL)
def certificate_delete(request, pk):
    cert = get_object_or_404(Certificate.objects.select_related('staff'), pk=pk)
    person, label = cert.staff, cert.label
    gdpr.delete_certificate(cert)
    messages.success(request, f"{label} deleted for {person.name}.")
    if is_popup_request(request):
        return popup_saved_response()
    return redirect('staff_detail', pk=person.pk)


@feature_required('staff', LEVEL_FULL)
def certificate_open(request, pk):
    """Open the copy of a certificate: a link signed now (as
    core.views.documents.document_open)."""
    cert = get_object_or_404(Certificate, pk=pk)
    if not cert.file:
        raise Http404
    response = redirect(cert.file.url)
    response['Cache-Control'] = 'no-store'
    return response
