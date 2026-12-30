"""A vaccination that the vet gives at a vet visit
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.11).

A vaccination is a task that the vet does. Before, the visit and the
vaccination were two records with no link, typed in two forms. Now the
vet visit form has "The vet vaccinated the horse": each vaccination that
is ticked becomes a vaccination record in the same save, joined to the
visit (``Vaccination.vet_visit``), and the visit shows them.

The vaccination record is the same record as before: it is in the
vaccination lists, it has its next due date, and the reminders read it.
It is made with no cost, because the cost of the visit is on the visit.
"""

from dataclasses import dataclass, field

from .models import Vaccination, VaccinationType


def types_to_give():
    """The vaccines a person can tick on the vet visit form."""
    return VaccinationType.objects.filter(is_active=True).order_by('name')


@dataclass
class Given:
    made: list = field(default_factory=list)        # new vaccination records
    joined: list = field(default_factory=list)      # recorded before for that day, now joined to the visit
    elsewhere: list = field(default_factory=list)   # recorded for that day in another visit: left alone

    def messages(self):
        """One sentence for each thing that happened, for the person."""
        said = []
        if self.made:
            names = ', '.join(name_with_due(vaccination) for vaccination in self.made)
            said.append(f"Vaccination{'s' if len(self.made) != 1 else ''} recorded: {names}.")
        if self.joined:
            names = ', '.join(vaccination.vaccination_type.name for vaccination in self.joined)
            said.append(f"{names}: recorded before for this day, and now joined to the visit.")
        if self.elsewhere:
            names = ', '.join(vaccination.vaccination_type.name for vaccination in self.elsewhere)
            said.append(f"{names}: recorded for this day in another vet visit. Nothing changed.")
        return said


def name_with_due(vaccination):
    """The name for the message after a save: "Tetanus (next due 30 Dec 2028)"."""
    due = vaccination.next_due_date
    return f"{vaccination.vaccination_type.name} (next due {due.day} {due:%b %Y})" if due else vaccination.vaccination_type.name


def give(visit, types, stage=''):
    """Record each of ``types`` as a vaccination of the visit's horse, on
    the date of the visit, by the vet of the visit. Call it in the
    transaction that saves the visit. ``stage`` is the dose of the course
    (``Vaccination.CourseStage``): it sets the next due date.

    A vaccination of the same type that is recorded for that day is not
    made a second time: it is joined to the visit. So a person who
    recorded the vaccination first, and then the visit, gets one record.
    """
    result = Given()
    for vaccination_type in types:
        same_day = (
            Vaccination.objects.select_related('vaccination_type')
            .filter(horse_id=visit.horse_id, vaccination_type=vaccination_type, date_given=visit.date)
            .order_by('pk').first()
        )
        if same_day is None:
            # Vaccination.save() works out the next due date from the type.
            result.made.append(Vaccination.objects.create(
                horse_id=visit.horse_id, vaccination_type=vaccination_type, date_given=visit.date,
                vet=visit.vet, vet_visit=visit, course_stage=stage or '',
            ))
        elif same_day.vet_visit_id is None:
            # update(), not save(): nothing of the vaccination changes but its visit.
            Vaccination.objects.filter(pk=same_day.pk).update(vet_visit=visit)
            result.joined.append(same_day)
        elif same_day.vet_visit_id != visit.pk:
            result.elsewhere.append(same_day)
    return result


def of_visit(visit):
    """The vaccinations of a visit, for its form and its rows."""
    return list(visit.vaccinations.select_related('vaccination_type').order_by('pk')) if visit.pk else []


def when_the_visit_changed(visit, changed):
    """A saved visit with vaccinations got another horse or another date.
    Returns the sentences to tell the person.

    Another horse: the vaccinations are of the first horse, so they leave
    the visit. Another date: each vaccination keeps its own date, because
    the next due date and the reminders come from it; the person changes
    it on the vaccination if it is wrong.
    """
    count = visit.vaccinations.count()
    if not count:
        return []
    plural = 's' if count != 1 else ''
    if 'horse' in changed:
        visit.vaccinations.update(vet_visit=None)
        return [f"This visit had {count} vaccination{plural} of the first horse. They are not joined to the visit now."]
    if 'date' in changed:
        return [f"The {count} vaccination{plural} of this visit keep their date. Edit each vaccination if its date is wrong."]
    return []
