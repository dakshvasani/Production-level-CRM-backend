from accounts.models import Role


def can_edit_task_details(user, task):
    """
    Who may change a task's title, description, due date, priority or
    assignee, or delete it: admins, the person who created it, and the
    assignee's manager. Everyone else who can see the task (normally the
    assignee) may change its status and post updates.
    """
    if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
        return True
    if task.created_by_id == user.id:
        return True
    assignee = task.assigned_to
    return bool(assignee and assignee.manager_id == user.id)
