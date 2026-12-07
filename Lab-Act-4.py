import math
import tkinter as tk
from tkinter import messagebox, ttk

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


# Dark blue instrument-panel theme, matched to Activity 3.
BG = "#08111f"
PANEL = "#0f1d31"
PANEL_LIGHT = "#193554"
SCREEN = "#050b14"
BORDER = "#203b5c"
BLUE = "#35a9ff"
BLUE_DIM = "#17649b"
CYAN = "#63e6ff"
GREEN = "#5ee38a"
AMBER = "#ffc857"
TEXT = "#e5f2ff"
MUTED = "#8da7c4"
FONT_TITLE = ("Segoe UI", 15, "bold")
FONT_HEADING = ("Segoe UI", 11, "bold")
FONT_NORMAL = ("Segoe UI", 10)
FONT_MONO = ("Consolas", 10, "bold")

COMPARISON_PAIRS = [(240, 220), (240, 208), (480, 240), (480, 120)]


def autotransformer_ratio(V1, V2):
	"""Return the step-down ratio and theoretical copper-saving percentage."""
	if V1 <= V2 or V2 <= 0:
		raise ValueError("A step-down autotransformer requires V1 > V2 > 0.")
	ratio = V1 / V2
	copper_saving = (1 - 1 / ratio) * 100
	return ratio, copper_saving


def autotransformer_capacity(two_winding_kva, V1, V2):
	"""Return same-copper autotransformer kVA capacity and ideal currents."""
	ratio, _ = autotransformer_ratio(V1, V2)
	capacity_kva = two_winding_kva / (1 - 1 / ratio)
	primary_current = capacity_kva * 1000 / V1
	secondary_current = capacity_kva * 1000 / V2
	return capacity_kva, primary_current, secondary_current


