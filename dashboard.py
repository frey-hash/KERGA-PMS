"""Live registration metrics, recent records and a Matplotlib distribution."""

import customtkinter as c

from ui import CARD, INK, LINE, MUTED, Grid, button, color, frame, icon, label, pixels


def chart(parent, values, names, bar=False):
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator

    if hasattr(parent, "graph"):
        parent.graph.get_tk_widget().destroy()
        parent.graph.figure.clear()
    fig = Figure(figsize=(2, 1.6), dpi=100, facecolor=color(CARD))
    total = sum(values)
    unit = pixels(12) * parent._get_widget_scaling() * 72 / fig.dpi
    if bar:
        ax = fig.add_axes([0.11, 0.17, 0.85, 0.74], facecolor=color(CARD))
        ax.set_axisbelow(True)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.grid(axis="y", color=color(LINE))
        bars = ax.bar(names, values, width=0.58, color=["#0D9488"] * 5 + ["#91ADBC"])
        ax.set_ylim(0, max(1, max(values) * 1.25))
        ax.bar_label(bars, padding=4, color=color(INK), fontsize=unit)
        ax.tick_params(length=0, labelsize=unit * 0.88, pad=9, colors=color(MUTED))
        for side in ax.spines.values():
            side.set_visible(False)
    else:
        ax = fig.add_axes([0.015, 0.04, 0.58, 0.93])
        colors = ["#209FE4", "#F45E97", "#16B59E"]
        ax.pie(
            values if total else [1],
            startangle=90,
            counterclock=False,
            colors=colors if total else [color(LINE)],
            wedgeprops={"width": 0.28, "edgecolor": color(CARD)},
        )
        ax.text(0, 0.08, f"{total:,}", ha="center", fontsize=unit * 1.55, weight="bold", color=color(INK))
        ax.text(0, -0.20, "Patients", ha="center", fontsize=unit, color=color(MUTED))
        visible = [i for i, v in enumerate(values) if v or i < 2]
        legend = [
            (
                fig.text(0, 0, "●", fontsize=unit, va="center", color=colors[i]),
                fig.text(0, 0, "", fontsize=unit, va="center", color=color(INK)),
            )
            for i in visible
        ]

        def layout_legend(event):
            # Stack each percentage under its label in narrow windows.
            em = unit * fig.dpi / 72
            narrow = event.width < 26 * em
            step = max(0.16, (2.85 if narrow else 1.65) * em / event.height)
            for pos, (i, (dot, caption)) in enumerate(zip(visible, legend)):
                y = 0.5 + ((len(visible) - 1) / 2 - pos) * step
                dot.set_position((0.57, y))
                caption.set_position((0.57 + 1.25 * em / event.width, y))
                separator = "\n" if narrow else "  "
                caption.set_text(f"{names[i]}{separator}{values[i] / (total or 1):.1%}")

    parent.graph = FigureCanvasTkAgg(fig, master=parent)
    if not bar:
        parent.graph.mpl_connect("resize_event", layout_legend)
    parent.graph.get_tk_widget().grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 13))
    parent.graph.draw()


class DashboardPage(c.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.stats = frame(self)
        self.stats.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.stats.grid_columnconfigure((0, 1, 2), weight=1, uniform="metric")
        self.numbers = {}
        data = [
            ("total", "Registered Patients", "users", "#E0F7F3", "#C7F3EA"),
            ("today", "Registered Today", "calendar-days", "#E6F5FF", "#D1EDFF"),
            ("active", "Active Patients", "heart-pulse", "#E8FAF0", "#D2F8DE"),
            ("male", "Male Patients", "mars", "#EAF2FF", "#D4ECFF"),
            ("female", "Female Patients", "venus", "#FEEDF4", "#FFE0EE"),
            ("inactive", "Inactive Patients", "user-round-x", "#EAF1F5", "#DCE9F0"),
        ]
        for i, (key, name, ico, bg, tile) in enumerate(data):
            box = frame(self.stats, (bg, "#143444"), 15, 1)
            box.grid(
                row=i // 3,
                column=i % 3,
                sticky="nsew",
                padx=(0 if i % 3 == 0 else 6, 0 if i % 3 == 2 else 6),
                pady=(0, 12),
            )
            symbol = label(
                box,
                "",
                fg_color=(tile, "#0D2635"),
                corner_radius=16,
                image=icon(ico, "stat", 32),
                anchor="center",
                width=56,
                height=56,
            )
            symbol.grid(row=0, column=0, rowspan=2, padx=(13, 10), pady=17)
            caption = label(box, name, 13, True, INK, justify="left", wraplength=160)
            caption.grid(row=0, column=1, sticky="sw", pady=(13, 0))

            def fit_caption(event, target=caption):
                available = max(115, int(event.width / self._get_widget_scaling()) - 92)
                if target.cget("wraplength") != available:
                    target.configure(wraplength=available)

            box.bind("<Configure>", fit_caption)
            self.numbers[key] = label(box, "0", 27, True, INK, height=36)
            self.numbers[key].grid(row=1, column=1, sticky="nw", pady=(0, 13))
        lower = frame(self)
        lower.grid(row=1, column=0, sticky="nsew")
        lower.grid_columnconfigure(0, weight=62, uniform="column")
        lower.grid_columnconfigure(1, weight=38, uniform="column")
        lower.grid_rowconfigure(0, weight=1)
        recent = frame(lower, CARD, 15, 1)
        self.chart = frame(lower, CARD, 15, 1)
        for i, box in enumerate((recent, self.chart)):
            box.grid(row=0, column=i, sticky="nsew", padx=(0, 7) if not i else (7, 0))
            box.grid_columnconfigure(0, weight=1)
            box.grid_rowconfigure(1, weight=1)
            head = frame(box)
            head.grid(row=0, column=0, sticky="ew", padx=15, pady=(13, 10))
            head.grid_columnconfigure(0, weight=1)
            label(
                head,
                "  Patient Distribution" if i else "  Recent Registrations",
                15,
                True,
                INK,
                image=icon("chart-pie" if i else "clipboard-list", "accent", 20),
                compound="left",
            ).grid(row=0, column=0, sticky="w")
            if not i:
                button(
                    head,
                    "View all",
                    lambda: app.navigate("patients"),
                    "arrow-right",
                    "quiet",
                    size=12,
                    compound="right",
                    height=31,
                ).grid(row=0, column=1)
        cols = [
            ("patient_id", "Patient ID", 108),
            ("full_name", "Full name", 134),
            ("age", "Age", 56),
            ("gender", "Gender", 79),
            ("status", "Status", 84),
            ("registered_date", "Date", 103),
        ]

        def view():
            from patient_page import details

            details(self, app, self.recent_table.one()["patient_id"])

        self.recent_table = Grid(recent, cols, view, 4, True)
        self.recent_table.grid(row=1, column=0, padx=10, pady=(0, 11), sticky="nsew")
        self.refresh()

    def refresh(self):
        stats, rows = self.app.patients.dashboard()
        for k, widget in self.numbers.items():
            widget.configure(text=f"{stats[k]:,}")
        self.recent_table.fill(rows, "No patients registered yet")
        chart(self.chart, [stats[k] for k in ("male", "female", "other")], ["Male", "Female", "Other"])
