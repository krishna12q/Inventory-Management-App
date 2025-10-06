import tkinter as tk
from tkinter import ttk, messagebox
import firebase_admin
from firebase_admin import credentials, firestore
import hashlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ---------------------------------------------------
# Firebase Initialization
# ---------------------------------------------------
cred = credentials.Certificate("serviceAccountKey.json")  # JSON key file from Firebase Console
firebase_admin.initialize_app(cred)
db = firestore.client()

# ---------------------------------------------------
# Global Variables
# ---------------------------------------------------
uname = None  # Username
pword = None  # Password
emal = None   # Email
comp = None   # Company


def normalize_key(s: str) -> str:
    """Normalize string to safe Firestore key (lowercase, underscores)."""
    return s.strip().lower().replace(" ", "_") if s else ""


# ---------------------------------------------------
# Main App Controller
# ---------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Invomote")
        self.geometry("1200x800")

        # Container
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (LoginScreen, DashboardScreen, InventoryScreen, SalesScreen, ReportsScreen):
            name = F.__name__
            frame = F(container, self)
            self.frames[name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginScreen")

    def show_frame(self, name):
        frame = self.frames[name]
        # Call refresh when screen is shown (frame should handle comp==None safely)
        if hasattr(frame, "refresh"):
            try:
                frame.refresh()
            except Exception as e:
                # avoid crashing on refresh — show useful message during development
                print(f"[refresh error] {name}: {e}")
        frame.tkraise()


# ---------------------------------------------------
# Login Screen
# ---------------------------------------------------
class LoginScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        tk.Label(self, text="Login / Signup", font=("Courier", 36)).pack(pady=20)

        tk.Label(self, text="Username").pack(pady=5)
        self.entry_username = tk.Entry(self, width=40)
        self.entry_username.pack(pady=5)

        tk.Label(self, text="Company").pack(pady=5)
        self.entry_company = tk.Entry(self, width=40)
        self.entry_company.pack(pady=5)

        tk.Label(self, text="Email").pack(pady=5)
        self.entry_email = tk.Entry(self, width=40)
        self.entry_email.pack(pady=5)

        tk.Label(self, text="Password").pack(pady=5)
        self.entry_password = tk.Entry(self, width=40, show="*")
        self.entry_password.pack(pady=5)

        button_frame = tk.Frame(self)
        button_frame.pack(pady=15)
        tk.Button(button_frame, text="Log In", width=15, command=self.login).grid(row=0, column=0, padx=10)
        tk.Button(button_frame, text="Sign Up", width=15, command=self.signup).grid(row=0, column=1, padx=10)

    def login(self):
        global uname, comp
        username = self.entry_username.get().strip()
        password = self.entry_password.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "All fields are required")
            return

        hashed_input = hashlib.sha256(password.encode()).hexdigest()
        try:
            doc_ref = db.collection("users").document(username)
            doc = doc_ref.get()
            if not doc.exists:
                messagebox.showerror("Error", "User not found")
                return

            user_data = doc.to_dict()
            if user_data.get("hashP") == hashed_input:
                uname = username
                comp = user_data.get("company")
                # successful login → show dashboard
                self.controller.show_frame("DashboardScreen")
            else:
                messagebox.showerror("Error", "Invalid password")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def signup(self):
        global uname, emal, pword, comp
        uname = self.entry_username.get().strip()
        emal = self.entry_email.get().strip()
        pword = self.entry_password.get().strip()
        comp = self.entry_company.get().strip()

        if not uname or not emal or not pword or not comp:
            messagebox.showerror("Error", "All fields required")
            return

        hashed_password = hashlib.sha256(pword.encode()).hexdigest()
        try:
            db.collection("users").document(uname).set({
                "name": uname,
                "email": emal,
                "role": "staff",
                "hashP": hashed_password,
                "company": comp
            })
            messagebox.showinfo("Success", "User created successfully!")
        except Exception as e:
            messagebox.showerror("Error", str(e))


# ---------------------------------------------------
# Dashboard Screen
# ---------------------------------------------------
class DashboardScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.grid_rowconfigure(0, weight=1)

        navbar = tk.Frame(self, bd=2, relief="solid")
        navbar.grid(row=0, column=0, sticky="ns")

        tk.Button(navbar, text="Inventory", width=20, height=2,
                  command=lambda: controller.show_frame("InventoryScreen")).pack(pady=10)
        tk.Button(navbar, text="Sales", width=20, height=2,
                  command=lambda: controller.show_frame("SalesScreen")).pack(pady=10)
        tk.Button(navbar, text="Reports", width=20, height=2,
                  command=lambda: controller.show_frame("ReportsScreen")).pack(pady=10)
        tk.Button(navbar, text="Logout", width=20, height=2,
                  command=self.logout).pack(pady=10)

        tk.Label(self, text="Welcome to the Dashboard", font=("Courier", 32)).grid(row=0, column=1, padx=50)

    def logout(self):
        global uname, comp
        uname = None
        comp = None
        self.controller.show_frame("LoginScreen")

    def refresh(self):
        # no-op; shown for consistency (called when frame is raised)
        pass


