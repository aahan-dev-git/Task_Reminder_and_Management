# Copyright (c) 2026, Aahan Jamwal and contributors
# For license information, please see license.txt

import json
import frappe
from frappe.model.document import Document


class Task(Document):
    def validate(self):
        assign_date = frappe.utils.getdate(self.assigned_date)
        due_date = frappe.utils.getdate(self.due_date)
        today_date = frappe.utils.getdate()
        if assign_date > due_date:
            frappe.throw("Due Date cannot be before Assign Date")
        if assign_date != today_date:
            frappe.throw("invalid assign date")
        if self.has_value_changed("task_status") and self.task_status == "Overdue":
            user = frappe.session.user
            user_roles = frappe.get_roles(user)
            if "Team Manager" not in user_roles and user != "Administrator":
                frappe.throw("Only the system can mark a task as Overdue.")

    def after_insert(self):
        frappe.enqueue(
            "task_reminder_manager.task_reminder_manager.doctype.task.task.send_assignment_email",
            queue="short",
            task_name=self.name
        )


def get_task_recipients(task):
    """Collect all users who should be notified about this task —
    the primary assignee plus anyone added via multi-assign (_assign)."""
    recipients = set()
    if task.assign_to:
        recipients.add(task.assign_to)
    if task._assign:
        recipients.update(json.loads(task._assign))
    return recipients


def send_assignment_email(task_name):
    task = frappe.get_doc("Task", task_name)
    for user in get_task_recipients(task):
        first_name = frappe.db.get_value("User", user, "first_name")
        frappe.sendmail(
            recipients=[user],
            subject="New Task Assigned",
            message=f"""
                Hey {first_name}, a new task has been assigned to you.<br><br>
                Task:{task.task_name}<br><br>
                Priority:{task.priority}
                """
        )


def send_due_assignment_email(task_name):
    task = frappe.get_doc("Task", task_name)
    for user in get_task_recipients(task):
        first_name = frappe.db.get_value("User", user, "first_name")
        frappe.sendmail(
            recipients=[user],
            subject="Task Pending",
            message=f"""
                Hey {first_name}, your task is pending complete it before the deadline.<br><br>
                Task:{task.task_name}<br><br>
                Priority:{task.priority}
                """
        )


def get_permission(user):
    user_roles = frappe.get_roles(user)
    if "Team Manager" in user_roles:
        return ""
    return f"""(`tabTask`.assign_to = '{user}' OR `tabTask`.`_assign` like '%{user}%')"""


@frappe.whitelist()
def get_pending_tasks():
    return frappe.get_all("Task", or_filters=[
        {"task_status": "Open"},
        {"task_status": "Overdue"}
    ])


@frappe.whitelist()
def mark_as_done(task_name):
    frappe.db.set_value("Task", task_name, "task_status", "Completed")
    frappe.db.commit()


@frappe.whitelist()
def get_task_assignees(task_name):
    return frappe.get_all(
        "ToDo",
        filters={"reference_type": "Task", "reference_name": task_name},
        fields=["allocated_to", "status", "date", "description"]
    )