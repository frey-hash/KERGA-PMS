"""Opt-in native Tk integration tests with temporary storage and dialog stubs."""

import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(os.environ.get("KERGA_RUN_GUI_TESTS") == "1", "requires a desktop display")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        from main import Application

        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.directory = Path(sandbox.name)
        self._mock("auth.PASSWORD_ITERATIONS", new=1000)
        self.app = Application(self.directory / "kerga.db", splash=False)
        self.addCleanup(self._close)
        self.password = secrets.token_urlsafe(18)
        self.desk_password = secrets.token_urlsafe(18)
        self.info = self._mock("tkinter.messagebox.showinfo")
        self.warning = self._mock("tkinter.messagebox.showwarning")
        self.error = self._mock("tkinter.messagebox.showerror")
        self.confirm = self._mock("records.confirm", return_value=False)
        self.app.update()

    def _close(self):
        for timer in self.app.tk.splitlist(self.app.tk.call("after", "info")):
            self.app.tk.call("after", "cancel", timer)
        self.app.destroy()
        self.assertEqual(self.app.failures, [])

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
        setup.submit.invoke()
        self.app.update()
        self.assertFalse(self.app.screen.setup)
        self.sign_in("owner", self.password)
        self.assertIn("staff", self.app.navigation)

    def register(self, name, gender="Female", number="0912345678"):
        self.app.navigate("register")
        form = self.app.page
        for key, value in {
            "dob": "1994-04-12",
            "name": name,
            "phone": number,
            "address": "Bole, Addis Ababa",
        }.items():
            self._set(form.fields[key], value)
        form.fields["gender"].set(gender)
        form.save_button.invoke()
        self.app.update()
        self.assertEqual(form.error.cget("text"), "")

    def test_setup_and_login_artwork_resizes_with_window(self):
        from auth_artwork import clinic_photo

        self.assertGreaterEqual(clinic_photo().height, 1536)
        for geometry in ("1020x625", "1366x768"):
            self.app.geometry(geometry)
            self.app.update()
            self.app.after(120, self.app.quit)
            self.app.mainloop()
            screen = self.app.screen
            photo = screen.background.cget("image").cget("light_image")
            self.assertEqual(photo.size, (screen.winfo_width(), screen.winfo_height()))
            self.assertGreaterEqual(screen.form.winfo_y(), 0)
            self.assertLess(screen.form.winfo_y() + screen.form.winfo_height(), screen.winfo_height())
            self.assertLess(screen.form.winfo_x() + screen.form.winfo_width(), screen.winfo_width())
            if screen.setup:
                self.app.create_admin("Demo Administrator", "owner", self.password, self.password)
        self.assertFalse(self.app.screen.setup)

    def test_text_size_across_pages_and_restart(self):
        from tkinter import ttk

        from main import Application

        self.setup_admin()
        self.app.geometry("1020x625")
        self.app.navigate("settings")
        self.assertEqual(self.app.page.text_size.get(), "Standard")
        for choice, expected in (("Compact", 14), ("Standard", 16), ("Large", 18)):
            self.app.page.text_size.cget("command")(choice)
            self.app.update()
            self.assertEqual(self.app.page.text_size.get(), choice)
            self.assertEqual(self.app.navigation["patients"].cget("font").cget("size"), expected)
            self.assertIn(
                str(-round(expected * self.app._get_window_scaling())),
                ttk.Style(self.app).lookup("Treeview", "font"),
            )
        self.app.navigate("register")
        self.assertEqual(self.app.page.fields["name"].cget("font").cget("size"), 18)
        self.app.navigate("dashboard")
        self.app.update()
        fig = self.app.page.chart.graph.figure
        labels = [label for label in fig.texts if "%" in label.get_text()]
        self.assertEqual(len(labels), 2)
        for caption in labels:
            self.assertLessEqual(caption.get_window_extent().x1, fig.bbox.width)
        self.app.logout()
        self._close()
        self.app = Application(self.directory / "kerga.db", splash=False)
        self.app.update()
        self.assertFalse(self.app.screen.setup)
        self.assertEqual(self.app.screen.username.cget("font").cget("size"), 18)
        self.sign_in("owner", self.password)
        self.app.navigate("settings")
        self.assertEqual(self.app.page.text_size.get(), "Large")

    def test_administrator_patient_workflow_and_reports(self):
        self.setup_admin()
        self.app.navigate("register")
        self.app.page.save_button.invoke()
        self.assertIn("required", self.app.page.error.cget("text"))
        self.register("Selam Daba")
        self.register("Robel Girma", "Male", "0912345679")
        self.register("Amara Tesfaye", number="0912345670")
        self.app.navigate("patients")
        page = self.app.page
        tree = page.tree
        self.assertEqual(len(tree.get_children()), 3)
        self._set(page.search, "missing")
        page.filter()
        self.assertEqual(len(tree.get_children()), 0)
        self.assertEqual(page.gridview.empty.cget("text"), "No matching records")
        page.show_all()
        page.gender.set("Male")
        page.filter()
        page.select_all()
        self.assertEqual(page.gridview.one()["id"], "KRG-000002")
        page.clear_selection()
        self.assertFalse(tree.selection())
        page.show_all()
        tree.selection_set("2")
        dialog = page.edit()
        self.app.update()
        self._set(dialog.form.fields["dob"], "2001-12-01")
        dialog.form.save_button.invoke()
        self.app.update()
        self.assertEqual(self.app.patients.get("KRG-000001")["dob"], "2001-12-01")
        tree.selection_set("2")
        page.delete()
        self.assertIn("Selam Daba (KRG-000001)", self.confirm.call_args.args[2])
        self.assertEqual(len(tree.get_children()), 3)
        tree.selection_set("2", "0")
        self.confirm.return_value = True
        page.delete()
        self.assertIn("2 selected records", self.confirm.call_args.args[2])
        self.assertEqual(len(tree.get_children()), 1)
        self.app.navigate("dashboard")
        self.assertEqual(self.app.page.recent_table.data[0]["patient_id"], "KRG-000002")
        self.app.navigate("reports")
        target = self.directory / "report.csv"
        self._mock("tkinter.filedialog.asksaveasfilename", return_value=str(target))
        self.app.page.export()
        self.assertIn("KRG-000002", target.read_text(encoding="utf-8-sig"))
        self.assertNotIn("KRG-000001", target.read_text(encoding="utf-8-sig"))

    def test_staff_management_permissions_navigation_and_resize(self):
        from auth import AccessDenied

        self.setup_admin()
        for geometry in ("1020x625", "1366x768"):
            self.app.geometry(geometry)
            for destination in self.app.navigation:
                self.app.navigate(destination)
                self.app.update()
                page = self.app.page
                self.assertLessEqual(
                    page.winfo_rootx() + page.winfo_width(),
                    self.app.winfo_rootx() + self.app.winfo_width(),
                    destination,
                )
                self.assertLessEqual(
                    page.winfo_rooty() + page.winfo_height(),
                    self.app.winfo_rooty() + self.app.winfo_height(),
                    destination,
                )
                if destination == "dashboard":
                    self.assertGreaterEqual(page.recent_table.tree.winfo_height(), 120)
                if destination == "reports":
                    self.assertGreaterEqual(page.daily_table.tree.winfo_height(), 120)
        self.app.navigate("staff")
        win = self.app.page.add()
        self.app.update()
        for k, value in zip(
            win.fields, ("Demo Receptionist", "frontdesk", self.desk_password, self.desk_password)
        ):
            self._set(win.fields[k], value)
        win.primary.invoke()
        self.app.update()
        self.assertEqual(self.app.auth.list_users("frontdesk")[0].username, "frontdesk")
        self.app.page.tree.selection_set("1")
        win = self.app.page.edit()
        self._set(win.fields["name"], "Updated Receptionist")
        win.primary.invoke()
        self.assertEqual(self.app.auth.list_users("frontdesk")[0].full_name, "Updated Receptionist")
        self.app.logout()
        self.app.update()
        self.assertIsNone(self.app.user)
        self.assertFalse(self.app.screen.setup)
        self.sign_in("frontdesk", self.desk_password)
        for dest in ("staff", "medical", "logs"):
            self.assertNotIn(dest, self.app.navigation)
            self.assertRaises(AccessDenied, self.app.navigate, dest)
        self.register("Receptionist Demo")
        self.app.navigate("reports")
        self.assertTrue(self.app.page.daily_table.tree.get_children())

    def test_details_tabs_and_booking(self):
        from datetime import date, timedelta

        from registration import edit_dialog

        self.setup_admin()
        self.register("ሰላም አበበ")
        self.app.navigate("doctors")
        doctor = self.app.page.add()
        self.app.update()
        for k, v in dict(name="Saron Kebede", specialty="Pediatrics", phone="0919123456").items():
            self._set(doctor.form.fields[k], v)
        doctor.form.save_button.invoke()
        self.app.update()
        self.app.navigate("patients")
        self.app.page.tree.selection_set("0")
        details = self.app.page.view()
        self.app.update()
        self.assertEqual(details.record["name"], "ሰላም አበበ")
        self.assertTrue(details.tabs.tab("Medical History"))
        details.close()
        self.app.navigate("appointments")
        booking = edit_dialog(self.app, self.app, "appointments", patient_id="KRG-000001")
        self.app.update()
        self.assertEqual(booking.form.links["patient_id"], "KRG-000001")
        booking.form.links["doctor_id"] = "DOC-000001"
        self._set(booking.form.fields["date"], str(date.today() + timedelta(days=1)))
        booking.form.save_button.invoke()
        self.app.update()
        self.assertEqual(self.app.page.gridview.data[0]["doctor"], "Saron Kebede")
        self.app.navigate("patients")
        self.app.page.tree.selection_set("0")
        details = self.app.page.view()
        details.tabs.set("Appointments")
        self.app.update()
        self.assertEqual(len(details.tabs.tab("Appointments").gridview.data), 1)
        details.close()

    def test_duplicate_cancellation_and_override(self):
        import customtkinter as c

        self.setup_admin()
        self.register("Selam Daba")

        def find(root, text):
            for item in root.winfo_children():
                if isinstance(item, c.CTkButton) and item.cget("text") == text:
                    return item
                result = find(item, text)
                if result:
                    return result

        def click(text):
            win = self.app.grab_current()
            if win and find(win, text):
                find(win, text).invoke()
            else:
                self.app.after(50, lambda: click(text))

        self.app.after(150, lambda: click("Cancel Registration"))
        self.register("Another Name")
        form = self.app.page
        self.assertEqual(form.fields["name"].get(), "Another Name")
        self.assertEqual(len(self.app.clinic.rows("patients")), 1)
        self.app.after(150, lambda: click("Confirm Different Patient and Continue"))
        form.save_button.invoke()
        self.app.update()
        self.assertEqual(len(self.app.clinic.rows("patients")), 2)
        self.assertIn("Duplicate override", self.app.clinic.rows("logs")[0]["action"])

    def test_theme_lock_and_sidebar(self):
        self.setup_admin()
        self.app.collapse()
        self.app.update()
        self.app.collapse()
        self.app.navigate("settings")
        self.app.theme("Dark")
        self.app.update()
        self.app.navigate("patients")
        self.app.lock()
        self.app.update()
        self.assertIsNone(self.app.user)
        self.assertEqual(self.app.screen.locked, "owner")
        self.app.sign_in("other", self.password)
        self.assertEqual(self.app.user.username, "owner")
        self.assertNotIn(self.password, self.app.pref_file.read_text())

    def test_calendar_searchable_selectors_and_billing(self):
        from datetime import date

        import customtkinter as c

        from registration import choose
        from ui import Grid, calendar_picker

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        self.setup_admin()
        self.register("Selam Daba")
        self.register("Second Name", number="0711111111")
        self.app.navigate("register")
        form = self.app.page
        calendar_picker(form, form.fields["dob"])
        self.app.update()
        picker = self.app.grab_current()
        today = next(
            w for w in descendants(picker) if isinstance(w, c.CTkButton) and w.cget("text") == "Today"
        )
        today.invoke()
        self.app.update()
        self.assertEqual(form.fields["dob"].get(), str(date.today()))
        self.assertIn("0 years", form.fields["age"].cget("text"))
        selection = []
        choose(form, self.app.clinic, "patients", selection.append)
        self.app.update()
        dialog = self.app.grab_current()
        text = next(w for w in descendants(dialog) if isinstance(w, c.CTkEntry))
        self._set(text, "Selam")
        text._entry.focus_force()
        self.app.update()
        text._entry.event_generate("<KeyRelease-a>")
        self.app.update()
        grid = next(w for w in descendants(dialog) if isinstance(w, Grid))
        self.assertEqual(len(grid.data), 1)
        grid.tree.selection_set("0")
        select = next(
            w
            for w in descendants(dialog)
            if isinstance(w, c.CTkButton) and w.cget("text") == "Select patient"
        )
        select.invoke()
        self.assertEqual(selection[0]["id"], "KRG-000001")
        self.app.navigate("bills")
        win = self.app.page.add()
        self.app.update()
        win.form.links["patient_id"] = selection[0]["id"]
        for k, value in dict(total="35.09", paid="10", service="Consultation").items():
            self._set(win.form.fields[k], value)
        win.form.save_button.invoke()
        self.app.update()
        self.assertEqual(self.app.page.gridview.data[0]["balance"], "25.09")