class TransformerLab4App(tk.Tk):
	def __init__(self):
		super().__init__()
		self.title("BSEE TRANSFORMER LABORATORY - LAB 4: AUTOTRANSFORMER")
		self.geometry("1440x900")
		self.minsize(1300, 800)
		self.configure(bg=BG)
		self.vars = {}
		self._build_styles()
		self._build_ui()
		self.calculate()

	def _build_styles(self):
		style = ttk.Style(self)
		style.theme_use("clam")
		style.configure("TLabel", background=PANEL, foreground=TEXT, font=FONT_NORMAL)
		style.configure("Muted.TLabel", background=PANEL, foreground=MUTED, font=FONT_MONO)
		style.configure("Title.TLabel", background=BG, foreground=BLUE, font=FONT_TITLE)
		style.configure("TButton", background=BLUE_DIM, foreground=TEXT, font=FONT_HEADING, padding=4, borderwidth=2)
		style.map("TButton", background=[("active", AMBER)])
		style.configure("TEntry", fieldbackground=SCREEN, foreground=BLUE, insertcolor=BLUE, bordercolor=BORDER, padding=3, font=FONT_MONO)
		style.configure("Treeview", background=SCREEN, fieldbackground=SCREEN, foreground=TEXT, rowheight=25, bordercolor=BORDER, font=FONT_MONO)
		style.configure("Treeview.Heading", background=PANEL_LIGHT, foreground=BLUE, font=FONT_MONO)

	def _build_ui(self):
		outer = ttk.Frame(self)
		outer.pack(fill="both", expand=True, padx=16, pady=12)
		header = tk.Frame(outer, bg=BG)
		header.pack(fill="x")
		tk.Label(header, text="BSEE TRANSFORMER DIAGNOSTICS", bg=BG, fg=BLUE, font=FONT_TITLE).pack(anchor="center")
		tk.Label(header, text="LAB 4, GROUP 5 - AUTOTRANSFORMER ANALYSIS & DESIGN TRADE-OFFS", bg=BG, fg=TEXT, font=FONT_MONO).pack(anchor="center", pady=(2, 4))

		heading_rule = tk.Frame(outer, bg=AMBER, height=2)
		heading_rule.pack(fill="x", pady=(5, 8))

		content = ttk.Frame(outer)
		content.pack(fill="both", expand=True)
		content.columnconfigure(0, weight=0, minsize=280)
		content.columnconfigure(1, weight=1)
		content.rowconfigure(0, weight=1)

		controls = self._section(content, "DESIGN INPUTS", 0, 0)
		controls.columnconfigure(1, weight=1)
		fields = [
			("Primary voltage V1", "240", "V"),
			("Secondary voltage V2", "208", "V"),
			("Equivalent two-winding", "10.0", "kVA"),
		]
		for row, (label, value, unit) in enumerate(fields):
			ttk.Label(controls, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=7)
			var = tk.StringVar(value=value)
			self.vars[label] = var
			ttk.Entry(controls, textvariable=var, width=12).grid(row=row, column=1, sticky="ew", padx=5, pady=7)
			ttk.Label(controls, text=unit, style="Muted.TLabel").grid(row=row, column=2, sticky="w", padx=(0, 8))

		ttk.Button(controls, text="UPDATE ANALYSIS", command=self.calculate).grid(row=3, column=0, columnspan=3, sticky="ew", padx=10, pady=(12, 5))
		ttk.Button(controls, text="LOAD 240/208 V EXAMPLE", command=self.load_example).grid(row=4, column=0, columnspan=3, sticky="ew", padx=10, pady=5)
		note = ttk.Label(
			controls,
			text="Step-down model assumes ideal voltage/current relationships. The same-copper comparison uses the specified two-winding kVA as the transformed-power rating.",
			style="Muted.TLabel",
			wraplength=245,
			justify="left",
		)
		note.grid(row=5, column=0, columnspan=3, sticky="w", padx=10, pady=(15, 8))

		right = ttk.Frame(content)
		right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
		right.columnconfigure(0, weight=1)
		right.rowconfigure(0, weight=3)
		right.rowconfigure(1, weight=2)
		right.rowconfigure(2, weight=2)

		chart_panel = self._section(right, "COPPER SAVING  /  SAME-COPPER COMPARISON", 0, 0)
		self.figure = Figure(figsize=(7, 3.5), dpi=100, facecolor=SCREEN)
		self.axes = self.figure.add_subplot(111)
		self.chart = FigureCanvasTkAgg(self.figure, master=chart_panel)
		self.chart.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)

		table_panel = self._section(right, "VOLTAGE PAIR COMPARISON", 1, 0)
		self.table = ttk.Treeview(table_panel, columns=("pair", "ratio", "saving", "capacity"), show="headings", height=5)
		for col, heading, width in (
			("pair", "V1 / V2 (V)", 150),
			("ratio", "Ratio a", 100),
			("saving", "Copper saved", 140),
			("capacity", "AT capacity (kVA)", 160),
		):
			self.table.heading(col, text=heading)
			self.table.column(col, width=width, anchor="center")
		self.table.pack(fill="both", expand=True, padx=8, pady=8)

		result_panel = self._section(right, "DESIGN READOUT & LAB INTERPRETATION", 2, 0)
		self.result_text = tk.Text(result_panel, bg=SCREEN, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="word", font=("Segoe UI", 10), height=8)
		self.result_text.pack(fill="both", expand=True, padx=8, pady=8)
		self.result_text.configure(state="disabled")

	def _section(self, parent, title, row, column):
		frame = tk.Frame(parent, bg=PANEL, bd=3, relief="raised", highlightthickness=1, highlightbackground=BORDER)
		frame.grid(row=row, column=column, sticky="nsew", pady=(0, 10))
		parent.rowconfigure(row, weight=1)
		tk.Label(frame, text=f"  {title}", bg=AMBER, fg=SCREEN, font=FONT_MONO, anchor="w").pack(fill="x")
		body = tk.Frame(frame, bg=PANEL)
		body.pack(fill="both", expand=True)
		return body

	def load_example(self):
		self.vars["Primary voltage V1"].set("240")
		self.vars["Secondary voltage V2"].set("208")
		self.vars["Equivalent two-winding"].set("10.0")
		self.calculate()

	def _read_inputs(self):
		try:
			values = {key: float(var.get()) for key, var in self.vars.items()}
		except ValueError as exc:
			raise ValueError("Every input must contain a number.") from exc
		if values["Primary voltage V1"] <= values["Secondary voltage V2"] or values["Secondary voltage V2"] <= 0:
			raise ValueError("For this step-down model, voltages must satisfy V1 > V2 > 0.")
		if values["Equivalent two-winding"] <= 0:
			raise ValueError("The equivalent two-winding rating must be greater than zero.")
		return values

	def calculate(self):
		try:
			values = self._read_inputs()
		except ValueError as error:
			messagebox.showerror("Input error", str(error))
			return

		v1 = values["Primary voltage V1"]
		v2 = values["Secondary voltage V2"]
		two_winding_kva = values["Equivalent two-winding"]
		ratio, saving = autotransformer_ratio(v1, v2)
		capacity_kva, primary_current, secondary_current = autotransformer_capacity(two_winding_kva, v1, v2)
		common_current = secondary_current - primary_current
		advantage = 1 / (1 - 1 / ratio)
		transformed_kva = capacity_kva / advantage
		conducted_kva = capacity_kva - transformed_kva

		self.axes.clear()
		self.axes.set_facecolor(SCREEN)
		ratio_max = max(4.0, ratio * 1.05, max(vin / vout for vin, vout in COMPARISON_PAIRS) * 1.05)
		ratio_plot = np.linspace(1.001, ratio_max, 300)
		self.axes.plot(ratio_plot, (1 - 1 / ratio_plot) * 100, color=CYAN, linewidth=2, label="Theoretical copper saving")
		self.axes.scatter([ratio], [saving], color=AMBER, edgecolor=SCREEN, linewidth=1, s=60, zorder=4, label=f"Selected: a = {ratio:.3f}")
		for vin, vout in COMPARISON_PAIRS:
			pair_ratio, pair_saving = autotransformer_ratio(vin, vout)
			self.axes.scatter([pair_ratio], [pair_saving], color=BLUE, s=30, zorder=3)
		self.axes.set_xlabel("Turns ratio, a = V1/V2", color=TEXT)
		self.axes.set_ylabel("Copper saving (%)", color=TEXT)
		self.axes.set_xlim(1, ratio_max)
		self.axes.set_ylim(0, 100)
		self.axes.grid(color=BORDER, alpha=0.65)
		self.axes.tick_params(colors=MUTED)
		for spine in self.axes.spines.values():
			spine.set_color(BORDER)
		self.axes.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8, prop={"family": "Consolas", "size": 8})
		self.figure.tight_layout()
		self.chart.draw_idle()

		for item in self.table.get_children():
			self.table.delete(item)
		comparison_rows = [(v1, v2, "USER INPUT"), *[(vin, vout, "REFERENCE") for vin, vout in COMPARISON_PAIRS]]
		for vin, vout, _ in comparison_rows:
			pair_ratio, pair_saving = autotransformer_ratio(vin, vout)
			pair_capacity, _, _ = autotransformer_capacity(two_winding_kva, vin, vout)
			self.table.insert("", "end", values=(f"{vin:g} / {vout:g}", f"{pair_ratio:.3f}", f"{pair_saving:.1f}%", f"{pair_capacity:.2f}"))

		output = (
			f"SELECTED DESIGN: {v1:g} V TO {v2:g} V\n"
			f"Turns ratio a = V1/V2 = {ratio:.3f}; theoretical copper saving = {saving:.1f}%.\n"
			f"For the same copper as a {two_winding_kva:.2f} kVA two-winding unit, ideal autotransformer capacity = {capacity_kva:.2f} kVA ({advantage:.2f}x).\n"
			f"At this capacity: I1 = {primary_current:.2f} A, I2 = {secondary_current:.2f} A; common-winding current = {common_current:.2f} A.\n"
			f"Power transfer is approximately {transformed_kva:.2f} kVA electromagnetically and {conducted_kva:.2f} kVA conductively.\n\n"
			f"GUIDE QUESTION INTERPRETATION\n"
			f"As a approaches 1, the voltage difference becomes small and the theoretical copper-saving fraction 1 - 1/a approaches 0. In the same-copper comparison, however, the kVA multiplier grows sharply because a larger share of the load is transferred conductively. This makes autotransformers useful for modest buck/boost duties.\n\n"
			f"An autotransformer is not suitable where galvanic isolation is required, including reducing 240 V to safety extra-low voltage such as 24 V: input and output remain electrically connected, so a fault can place hazardous voltage on the load.\n\n"
			f"A practical sustainable use is voltage adjustment on interconnected distribution feeders or industrial systems with closely matched voltage levels. Reduced winding material can lower equipment mass and resource use, provided protection, fault levels, and isolation requirements are addressed."
		)
		self.result_text.configure(state="normal")
		self.result_text.delete("1.0", tk.END)
		self.result_text.insert("1.0", output)
		self.result_text.configure(state="disabled")


if __name__ == "__main__":
	app = TransformerLab4App()
	app.mainloop()
