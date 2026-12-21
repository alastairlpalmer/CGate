from django import forms

from .models import ContactMessage, NewsletterSignup

# A field's edge needs 3:1 against white: sage is 5.1:1 (sand was 1.3:1).
# A field with an error has a red edge (error-red, 5.4:1), kept while it
# has focus. marketing.input.css reads this file, so Tailwind builds these.
# On a phone a field is 2.5 rem padding high (44 px with its text), for a
# short Contact page; still a full finger's height.
_FIELD = ('block w-full rounded-lg border bg-white px-4 py-2.5 text-base text-charcoal sm:py-3 '
          'focus:outline-none focus:ring-2 focus:ring-forest')
INPUT = f'{_FIELD} border-sage focus:border-forest'
INPUT_INVALID = f'{_FIELD} border-error-red'

# The fields in the order the page shows them (contact.html), for the error summary.
PAGE_ORDER = ('name', 'email', 'phone', 'horses', 'message', 'found_via')


class ContactForm(forms.ModelForm):
    # A field people never see. A bot that fills every field fills this one.
    website = forms.CharField(required=False, label='Leave this empty')
    # "plan=pro" from a plan's button on Pricing (with "horses=22" if a
    # link gives it). The price is worked out again from it
    # (content.quote_from_spec), never trusted.
    quote_spec = forms.CharField(required=False, max_length=200, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        # A short form (decision of 9 December 2026): the topic comes from the
        # link (a tier's button, ?topic=), not from a question.
        fields = ['topic', 'name', 'email', 'phone', 'horses', 'message', 'found_via']
        labels = {'name': 'Your name', 'email': 'Email', 'phone': 'Phone (optional)',
                  'horses': 'Number of horses (optional)', 'message': 'Message (optional)',
                  'found_via': 'How did you find EquiTab? (optional)'}
        widgets = {
            'topic': forms.HiddenInput,
            'message': forms.Textarea(attrs={'rows': 3}),
            'horses': forms.NumberInput(attrs={'min': 1, 'inputmode': 'numeric'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'phone': forms.TextInput(attrs={'autocomplete': 'tel', 'inputmode': 'tel'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name in ('topic', 'quote_spec'):
                continue
            field.widget.attrs.setdefault('class', INPUT)
        self.fields['website'].widget.attrs.update({'tabindex': '-1', 'autocomplete': 'off'})
        self.fields['horses'].validators.append(_max_horses)
        self.fields['name'].error_messages['required'] = 'Enter your name.'
        self.fields['email'].error_messages.update({
            'required': 'Enter your email address.', 'invalid': 'Enter an email address like name@example.com.',
        })
        self.fields['horses'].error_messages['invalid'] = 'Enter a whole number.'
        self.fields['found_via'].choices = [('', 'Choose one')] + list(ContactMessage.FoundVia.choices)
        self.fields['topic'].required = False

    def clean_topic(self):
        return self.cleaned_data.get('topic') or ContactMessage.Topic.DEMO

    def full_clean(self):
        super().full_clean()
        _mark_invalid(self)

    def is_bot(self):
        return bool(self.data.get('website'))

    def error_links(self):
        """(id, message) for each field with an error, in page order: the summary at the top links to each."""
        names = sorted((name for name in self.errors if name in PAGE_ORDER), key=PAGE_ORDER.index)
        return [(_field_id(self[name]), ' '.join(self.errors[name])) for name in names]


def _max_horses(value):
    from .content import MAX_HORSES

    if value is not None and value > MAX_HORSES:
        raise forms.ValidationError(f'Enter a number of horses up to {MAX_HORSES:,}.')


def _field_id(bound):
    """The id of the field's input; for radio buttons, the first one."""
    return bound.id_for_label or f'{bound.auto_id}_0'


def _mark_invalid(form):
    """Tie each error to its field for screen readers (the ids are in _field.html), and give it a red edge."""
    for name in form.errors:
        if name in form.fields:
            attrs = form.fields[name].widget.attrs
            attrs['aria-invalid'] = 'true'
            attrs['aria-describedby'] = f'{form[name].auto_id}-error'
            if attrs.get('class') == INPUT:
                attrs['class'] = INPUT_INVALID



class NewsletterForm(forms.Form):
    """The newsletter form on Home: one email address (your request of 18 December 2026)."""

    email = forms.EmailField(max_length=254, error_messages={
        'required': 'Enter your email address.', 'invalid': 'Enter an email address like name@example.com.',
    }, widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    # A field people never see. A bot that fills every field fills this one.
    website = forms.CharField(required=False)

    def is_bot(self):
        return bool(self.data.get('website'))

    def save(self):
        """Keep the address. An address that is already on the list stays as it is, and is subscribed again."""
        email = self.cleaned_data['email'].strip().lower()
        signup, created = NewsletterSignup.objects.get_or_create(email=email)
        if not created and signup.unsubscribed_at:
            signup.unsubscribed_at = None
            signup.save(update_fields=['unsubscribed_at'])
        return signup
