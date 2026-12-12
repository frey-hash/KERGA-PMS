"""Opt-in native Tk integration tests with temporary storage and dialog stubs."""

import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(os.environ.get("CAREPOINT_RUN_GUI_TESTS") == "1", "requires a desktop display")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        from main import Application

        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.directory = Path(sandbox.name)
        self.app = Application(self.directory / "carepoint.db")
        self.addCleanup(self._close)
        self.password = secrets.token_urlsafe(18)
        self.desk_password = secrets.token_urlsafe(18)
        self.info = self._mock("tkinter.messagebox.showinfo")
        self.warning = self._mock("tkinter.messagebox.showwarning")
        self.error = self._mock("tkinter.messagebox.showerror")
        self.confirm = self._mock("tkinter.messagebox.askyesno", return_value=False)
        self.app.update()

    def _close(self):
        for timer in self.app.tk.splitlist(self.app.tk.call("after", "info")):
            self.app.after_cancel(timer)
        self.app.destroy()

    def _mock(self, target, **options):
        patcher = patch(target, **options)
        self.addCleanup(patcher.stop)
        return patcher.start()

    @staticmethod
    def _set(field, value):
        field.delete(0, "end")
        field.insert(0, value)

    def sign_in(self, username, password):
        screen = self.app.screen
        self._set(screen.username, username)
        self._set(screen.password, password)
        self.app.focus_force()
        screen.password.focus_set()
        self.app.update()
        screen.password._entry.event_generate("<Return>")
        self.app.update()

    def setup_admin(self):
        setup = self.app.screen
        self.assertTrue(setup.setup)
        self._set(setup.full_name, "Demo Administrator")
        self._set(setup.username, "owner")
        self._set(setup.password, self.password)
        self._set(setup.confirmation, self.password)
        setup.show_password.select()
        setup._toggle_password()
        self.assertEqual(setup.password.cget("show"), "")
        setup.submit.invoke()
        self.app.update()
        self.assertFalse(self.app.screen.setup)
        self.sign_in("owner", self.password)
        self.assertIn("User Accounts", self.app.navigation)

    def register(self, page, identifier, name, gender="Female"):
        form = page.form
        for key, value in {"patient_id": identifier, "age": "29", "full_name": name,
                           "phone": "0912345678", "address": "Bole, Addis Ababa"}.items():
            self._set(form.fields[key], value)
        form.fields["gender"].set(gender)
        form.save_button.invoke()
        self.app.update()

    def test_administrator_patient_workflow_and_reports(self):
        self.setup_admin()
        self.app.navigate("Manage Patients")
        self.app.update()
        page = self.app.page
        page.form.save_button.invoke()
        self.warning.assert_called()
        self.register(page, "CP-001", "Selam Daba")
        self.register(page, "CP-002", "Robel Girma", "Male")
        self.register(page, "CP-003", "Amara Tesfaye")
        tree = page.records.tree
        self.assertEqual(len(tree.get_children()), 3)
        self.assertEqual(page.form.fields["patient_id"].get(), "")

        self._set(page.records.search, "missing")
        page.records.refresh(notify=True)
        self.assertEqual(len(tree.get_children()), 0)
        self.assertEqual(self.info.call_args.args[0], "No matching patients")
        page.records.show_all()
        page.records.gender.set("Male")
        page.records._apply_filter("Male")
        self.assertEqual(tree.get_children(), ("CP-002",))
        page.records.select_all()
        self.assertEqual(tree.selection(), ("CP-002",))
        page.records.clear_selection()
        self.assertEqual(tree.selection(), ())
        page.records.show_all()

        tree.selection_set("CP-001")
        page.edit_selected()
        self.assertEqual(page.form.fields["patient_id"].cget("state"), "readonly")
        self._set(page.form.fields["age"], "36")
        tree.selection_set("CP-001", "CP-003")
        page.form.save_button.invoke()
        self.assertEqual(self.app.patients.get("CP-001")["age"], 29)
        tree.selection_set("CP-001")
        page.form.save_button.invoke()
        self.assertEqual(self.app.patients.get("CP-001")["age"], 36)

        tree.selection_set("CP-001")
        page.delete_selected()
        self.assertIn("Selam Daba (CP-001)", self.confirm.call_args.args[1])
        self.assertEqual(len(tree.get_children()), 3)
        tree.selection_set("CP-001", "CP-003")
        self.confirm.return_value = True
        page.delete_selected()
        self.assertIn("2 selected patient records", self.confirm.call_args.args[1])
        self.assertEqual(tree.get_children(), ("CP-002",))

        self.app.navigate("Dashboard")
        self.app.update()
        self.assertEqual(self.app.page.recent_table.tree.item(
            self.app.page.recent_table.tree.get_children()[0], "values"
        )[0], "CP-002")
        self.app.navigate("Reports")
        self.app.update()
        reports = self.app.page
        target = self.directory / "records.csv"
        self._mock("tkinter.filedialog.asksaveasfilename", return_value=str(target))
        reports.export()
        self.assertIn("CP-002", target.read_text(encoding="utf-8-sig"))
        self.assertNotIn("CP-001", target.read_text(encoding="utf-8-sig"))

    def test_staff_management_permissions_navigation_and_resize(self):
        from customtkinter import CTkButton

        self.setup_admin()
        self.app.geometry("1020x625")
        for destination in self.app.navigation:
            self.app.navigate(destination)
            self.app.update()
            page = self.app.page
            self.assertLessEqual(page.winfo_rootx() + page.winfo_width(),
                                 self.app.winfo_rootx() + self.app.winfo_width())
            self.assertLessEqual(page.winfo_rooty() + page.winfo_height(),
                                 self.app.winfo_rooty() + self.app.winfo_height())
            if destination == "Dashboard":
                self.assertGreaterEqual(page.recent_table.tree.winfo_height(), 120)
            if destination == "Reports":
                self.assertGreaterEqual(page.daily_table.tree.winfo_height(), 120)

        staff_page = self.app.page
        for field, value in ((staff_page.full_name, "Demo Receptionist"), (staff_page.username, "frontdesk"),
                             (staff_page.password, self.desk_password), (staff_page.confirmation, self.desk_password)):
            self._set(field, value)
        staff_page.primary.invoke()
        self.app.update()
        staff_id = str(self.app.auth.list_users("frontdesk")[0].user_id)
        staff_page.table.tree.selection_set(staff_id)
        self.app.update()
        self.assertEqual(staff_page.username.get(), "frontdesk")
        self._set(staff_page.full_name, "Updated Receptionist")
        staff_page.primary.invoke()
        self.assertEqual(self.app.auth.list_users("frontdesk")[0].full_name, "Updated Receptionist")

        self.app.logout()
        self.app.update()
        self.assertIsNone(self.app.user)
        self.assertFalse(self.app.screen.setup)
        self.sign_in("frontdesk", self.desk_password)
        self.assertNotIn("User Accounts", self.app.navigation)
        self.app.navigate("User Accounts")
        self.error.assert_called()
        self.app.navigate("Manage Patients")
        self.app.update()
        page = self.app.page
        visible_labels = [
            widget.cget("text") for row in page.records.winfo_children() for widget in row.winfo_children()
            if isinstance(widget, CTkButton)
        ]
        self.assertNotIn("Delete selected", visible_labels)
        self.register(page, "CP-R", "Receptionist Demo")
        self.assertEqual(page.records.tree.get_children(), ("CP-R",))
        self.app.navigate("Reports")
        self.app.update()
        self.assertTrue(self.app.page.daily_table.tree.get_children())
