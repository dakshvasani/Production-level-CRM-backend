from django.contrib.contenttypes.models import ContentType

from accounts.models import User
from activities.models import Note
from .models import Task, TaskStatus, TaskPriority

STATUS_LABELS = dict(TaskStatus.choices)
PRIORITY_LABELS = dict(TaskPriority.choices)


def _name(user):
    if user is None:
        return "Someone"
    return user.get_full_name() or user.username


def _date(value):
    return value.strftime("%b %d, %Y") if value else "no date"


def build_task_activity(task):
    """
    One feed for a task: what changed (from the audit history) plus the
    updates people posted, newest first.
    """
    records = list(
        task.history.select_related("history_user").order_by("history_date", "history_id")
    )
    people = User.objects.in_bulk({r.assigned_to_id for r in records if r.assigned_to_id})

    def person(user_id):
        return _name(people.get(user_id)) if user_id else "nobody"

    events = []

    def add(record, actor, text, index):
        events.append({
            "kind": "change",
            "id": f"h{record.history_id}-{index}",
            "actor": actor,
            "text": text,
            "created_at": record.history_date,
        })

    previous = None
    for record in records:
        if record.history_type == "+":
            actor = _name(record.history_user or task.created_by)
            add(record, actor, f"created this task and assigned it to {person(record.assigned_to_id)}", 0)
        elif previous is not None:
            actor = _name(record.history_user)
            changes = []
            if record.status != previous.status:
                changes.append(
                    f"changed status from {STATUS_LABELS.get(previous.status, previous.status)} "
                    f"to {STATUS_LABELS.get(record.status, record.status)}"
                )
            if record.assigned_to_id != previous.assigned_to_id:
                changes.append(
                    f"reassigned the task from {person(previous.assigned_to_id)} "
                    f"to {person(record.assigned_to_id)}"
                )
            if record.priority != previous.priority:
                changes.append(
                    f"changed priority from {PRIORITY_LABELS.get(previous.priority, previous.priority)} "
                    f"to {PRIORITY_LABELS.get(record.priority, record.priority)}"
                )
            if record.due_date != previous.due_date:
                changes.append(
                    f"changed the due date from {_date(previous.due_date)} to {_date(record.due_date)}"
                )
            if record.title != previous.title:
                changes.append("renamed the task")
            if record.description != previous.description:
                changes.append("updated the description")
            for index, text in enumerate(changes):
                add(record, actor, text, index)
        previous = record

    notes = Note.objects.filter(
        content_type=ContentType.objects.get_for_model(Task), object_id=task.pk
    ).select_related("created_by")
    for note in notes:
        events.append({
            "kind": "comment",
            "id": f"c{note.pk}",
            "actor": _name(note.created_by),
            "text": note.content,
            "created_at": note.created_at,
        })

    events.sort(key=lambda e: e["created_at"], reverse=True)
    return events