# ---------------------------------------------------
# Inventory Screen
# ---------------------------------------------------
class InventoryScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        header = tk.Frame(self)
        header.pack(fill="x", pady=5)
        tk.Label(header, text="Inventory Management", font=("Courier", 28)).pack(side="left", padx=20)
        tk.Button(header, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardScreen")).pack(side="right", padx=20)

        # --- Treeview Table ---
        self.tree = ttk.Treeview(self, columns=("Item", "Quantity"), show="headings", height=15)
        self.tree.heading("Item", text="Item Name")
        self.tree.heading("Quantity", text="Quantity")
        self.tree.pack(pady=10, fill="both", expand=True)

        form = tk.Frame(self)
        form.pack(pady=10)
        tk.Label(form, text="Item").grid(row=0, column=0, padx=5, pady=5)
        self.entry_name = tk.Entry(form)
        self.entry_name.grid(row=0, column=1, padx=5, pady=5)
        tk.Label(form, text="Quantity").grid(row=1, column=0, padx=5, pady=5)
        self.entry_qty = tk.Entry(form)
        self.entry_qty.grid(row=1, column=1, padx=5, pady=5)

        tk.Button(form, text="Update/Add", command=self.update_item).grid(row=2, column=0, pady=10)
        tk.Button(form, text="Delete", command=self.delete_item).grid(row=2, column=1, pady=10)

        tk.Button(self, text="Refresh", command=self.refresh).pack(pady=5)

    def refresh(self):
        # refresh inventory list from Firestore. If no company selected, just clear.
        self.tree.delete(*self.tree.get_children())
        if not comp:
            return
        try:
            doc_ref = db.collection("inventory").document(normalize_key(comp))
            doc = doc_ref.get()
            if doc.exists:
                for item, qty in doc.to_dict().items():
                    # display numeric qty if possible
                    try:
                        display_qty = int(qty)
                    except Exception:
                        display_qty = qty
                    self.tree.insert("", "end", values=(item, display_qty))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def update_item(self):
        name = self.entry_name.get().strip()
        qty = self.entry_qty.get().strip()
        if not name or not qty:
            messagebox.showerror("Error", "Both fields required")
            return
        if not comp:
            messagebox.showerror("Error", "No company selected (login first)")
            return
        try:
            db.collection("inventory").document(normalize_key(comp)).set({name: int(qty)}, merge=True)
            self.refresh()
        except ValueError:
            messagebox.showerror("Error", "Quantity must be a number")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_item(self):
        name = self.entry_name.get().strip()
        if not name:
            messagebox.showerror("Error", "Name required")
            return
        if not comp:
            messagebox.showerror("Error", "No company selected (login first)")
            return
        try:
            db.collection("inventory").document(normalize_key(comp)).update({name: firestore.DELETE_FIELD})
            self.refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))


