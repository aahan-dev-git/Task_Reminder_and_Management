import frappe
from frappe.utils import nowdate,add_days

def flag_overdue_task():
    task_status = frappe.get_all("Task",filters = {"task_status":"Open",
                                                   "due_date":["<",nowdate()]})
    for tsk in task_status:
            frappe.db.set_value("Task",tsk.name,"task_status","Overdue")
def send_due_soon_reminder():
    tomorrow = add_days(nowdate(), 1)
    tasks = frappe.get_all("Task", filters={
        "task_status": "Open",
        "due_date": tomorrow
    })
    for tsk in tasks:
        frappe.enqueue(
            "task_reminder_manager.task_reminder_manager.doctype.task.task.send_due_assignment_email",
            queue="short",
            task_name=tsk.name
        )