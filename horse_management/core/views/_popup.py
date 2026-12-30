"""Helpers for views that can render inside the shared pop-up sheet
(templates/includes/_popup_sheet.html, static/js/popup.js)."""

from django.http import HttpResponse


def is_popup_request(request):
    """True when the pop-up sheet asked for this view.

    Boosted navigations also send ``HX-Request: true``, so the target is
    the discriminator: the sheet always loads into ``#popup-body``.
    """
    htmx = getattr(request, 'htmx', None)
    return bool(htmx) and htmx.target == 'popup-body'


def popup_saved_response():
    """The answer to a successful save from the sheet: nothing to swap, and
    a trigger that closes the sheet and refreshes the page beneath it.
    Django messages queued before this show on that refresh."""
    return HttpResponse(status=204, headers={'HX-Trigger': 'popup:saved'})


class PopupFormMixin:
    """Let a CreateView/UpdateView also serve the pop-up sheet.

    Put it first in the bases. Outside the sheet nothing changes. Inside
    it (HX-Target: popup-body) the form renders through the generic
    ``includes/popup_form.html`` partial, invalid posts re-render that
    partial, and a valid save answers 204 + ``popup:saved`` instead of
    redirecting — the sheet closes and the page beneath refreshes, so
    any messages the view queued show as toasts.

    A ``?horse=<id>`` in the URL (the Quick Action deep links) turns the
    form's horse select into a hidden field: the sheet's title already
    names the horse.
    """

    popup_template_name = 'includes/popup_form.html'
    # Offer "Save & add another" on create forms: the record saves and a
    # fresh form re-renders in the sheet (a farrier day is six in a row).
    popup_add_another = True
    # A template included below the generic field grid, and the names of
    # the fields it renders itself (skipped by the grid).
    popup_extra_template = ''
    popup_deferred_fields = ()
    # A template included right after the main fields, before "More
    # details": a part that a usual record needs, and that the field grid
    # cannot draw (the vet visit's injury, which can open more boxes).
    # Its fields are in popup_deferred_fields also.
    popup_main_extra_template = ''
    # The name of a field: the template above then takes the place of that
    # field in the grid, not a place after the grid. The vet visit's injury
    # comes right after Reason, because Reason can stay empty for an injury.
    popup_main_extra_at = ''
    # One line at the top of the sheet: what the form is for, when the
    # button that opens it is too small to say (UX review C8).
    popup_intro = ''
    # A template included at the top of the sheet, for an intro that needs
    # more than text (a link to another form).
    popup_intro_template = ''
    # The fields the sheet shows first. When it is set, a new record's
    # other fields wait under "More details", with "Save & add another":
    # the usual record needs two or three answers, and a sheet of ten
    # fields hid them (docs/MOBILE_APP_PLAN.md, C8). A field that must be
    # filled in is never put there. Empty: every field shows, as before.
    popup_main_fields = ()
    # True: the sheet shows the page of the form, not the short form. For
    # a form whose page has parts that the short form cannot draw (the
    # delete card of a stay, the horse list of a charge). The sheet has no
    # link to the full page, so the sheet must have all of it.
    # PopupPageMiddleware puts the page in the sheet.
    popup_full_page = False
    # The name of one field that a template draws in place of the usual
    # box, where the field is in the grid or under "More details" (the Vet
    # box of a vaccination, with its "Add new vet").
    popup_custom_field = ''
    popup_custom_field_template = ''

    @property
    def in_sheet(self):
        """The pop-up sheet asked for this view."""
        return is_popup_request(self.request)

    @property
    def in_popup(self):
        """The sheet asked, and the answer is the short form."""
        return self.in_sheet and not self.popup_full_page

    def get_template_names(self):
        if self.in_popup:
            return [self.popup_template_name]
        return super().get_template_names()

    def get_popup_submit_label(self):
        obj = getattr(self, 'object', None)
        return 'Save changes' if obj is not None and obj.pk else 'Save'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        horse_id = self.request.GET.get('horse', '')
        context['in_popup'] = self.in_popup
        context['popup_horse_id'] = horse_id if horse_id.isdigit() else ''
        context['popup_submit_label'] = self.get_popup_submit_label()
        context['popup_add_another'] = bool(
            self.in_popup and self.popup_add_another and self._is_create()
        )
        context['popup_extra_template'] = self.popup_extra_template
        context['popup_main_extra_template'] = self.popup_main_extra_template
        context['popup_main_extra_at'] = self.popup_main_extra_at
        context['popup_custom_field'] = self.popup_custom_field
        context['popup_custom_field_template'] = self.popup_custom_field_template
        context['popup_deferred_fields'] = list(self.popup_deferred_fields)
        # The page of a form in the sheet can show the intro also.
        context['popup_intro'] = self.popup_intro if self.in_sheet else ''
        context['popup_intro_template'] = self.popup_intro_template if self.in_popup else ''
        empty = self._popup_empty_fields(context.get('form'))
        context['popup_empty_fields'] = empty
        context.update(self._popup_more(context.get('form'), empty))
        return context

    def _popup_empty_fields(self, form):
        """The boxes with nothing to choose: the sheet does not show them.

        A field says so with ``nothing_to_choose`` (the Service box, when
        the yard has no priced service of that kind). On a phone that box
        was the first thing in the sheet, and its list had "Other" only. A
        person looked for the vet in it, and the vet was not there
        (phone test, December 2026). The full page of a form has its own
        template and is not changed."""
        if not self.in_popup or form is None:
            return []
        return [
            field.name for field in form.visible_fields()
            if getattr(field.field, 'nothing_to_choose', False)
        ]

    def _popup_more(self, form, empty=()):
        """Which fields wait under "More details", and is it open."""
        nothing = {'popup_more_fields': [], 'popup_more_open': False, 'popup_more_hint': ''}
        if not (self.in_popup and self.popup_main_fields and form is not None):
            return nothing
        more = [
            field for field in form.visible_fields()
            if field.name not in self.popup_main_fields
            and field.name not in self.popup_deferred_fields
            and field.name not in empty
            and not field.field.required
        ]
        if not more:
            return nothing
        labels = [str(field.label).lower() for field in more]
        return {
            'popup_more_fields': [field.name for field in more],
            # Open when someone came to change a saved record, and when a
            # field in it has an error to show.
            'popup_more_open': not self._is_create() or any(field.errors for field in more),
            'popup_more_hint': ', '.join(labels[:4]) + (' and more' if len(labels) > 4 else ''),
        }

    def _is_create(self):
        obj = getattr(self, 'object', None)
        return obj is None or not obj.pk

    def form_valid(self, form):
        response = super().form_valid(form)
        if not self.in_sheet:
            return response
        if self.in_popup and self.popup_add_another and 'save_and_add' in self.request.POST:
            # Saved: hand back a clean form in the same sheet. The messages
            # the view queued show together on the final refresh.
            # The view makes it as it made the first form (get_form).
            self.object = None

            def empty(**kwargs):
                kwargs.pop('data', None)
                kwargs.pop('files', None)
                return self.get_form_class()(**kwargs)

            fresh = self.get_form(empty)
            return self.render_to_response(
                self.get_context_data(form=fresh, popup_saved_note='Saved. Add another below.')
            )
        return popup_saved_response()