# ---------------------------------------------------
# Sales Screen
# ---------------------------------------------------
class SalesScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        title_frame = tk.Frame(self)
        title_frame.pack(fill="x", pady=5)
        tk.Label(title_frame, text="Sales Entry", font=("Courier", 28)).pack(side="left", padx=20)
        tk.Button(title_frame, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardScreen")).pack(side="right", padx=20)

        form = tk.Frame(self)
        form.pack(pady=20)

        tk.Label(form, text="Product").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.entry_product = tk.Entry(form, width=30)
        self.entry_product.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(form, text="Quantity Sold").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.entry_qty = tk.Entry(form, width=30)
        self.entry_qty.grid(row=1, column=1, padx=5, pady=5)

        tk.Label(form, text="Price per Unit").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.entry_price = tk.Entry(form, width=30)
        self.entry_price.grid(row=2, column=1, padx=5, pady=5)

        tk.Button(self, text="Submit Sale", command=self.submit_sale).pack(pady=10)

    def refresh(self):
        # no dynamic UI elements to refresh here, but required by controller
        pass

    def submit_sale(self):
        product = self.entry_product.get().strip()
        qty = self.entry_qty.get().strip()
        price = self.entry_price.get().strip()

        if not product or not qty or not price:
            messagebox.showerror("Error", "All fields required")
            return

        if not comp:
            messagebox.showerror("Error", "No company selected (login first)")
            return

        try:
            qty = int(qty)
            price = float(price)

            # 1) Record sale in sales collection (include company field)
            db.collection("sales").add({
                "company": comp,
                "product": product,
                "quantity": qty,
                "price": price
            })

            # 2) Update inventory atomically: read document, compute new value, update
            inv_ref = db.collection("inventory").document(normalize_key(comp))
            inv_doc = inv_ref.get()
            if inv_doc.exists:
                inv = inv_doc.to_dict()
                current_qty = int(inv.get(product, 0))
                if current_qty < qty:
                    messagebox.showerror("Error", f"Not enough stock. Available: {current_qty}")
                    return
                new_qty = max(0, current_qty - qty)
                inv_ref.update({product: new_qty})
            else:
                messagebox.showerror("Error", "Inventory document not found for company")
                return

            messagebox.showinfo("Success", "Sale recorded and inventory updated")
        except ValueError:
            messagebox.showerror("Error", "Quantity must be integer and price numeric")
        except Exception as e:
            messagebox.showerror("Error", str(e))


# ---------------------------------------------------
# Reports Screen
# ---------------------------------------------------
class ReportsScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        header = tk.Frame(self)
        header.pack(fill="x", pady=5)
        tk.Label(header, text="Reports", font=("Courier", 28)).pack(side="left", padx=20)
        tk.Button(header, text="Back to Dashboard", command=lambda: controller.show_frame("DashboardScreen")).pack(side="right", padx=20)

        # container for charts
        self.chart_frame = tk.Frame(self)
        self.chart_frame.pack(fill="both", expand=True, pady=10)

        # small control row
        controls = tk.Frame(self)
        controls.pack(pady=5)
        tk.Button(controls, text="Refresh Charts", command=self.refresh).pack()

    def refresh(self):
        # remove old widgets inside chart_frame
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        if not comp:
            # show message that user must login / select company
            tk.Label(self.chart_frame, text="No company selected - login first", font=("Courier", 16)).pack(pady=20)
            return

        self.show_inventory_pie(self.chart_frame)
        self.show_sales_bar(self.chart_frame)

    def show_inventory_pie(self, parent):
        try:
            doc_ref = db.collection("inventory").document(normalize_key(comp))
            doc = doc_ref.get()
            if not doc.exists:
                tk.Label(parent, text="No inventory data", font=("Courier", 12)).pack()
                return

            data = doc.to_dict()
            labels = list(data.keys())
            values = []
            for v in data.values():
                try:
                    values.append(int(v))
                except Exception:
                    values.append(0)

            if sum(values) == 0:
                tk.Label(parent, text="Inventory values are zero or invalid", font=("Courier", 12)).pack()
                return

            fig1, ax1 = plt.subplots(figsize=(4, 4))
            ax1.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
            ax1.set_title("Inventory Distribution")
            ax1.axis("equal")

            canvas1 = FigureCanvasTkAgg(fig1, master=parent)
            canvas1.draw()
            canvas1.get_tk_widget().pack(side="left", padx=20, pady=10)
        except Exception as e:
            messagebox.showerror("Error", f"Inventory chart error: {e}")

    def show_sales_bar(self, parent):
        try:
            # Aggregate sales for the selected company
            sales_stream = db.collection("sales").where("company", "==", comp).stream()
            sales_data = {}
            for s in sales_stream:
                record = s.to_dict()
                product = record.get("product")
                qty = record.get("quantity", 0)
                if product:
                    sales_data[product] = sales_data.get(product, 0) + int(qty)

            if not sales_data:
                tk.Label(parent, text="No sales data for this company", font=("Courier", 12)).pack()
                return

            labels = list(sales_data.keys())
            values = list(sales_data.values())

            fig2, ax2 = plt.subplots(figsize=(5, 4))
            ax2.bar(labels, values)
            ax2.set_title("Sales (Units Sold)")
            ax2.set_ylabel("Units")
            ax2.set_xticklabels(labels, rotation=45, ha="right")

            canvas2 = FigureCanvasTkAgg(fig2, master=parent)
            canvas2.draw()
            canvas2.get_tk_widget().pack(side="right", padx=20, pady=10)
        except Exception as e:
            messagebox.showerror("Error", f"Sales chart error: {e}")


# ---------------------------------------------------
# Run App
# ---------------------------------------------------
if __name__ == "__main__":
    app = App()
    app.mainloop()
